"""Runs lesson code in a sealed, throw-away Docker container.

Lesson code may come from an AI, so it is never trusted: no internet, no access to the user's files (nothing is shared
with the container), no administrator rights, a read-only system, and limits on time, memory, processors and output.
The code travels in through standard input. There is deliberately no way to run it without the container.
"""

from __future__ import annotations

import re
import subprocess
import uuid

from channelcrew_core.safety import clean_text

MAX_OUTPUT = 4000
# The program writes to small files first, so endless printing fills a limited space, not the user's memory.
SCRIPT = """cat > "$1" || exit 125
timeout -s KILL "$2" sh -c "$3" > /work/.out 2> /work/.err < /dev/null
code=$?
head -c {n} /work/.out
head -c {n} /work/.err >&2
exit $code""".format(n=MAX_OUTPUT * 2)


class Unavailable(RuntimeError):
    """Docker cannot be used. The message says what to do."""


def _docker(args: list[str], timeout: float, text: str | None = None) -> subprocess.CompletedProcess:
    extra = {"input": text} if text is not None else {"stdin": subprocess.DEVNULL}
    try:
        return subprocess.run(["docker", *args], capture_output=True, encoding="utf-8", errors="replace",
                              timeout=timeout, **extra)
    except FileNotFoundError:
        raise Unavailable("Docker is not installed. See docs/setup.md") from None


def ready(lang: dict) -> str:
    """Why this language cannot run now, or '' if it can."""
    try:
        if _docker(["version", "--format", "{{.Server.Os}}"], 30).stdout.strip() != "linux":
            return "Docker is not running, or it is set to Windows containers. Start it (with Linux containers) and try again"
        if _docker(["image", "inspect", "--format", "ok", lang["image"]], 30).returncode:
            return f"{lang['name']} is not installed yet: channelcrew-lessons languages install {lang['key']}"
    except Unavailable as exc:
        return str(exc)
    except subprocess.TimeoutExpired:
        return "Docker does not answer. Restart it and try again"
    return ""


def install(lang: dict) -> None:
    try:
        res = subprocess.run(["docker", "pull", lang["image"]], stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise Unavailable("Docker is not installed. See docs/setup.md") from None
    if res.returncode:
        raise Unavailable(f"could not download {lang['image']}. Is Docker running, and are you online?")


def command(lang: dict, name: str) -> list[str]:
    return ["run", "--rm", "--interactive", "--name", name, "--pull", "never",
            "--network", "none", "--read-only", "--tmpfs", "/work:rw,exec,nosuid,nodev,size=256m,mode=1777",
            "--workdir", "/work", "--user", "65534:65534", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "768m", "--memory-swap", "768m", "--cpus", "2", "--pids-limit", "256", "--log-driver", "none",
            "--env", "HOME=/work", "--env", "TMPDIR=/work", "--env", "GOCACHE=/work/.cache", "--env", "GOTOOLCHAIN=local",
            "--env", "GOTELEMETRY=off", "--entrypoint", "sh", lang["image"],
            "-c", SCRIPT, "lesson", lang["file"], str(int(lang["seconds"])), lang["run"]]


def run(lang: dict, code: str) -> dict:
    """{'ok', 'output', 'error'}: ok is False if the code failed; error is the line a learner should see."""
    name = f"channelcrew-lesson-{uuid.uuid4().hex[:12]}"
    try:
        res = _docker(command(lang, name), int(lang["seconds"]) + 30, code.rstrip() + "\n")
    except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
        _docker(["rm", "--force", name], 30)
        if isinstance(exc, KeyboardInterrupt):
            raise
        return {"ok": False, "output": "", "error": "stopped: it ran too long"}
    if res.returncode == 125:
        raise Unavailable(f"Docker could not start the container: {clean_text(res.stderr, 300)}")
    output = tidy(res.stdout)
    if len(output) > MAX_OUTPUT:
        return {"ok": False, "output": "", "error": "it prints too much"}
    if res.returncode == 137:
        return {"ok": False, "output": output, "error": "stopped: it ran too long or used too much memory"}
    if res.returncode:
        return {"ok": False, "output": output, "error": _error_line(lang, clean_text(res.stderr, MAX_OUTPUT * 2))}
    return {"ok": True, "output": output, "error": ""}


def _error_line(lang: dict, text: str) -> str:
    found = re.search(lang["error"], text, re.M) if lang["error"] else None
    if found:
        return next((part for part in found.groups() if part), found.group(0)).strip()[:300]
    return (text.strip().splitlines() or ["the program failed"])[-1].strip()[:300]


def tidy(text: str) -> str:
    """Compare what a viewer sees: no spaces at line ends, no empty lines around it."""
    return "\n".join(line.rstrip() for line in str(text).replace("\r\n", "\n").strip("\n").splitlines()).rstrip()
