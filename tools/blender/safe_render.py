"""Run a headless Blender job under a watchdog so a runaway render cannot freeze the PC.

  python tools/blender/safe_render.py [--vram-gb 10.5] [--min-free-ram-gb 4]
         [--timeout-min 20] [--blender PATH] -- <build_arthur.py options>

Starts `blender -b --factory-startup -P tools/blender/build_arthur.py -- <options>` and
every 2 s checks GPU memory (nvidia-smi), free system RAM and elapsed time. If any limit
is crossed it kills the Blender process tree and exits with code 3. The render PC's GPU
also drives the display, so keep the VRAM limit well under the 12 GB card.
Holds renders/.render.lock for the whole run, so lanes queue instead of sharing the GPU.
Blender's own log lines that matter (rendered / saved / errors / rig test) are echoed.
"""
import argparse
import ctypes
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from render_lock import render_lock  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_BLENDER = os.path.join(os.path.expanduser("~"), "Blender", "blender-5.3.1-windows-x64", "blender.exe")
KEEP = ("rendered", "saved", "Error", "error:", "Traceback", "rig", "RIG", "FAIL", "PASS", "Exception",
        "out of memory", "CUDA", "OPTIX", "pole angle")


def vram_used_gb():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        return max(float(x) for x in out.split()) / 1024
    except Exception:
        return 0.0


def free_ram_gb():
    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 1024 ** 3


def kill_tree(pid):
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)


def main():
    with render_lock("safe_render " + " ".join(sys.argv[1:])[:120]):
        _main()


def _main():
    argv = sys.argv[1:]
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    own = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser()
    ap.add_argument("--vram-gb", type=float, default=10.5)
    ap.add_argument("--min-free-ram-gb", type=float, default=4.0)
    ap.add_argument("--timeout-min", type=float, default=20.0)
    ap.add_argument("--script", default="build_arthur.py", help="script name inside tools/blender/")
    ap.add_argument("--blender", default=os.environ.get("BLENDER", DEFAULT_BLENDER))
    a = ap.parse_args(own)
    cmd = [a.blender, "-b", "--factory-startup", "-P",
           os.path.join(ROOT, "tools", "blender", a.script), "--"] + rest
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors="replace", bufsize=1)

    def pump():
        for line in p.stdout:
            if any(k in line for k in KEEP):
                print(line.rstrip(), flush=True)
    threading.Thread(target=pump, daemon=True).start()
    peak_vram, low_ram = 0.0, 1e9
    while p.poll() is None:
        time.sleep(2)
        v, r, el = vram_used_gb(), free_ram_gb(), (time.time() - t0) / 60
        peak_vram, low_ram = max(peak_vram, v), min(low_ram, r)
        why = None
        if v > a.vram_gb:
            why = f"GPU memory {v:.1f} GB > {a.vram_gb} GB"
        elif r < a.min_free_ram_gb:
            why = f"free RAM {r:.1f} GB < {a.min_free_ram_gb} GB"
        elif el > a.timeout_min:
            why = f"timeout {a.timeout_min} min"
        if why:
            kill_tree(p.pid)
            print(f"WATCHDOG: killed Blender ({why}); peak VRAM {peak_vram:.1f} GB, lowest free RAM {low_ram:.1f} GB",
                  flush=True)
            sys.exit(3)
    print(f"watchdog: done in {(time.time() - t0) / 60:.1f} min, exit {p.returncode}, "
          f"peak VRAM {peak_vram:.1f} GB, lowest free RAM {low_ram:.1f} GB", flush=True)
    sys.exit(p.returncode)


if __name__ == "__main__":
    main()
