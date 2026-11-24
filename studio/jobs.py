"""One worker thread owns the model (MLX streams belong to the thread that created them). Jobs run in order."""
import queue, threading, time, traceback
from . import store


class Cancelled(Exception):
    pass


class Job:
    def __init__(self, kind, title):
        self.id = store.new_id("job")
        self.kind, self.title = kind, title
        self.status, self.messages, self.result, self.error = "queued", [], None, None
        self.created, self.started, self.finished = time.time(), None, None
        self.cancel = False
        self.done_count = self.total = 0

    def view(self):
        return {"id": self.id, "kind": self.kind, "title": self.title, "status": self.status, "messages": self.messages[-40:],
                "result": self.result, "error": self.error, "created": self.created, "started": self.started, "finished": self.finished,
                "progress": {"done": self.done_count, "total": self.total}}


class JobManager:
    def __init__(self):
        self.q = queue.Queue()
        self.jobs = {}
        self.t = threading.Thread(target=self._run, daemon=True, name="model-worker")
        self.t.start()

    def submit(self, kind, title, fn):
        j = Job(kind, title)
        j.fn = fn
        self.jobs[j.id] = j
        self.q.put(j)
        return j

    def get(self, jid):
        return self.jobs.get(jid)

    def recent(self, n=20):
        return [j.view() for j in sorted(self.jobs.values(), key=lambda j: -j.created)[:n]]

    def busy(self):
        return any(j.status in ("queued", "running") for j in self.jobs.values())

    def _run(self):
        while True:
            j = self.q.get()
            if j.cancel:
                j.status, j.finished = "cancelled", time.time()
                continue
            j.status, j.started = "running", time.time()

            def progress(msg, done=None, total=None):
                if j.cancel:
                    raise Cancelled()
                j.messages.append({"t": round(time.time() - j.started, 1), "text": msg})
                if done is not None:
                    j.done_count = done
                if total is not None:
                    j.total = total
            try:
                j.result = j.fn(progress)
                j.status = "done"
            except Cancelled:
                j.status = "cancelled"
            except Exception as e:  # noqa
                j.status, j.error = "error", plain_error(e)
                j.messages.append({"t": round(time.time() - j.started, 1), "text": "Stopped: " + j.error})
                j.trace = traceback.format_exc()
            j.finished = time.time()


def plain_error(e):
    s = f"{type(e).__name__}: {e}"
    low = s.lower()
    if "no module named 'mlx" in low or "mlx" in low and "import" in low:
        return "The local model engine (MLX) is not available on this computer. Studio needs a Mac with Apple silicon (M1 or newer). Browsing, validation and recorded results still work."
    if "snapshot" in low or "connection" in low or "offline" in low or "huggingface" in low:
        return "The base model files could not be downloaded or found. Check the internet connection and start Studio again; it resumes where it stopped. (" + s[:160] + ")"
    if "memory" in low:
        return "The computer ran out of memory while running the model. Close other large apps and try again. (" + s[:160] + ")"
    return s[:300]
