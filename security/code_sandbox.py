"""Run untrusted Python only inside bubblewrap; fail closed when unavailable."""
from __future__ import annotations
import os, shutil, subprocess, sys, tempfile, resource
from pathlib import Path

MAX_CODE = 64 * 1024
TIME_LIMIT = 8
OUTPUT_LIMIT = 64 * 1024

def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_FSIZE, (OUTPUT_LIMIT, OUTPUT_LIMIT))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def run_python(code: str) -> str:
    code = str(code or "")
    if not code.strip():
        return "(nothing to run)"
    if len(code.encode("utf-8")) > MAX_CODE:
        return "Code rejected: maximum source size is 64 KB."
    bwrap = shutil.which("bwrap")
    if not bwrap:
        return "Secure code execution is unavailable: install bubblewrap (bwrap). EZLA will not execute Python outside an OS sandbox."
    system_python = shutil.which("python3") or "/usr/bin/python3"
    if not os.path.isabs(system_python) or not (system_python.startswith("/usr/bin/") or system_python.startswith("/usr/local/bin/")):
        return "Secure code execution is unavailable: a system Python interpreter under /usr is required."
    cmd = [bwrap, "--die-with-parent", "--unshare-all", "--new-session",
           "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc",
           "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
           "--dir", "/work", "--dir", "/home", "--dir", "/root",
           "--chdir", "/work", "--clearenv",
           "--setenv", "HOME", "/tmp", "--setenv", "TMPDIR", "/tmp",
           "--setenv", "PATH", "/usr/bin:/bin",
           "--", system_python, "-I", "-c", code]
    # Some distributions keep the dynamic loader libraries outside /usr.
    for lib in ("/lib", "/lib64"):
        if os.path.exists(lib):
            cmd[cmd.index("--proc"):cmd.index("--proc")] = ["--ro-bind", str(Path(lib).resolve()), lib]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                    cwd="/", env={"PATH": "/usr/bin:/bin"},
                                    preexec_fn=_limits, close_fds=True)
            proc.wait(timeout=TIME_LIMIT)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait()
            return "Stopped: sandbox execution exceeded 8 seconds."
        except Exception as exc:
            return "Secure execution failed: " + exc.__class__.__name__
        out.seek(0); stdout = out.read(OUTPUT_LIMIT).decode("utf-8", "replace")
        err.seek(0); stderr = err.read(OUTPUT_LIMIT).decode("utf-8", "replace")
        result = (stdout + stderr)[-6000:]
        if proc.returncode not in (0, None) and not result:
            return f"Sandbox process exited with status {proc.returncode}."
        return result or "(no output)"
