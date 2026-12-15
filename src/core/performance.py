"""Performance profiles: threads, priority, memory cap, GPU detection.

Honesty notes (verified against upstream rea-video source):
- onnxruntime sessions are created with providers=["CPUExecutionProvider"]
  hardcoded (rea_video/effects.py, rea_video/drive.py). There is no GPU
  inference path to enable, so GPU options are reported as unavailable.
- Threading reaches OpenCV/ONNX/BLAS via OMP/MKL/OPENBLAS env vars and
  ffmpeg via its own defaults; upstream also has --workers for VLM calls.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from dataclasses import asdict, dataclass

PRIORITIES = ("normal", "below_normal", "idle")
# Windows priority classes
_WIN_PRIORITY = {"normal": 0x20, "below_normal": 0x4000, "idle": 0x40}
_NICE = {"normal": 0, "below_normal": 10, "idle": 19}


def logical_cores() -> int:
    return os.cpu_count() or 4


@dataclass
class PerfProfile:
    name: str = "Balanced"
    threads: int = 0                    # 0 = cores-1
    priority: str = "normal"
    memory_cap_gb: float = 0.0          # 0 = no cap
    gpu: str = "cpu"                    # only CPU is real upstream

    def effective_threads(self) -> int:
        return max(1, min(self.threads or (logical_cores() - 1), logical_cores()))

    def env(self) -> dict[str, str]:
        t = str(self.effective_threads())
        return {"OMP_NUM_THREADS": t, "MKL_NUM_THREADS": t,
                "OPENBLAS_NUM_THREADS": t, "NUMEXPR_NUM_THREADS": t,
                "VECLIB_MAXIMUM_THREADS": t}

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PerfProfile":
        known = {k: v for k, v in (data or {}).items()
                 if k in cls.__dataclass_fields__}
        return cls(**known)


def builtin_presets() -> dict[str, PerfProfile]:
    cores = logical_cores()
    return {
        "Balanced": PerfProfile("Balanced", max(1, cores - 1), "normal", 0.0),
        "Fast": PerfProfile("Fast", cores, "normal", 0.0),
        "Low resource": PerfProfile("Low resource", 2, "idle", 4.0),
    }


def apply_priority(pid: int, priority: str) -> bool:
    """Set child priority class. Returns True if the OS accepted it."""
    if priority not in PRIORITIES:
        return False
    try:
        if os.name == "nt":
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x0200, False, pid)  # SET_INFORMATION
            if not handle:
                return False
            try:
                return bool(kernel32.SetPriorityClass(
                    handle, _WIN_PRIORITY[priority]))
            finally:
                kernel32.CloseHandle(handle)
        os.setpriority(os.PRIO_PROCESS, pid, _NICE[priority])
        return True
    except (OSError, AttributeError):
        return False


def process_rss_bytes(pid: int) -> int | None:
    """Working set of pid (+children best-effort)."""
    try:
        import psutil
        proc = psutil.Process(pid)
        total = proc.memory_info().rss
        for child in proc.children(recursive=True):
            try:
                total += child.memory_info().rss
            except Exception:
                pass
        return total
    except Exception:
        pass
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD),
                            ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t),
                            ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x0400 | 0x0010, False, pid)
            if not handle:
                return None
            try:
                pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
                if ctypes.windll.psapi.GetProcessMemoryInfo(
                        handle, ctypes.byref(pmc), pmc.cb):
                    return int(pmc.WorkingSetSize)
                return None
            finally:
                kernel32.CloseHandle(handle)
        total = 0
        for p in [pid] + _children(pid):
            try:
                for line in open(f"/proc/{p}/status"):
                    if line.startswith("VmRSS:"):
                        total += int(line.split()[1]) * 1024
            except OSError:
                pass
        return total or None
    except Exception:
        return None


def _children(pid: int) -> list[int]:
    kids = []
    try:
        for name in os.listdir("/proc"):
            if name.isdigit():
                try:
                    stat = open(f"/proc/{name}/stat").read().split()
                    if int(stat[3]) == pid:
                        kids.append(int(name))
                except (OSError, ValueError, IndexError):
                    pass
    except OSError:
        pass
    return kids


def system_ram() -> tuple[int | None, int | None]:
    """(total, available) bytes."""
    try:
        if os.name == "nt":
            import ctypes
            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            ms = MS(); ms.dwLength = ctypes.sizeof(MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                return int(ms.ullTotalPhys), int(ms.ullAvailPhys)
            return None, None
        info = {}
        for line in open("/proc/meminfo"):
            parts = line.split()
            if len(parts) >= 2:
                info[parts[0].rstrip(":")] = int(parts[1]) * 1024
        return info.get("MemTotal"), info.get("MemAvailable")
    except Exception:
        return None, None


def detect_gpus() -> list[str]:
    """Names of detected GPUs (informational; engine cannot use them)."""
    gpus: list[str] = []
    smi = shutil.which("nvidia-smi")
    if smi:
        try:
            out = subprocess.run([smi, "--query-gpu=name",
                                  "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=10)
            gpus += [l.strip() for l in out.stdout.splitlines() if l.strip()]
        except (OSError, subprocess.TimeoutExpired):
            pass
    return gpus


GPU_UNAVAILABLE_REASON = (
    "rea-video runs its ONNX models with CPUExecutionProvider hardcoded "
    "(effects.py / drive.py), so no GPU path exists to enable.")


class MemoryWatchdog:
    """Polls child RSS; calls on_exceed once if the cap is passed."""

    def __init__(self, pid: int, cap_gb: float, on_exceed,
                 interval: float = 2.0, rss_fn=process_rss_bytes):
        self.pid, self.cap = pid, cap_gb * (1024 ** 3)
        self.on_exceed, self.interval, self.rss_fn = on_exceed, interval, rss_fn
        self._stop = threading.Event()
        self.peak = 0

    def check_once(self) -> bool:
        rss = self.rss_fn(self.pid)
        if rss:
            self.peak = max(self.peak, rss)
            if self.cap and rss > self.cap:
                self.on_exceed(rss)
                return True
        return False

    def run(self) -> None:
        if self.check_once():
            return
        while not self._stop.wait(self.interval):
            if self.check_once():
                return

    def start(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self) -> None:
        self._stop.set()
