"""SSE Manager - Real-time event streaming for download progress."""

import asyncio
import json
from collections import defaultdict
from typing import AsyncGenerator


class SSEManager:
    """
    Thread-safe Server-Sent Events manager with event buffering.

    Key design:
    - Buffers the latest event per task so late subscribers immediately
      receive the current state without missing anything.
    - Tracks terminal tasks (completed/error) so a subscriber that connects
      after the task is done gets the final event and the stream closes.
    - Uses a None sentinel to signal end-of-stream after a terminal event.
    - Intended to be called from background threads via
      asyncio.run_coroutine_threadsafe(sse_manager.publish(...), loop).
    """

    _TERMINAL_STATUSES = frozenset({"completed", "error", "cancelled"})

    def __init__(self) -> None:
        # task_id -> list of active subscriber queues
        self._queues: dict[str, list[asyncio.Queue]] = defaultdict(list)
        # task_id -> last published event (for late subscribers)
        self._last_events: dict[str, dict] = {}
        # task_ids that have reached a terminal state
        self._terminal_tasks: set[str] = set()

    async def publish(self, task_id: str, data: dict) -> None:
        """Publish an event to all active subscribers of a task."""
        self._last_events[task_id] = data

        is_terminal = data.get("status") in self._TERMINAL_STATUSES
        if is_terminal:
            self._terminal_tasks.add(task_id)

        for queue in list(self._queues[task_id]):
            try:
                queue.put_nowait(data)
            except asyncio.QueueFull:
                pass  # Slow client – skip

            if is_terminal:
                try:
                    queue.put_nowait(None)  # End-of-stream sentinel
                except asyncio.QueueFull:
                    pass

    async def stream(self, task_id: str) -> AsyncGenerator[str, None]:
        """
        Async generator that yields SSE-formatted strings.

        - Immediately replays the buffered event (if any) so the client
          gets the current state without waiting for the next publish.
        - Terminates automatically after the first terminal event.
        - Sends keep-alive comments every 25 seconds to prevent proxy
          timeouts (relevant in production behind nginx/caddy).
        """
        # Task already finished before client connected
        if task_id in self._terminal_tasks:
            if task_id in self._last_events:
                yield f"data: {json.dumps(self._last_events[task_id])}\n\n"
            return

        # Send current state immediately (catch-up for late subscribers)
        if task_id in self._last_events:
            yield f"data: {json.dumps(self._last_events[task_id])}\n\n"

        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._queues[task_id].append(queue)

        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=25.0)

                    if event is None:  # Sentinel – stream is done
                        break

                    yield f"data: {json.dumps(event)}\n\n"

                    # Safety: also break on terminal status in the event body
                    if event.get("status") in self._TERMINAL_STATUSES:
                        break

                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"

        except asyncio.CancelledError:
            pass  # Client disconnected – clean up in finally
        finally:
            try:
                self._queues[task_id].remove(queue)
            except ValueError:
                pass

    def cleanup(self, task_id: str) -> None:
        """Release all resources associated with a finished task."""
        self._last_events.pop(task_id, None)
        self._terminal_tasks.discard(task_id)
        self._queues.pop(task_id, None)


# Application-wide singleton
_instance: SSEManager | None = None


def get_sse_manager() -> SSEManager:
    """Return the application-wide SSEManager singleton."""
    global _instance
    if _instance is None:
        _instance = SSEManager()
    return _instance
