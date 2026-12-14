"""One GPU job at a time on the render PC, across every agent and lane.

  with render_lock("who/what"):   # waits while another job holds renders/.render.lock
      ...run Blender...

The lock is a file created exclusively; a lock older than 45 minutes is treated as stale
(the PC rebooted or a job was killed) and taken over.
"""
import contextlib
import os
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# machine-wide, so every checkout and worktree on the render PC shares one lock
LOCK = os.path.join(os.path.expanduser("~"), ".ade26_render.lock")


@contextlib.contextmanager
def render_lock(owner="", stale_s=45 * 60, poll_s=3.0):
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    waited = False
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{owner} pid={os.getpid()} t={time.time():.0f}".encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(LOCK) > stale_s:
                    os.remove(LOCK)
                    continue
            except OSError:
                continue
            if not waited:
                print(f"render lock busy, waiting ({open(LOCK).read() if os.path.exists(LOCK) else ''})",
                      flush=True)
                waited = True
            time.sleep(poll_s)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(LOCK)
