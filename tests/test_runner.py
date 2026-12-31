"""These run in real containers. They are skipped where the images are missing (for example on GitHub's Windows machines)."""

import pytest

from channelcrew_lessons import languages, runner

HELLO = {
    "python": ('print("hi", 2**10)', "hi 1024"), "javascript": ("console.log([1, 2].map(x => x * 2))", "[ 2, 4 ]"),
    "java": ('void main() { IO.println("hi " + 7); }', "hi 7"),
    "go": ('package main\nimport "fmt"\nfunc main() {\n    fmt.Println("hi", 7)\n}', "hi 7"),
    "rust": ('fn main() { println!("hi {}", 7); }', "hi 7"),
}
FAIL = {
    "python": ('int("x")', "ValueError: invalid literal"), "javascript": ("null.x", "TypeError: Cannot read"),
    "java": ("void main() { int[] a = {1}; IO.println(a[3]); }", "ArrayIndexOutOfBounds"),
    "go": ('package main\nfunc main() {\n    var m map[string]int\n    m["a"] = 1\n}', "panic: assignment to entry in nil map"),
    "rust": ('fn main() { let v: Vec<i32> = vec![]; println!("{}", v[0]); }', "index out of bounds"),
}


def need(key):
    lang = languages.get({}, key)
    if runner.ready(lang):
        pytest.skip(runner.ready(lang))
    return lang


@pytest.mark.parametrize("key", HELLO)
def test_each_language_works_and_fails(key):
    lang = need(key)
    assert runner.run(lang, HELLO[key][0]) == {"ok": True, "output": HELLO[key][1], "error": ""}
    failed = runner.run(lang, FAIL[key][0])
    assert not failed["ok"] and FAIL[key][1] in failed["error"]


def test_container_is_sealed():
    lang = need("python")
    code = """
import os, socket
def blocked(name, f):
    try: f(); print(name, "OPEN")
    except OSError: print(name, "blocked")
blocked("internet", lambda: socket.create_connection(("1.1.1.1", 53), 2))
blocked("names", lambda: socket.getaddrinfo("example.com", 80))
blocked("system", lambda: open("/usr/x", "w"))
blocked("passwords", lambda: open("/etc/shadow"))
print(os.getuid(), os.listdir("/home"), os.path.exists("/var/run/docker.sock"))
print([k for k in os.environ if "KEY" in k or "TOKEN" in k or "SECRET" in k])
print(open("/proc/self/status").read().split("CapEff:")[1].split()[0])
"""
    out = runner.run(lang, code)["output"].splitlines()
    assert out[:4] == ["internet blocked", "names blocked", "system blocked", "passwords blocked"]
    assert out[4:] == ["65534 [] False", "[]", "0000000000000000"]


def test_limits():
    lang = {**need("python"), "seconds": 4}
    assert "too long" in runner.run(lang, "while True: pass")["error"]
    assert not runner.run(lang, "x = 'a' * (3 * 10**9)\nprint(len(x))")["ok"]
    assert not runner.run(lang, "while True: print('spam' * 100)")["ok"]
    assert "too much" in runner.run(lang, "print('x' * 7000)")["error"]
    assert not runner.run(lang, "import os\nwhile True: os.fork()")["ok"]
    assert runner.run(lang, "print(input())")["error"].startswith("EOFError")
    assert runner.run(lang, "print('fine')")["output"] == "fine"


def test_command_shares_nothing_with_the_computer():
    args = runner.command(languages.get({}, "python"), "x")
    joined = " ".join(args)
    for flag in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges", "--user 65534:65534", "--pull never"):
        assert flag in joined
    assert not {"-v", "--volume", "--mount", "--privileged", "--env-file"} & set(args)


def test_missing_docker_is_explained(monkeypatch):
    def nothing(*args, **kwargs):
        raise FileNotFoundError
    monkeypatch.setattr(runner.subprocess, "run", nothing)
    assert "not installed" in runner.ready(languages.get({}, "python"))
