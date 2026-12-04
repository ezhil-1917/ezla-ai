"""Hardware detection and model recommendation (stdlib only, Linux/macOS)."""
import os, platform, shutil, subprocess

TIERS = ["qwen3.5:2b", "qwen3.5:4b", "qwen3.5:9b", "qwen3.5:27b"]


def _ram_gb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / 1024 / 1024, 1)
    except OSError:
        pass
    try:  # macOS
        return round(int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=3)) / 1024 ** 3, 1)
    except Exception:
        return 0.0


def _nvidia():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], timeout=5, text=True)
        name, mem = [x.strip() for x in out.splitlines()[0].split(",")]
        return {"name": name, "vram_gb": round(int(mem) / 1024, 1)}
    except Exception:
        return None


def detect_hardware():
    gpu = _nvidia()
    return {"os": platform.system(), "arch": platform.machine(), "cpus": os.cpu_count() or 1,
            "ram_gb": _ram_gb(), "gpu": gpu["name"] if gpu else None, "vram_gb": gpu["vram_gb"] if gpu else 0}


def recommend_model(hw=None):
    hw = hw or detect_hardware()
    ram, vram = hw.get("ram_gb", 0), hw.get("vram_gb", 0)
    if vram >= 20 or ram >= 48: return "qwen3.5:27b"
    if vram >= 8 or ram >= 16: return "qwen3.5:9b"
    if ram >= 6: return "qwen3.5:4b"
    return "qwen3.5:2b"
