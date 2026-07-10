"""
Async compatibility layer for Celery tasks.

The Celery worker uses ``--pool=threads --concurrency=50``. Each task runs on
a worker OS thread; this module gives those threads a single, long-lived
asyncio loop they can dispatch coroutines onto via
``asyncio.run_coroutine_threadsafe``.

Never call ``asyncio.new_event_loop()`` / ``loop.run_until_complete()``
directly from a Celery task body, and do not introduce ``nest_asyncio``.
"""

import asyncio
import atexit
import threading
from collections.abc import Coroutine
from concurrent.futures import Future
from typing import Any, TypeVar

_T = TypeVar("_T")

_loop: asyncio.AbstractEventLoop | None = None
_thread: threading.Thread | None = None
_start_lock = threading.Lock()


def _loop_worker(loop: asyncio.AbstractEventLoop) -> None:
    asyncio.set_event_loop(loop)
    try:
        loop.run_forever()
    finally:
        pending = asyncio.all_tasks(loop)
        for task in pending:
            task.cancel()
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        loop.close()


def _ensure_started() -> asyncio.AbstractEventLoop:
    global _loop, _thread
    with _start_lock:
        if _loop is None or _loop.is_closed():
            _loop = asyncio.new_event_loop()
            _thread = threading.Thread(
                target=_loop_worker,
                args=(_loop,),
                name="worker-asyncio",
                daemon=True,
            )
            _thread.start()
            atexit.register(_shutdown)
        return _loop


def _shutdown() -> None:
    if _loop is not None and not _loop.is_closed():
        _loop.call_soon_threadsafe(_loop.stop)
    if _thread is not None:
        _thread.join(timeout=5)


def run_async(
    coro: Coroutine[Any, Any, _T],
    timeout: float | None = None,
) -> _T:
    """Submit a coroutine to the dedicated worker loop and block for its result."""
    loop = _ensure_started()
    future: Future[_T] = asyncio.run_coroutine_threadsafe(coro, loop)
    try:
        return future.result(timeout=timeout)
    except TimeoutError:
        future.cancel()
        raise
