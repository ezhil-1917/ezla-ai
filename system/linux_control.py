import subprocess, shlex
from security.permission_manager import allowed, consume_confirmation

BLOCK = {"mkfs", "dd", "shutdown", "reboot", "poweroff", "halt", "rm", "rmdir", "shred",
         "sudo", "su", "doas", "pkexec", "passwd", "chmod", "chown", "mv", "kill",
         "killall", "pkill", "systemctl", "env", "sh", "bash", "dash", "zsh",
         "eval", "exec", "xargs", "nohup", "curl", "wget", "nc", "ncat", "ssh", "scp"}

def preview(cmd):
    try:
        parts = shlex.split(str(cmd or ""))
    except ValueError as e:
        raise ValueError(f"Couldn't parse that command: {e}")
    if not parts:
        raise ValueError("Enter a command.")
    name = parts[0]
    if "/" in name or name in BLOCK or not allowed(name):
        raise PermissionError(f"'{name}' is not on EZLA's explicit command allowlist.")
    return {"command": " ".join(parts), "executable": name,
            "message": "Review this command and explicitly confirm in EZLA before execution."}

def run(cmd, confirmation_token=None):
    try:
        info = preview(cmd)
    except (ValueError, PermissionError) as e:
        return str(e)
    if not confirmation_token or not consume_confirmation(confirmation_token, info["executable"], info["command"]):
        return "Execution blocked. EZLA requires a fresh, explicit UI confirmation for this exact command."
    try:
        p = shlex.split(info["command"])
        r = subprocess.run(p, capture_output=True, text=True, timeout=15, shell=False,
                           env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})
    except FileNotFoundError:
        return f"'{info['executable']}' is not installed."
    except subprocess.TimeoutExpired:
        return "Stopped: the command ran longer than 15 seconds."
    except Exception as e:
        return f"Error: {e.__class__.__name__}"
    return (r.stdout + r.stderr)[:4000] or "Done."
