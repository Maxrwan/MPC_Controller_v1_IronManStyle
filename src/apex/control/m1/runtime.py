"""Run one preparation off the owner loop and deliver it through a wakeup callback."""

from concurrent.futures import ThreadPoolExecutor

from .prepare import Prepared


class AsyncPreparation:
    """Create after native startup. The wakeup must enqueue owner-loop service."""

    def __init__(self, session, clock, wake_owner):
        self.session, self.clock, self.wake_owner = session, clock, wake_owner
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="apex-m1")
        self._work = None

    def dispatch(self, request):
        if self._work is not None:
            raise RuntimeError("A preparation is already dispatched")
        future = self._executor.submit(self.session.worker.prepare, request)
        self._work = request, future
        future.add_done_callback(lambda _: self.wake_owner())

    def service(self, now=None):
        """Call from the serialized owner on wakeup, deadline or activation."""
        now = self.clock() if now is None else now
        if self._work is not None and self._work[1].done():
            request, future = self._work
            self._work = None
            try:
                result = future.result()
            except Exception as error:
                result = Prepared(request, reason=f"WORKER_FAILED: {error}")
            following = self.session.complete(result, now, self.clock)
        else:
            following = self.session.service(now)
        if following is not None:
            self.dispatch(following)

    def close(self, now=None):
        """Revoke eligibility immediately. Native work may drain off the owner."""
        self.session.close(self.clock() if now is None else now)
        self._executor.shutdown(wait=False, cancel_futures=True)
