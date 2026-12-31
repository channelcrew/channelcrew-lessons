import pytest

from channelcrew_core.config import load_config, resolve
from channelcrew_core.db import DB
from channelcrew_lessons import courses, languages, runner, work

LESSON = {
    "id": "python-variables", "title": "Variables", "description": "Names for values.", "scenes": [
        {"type": "title", "text": "What is a variable?", "say": "What is a variable?"},
        {"type": "code", "heading": "Try it", "code": "age = 7\nprint(age)\n", "say": "We print the age."},
        {"type": "quiz", "question": "What is printed?", "code": "a = 1\na = 2\nprint(a)\n", "options": ["1", "2", "3"],
         "answer": "B", "say": "Guess.", "answer_say": "Two."},
        {"type": "points", "items": ["One", "Two"], "say": "One and two."},
        {"type": "compare", "left_title": "L", "left": ["a"], "right_title": "R", "right": ["b"], "say": "Left, right."},
        {"type": "outro", "text": "A name for a value", "say": "That is it."}]}


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cfg = load_config(tmp_path, work.DEFAULTS)
    cfg["channels"] = {"main": {}}
    cfg["lessons"]["voice"] = "none"
    courses.add(cfg, "python")
    return cfg


@pytest.fixture
def db(cfg):
    with DB(resolve(cfg, cfg["paths"]["db"])) as database:
        database.add_schema(work.SCHEMA)
        yield database


@pytest.fixture
def python(cfg):
    return languages.get(cfg, "python")


@pytest.fixture
def fake_run(monkeypatch):
    """Python answers without Docker, for tests that are not about the container."""
    outputs = {"age = 7\nprint(age)": "7", "a = 1\na = 2\nprint(a)": "2"}
    monkeypatch.setattr(runner, "ready", lambda lang: "")
    monkeypatch.setattr(runner, "run", lambda lang, code: {"ok": code in outputs, "output": outputs.get(code, ""), "error": "" if code in outputs else "Error: x"})
    return outputs
