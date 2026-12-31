import copy
import json
import subprocess

import pytest
from conftest import LESSON

from channelcrew_lessons import ai, cli, courses, languages, render, work
from channelcrew_lessons import lesson as lessons


def checked(change=None):
    data = copy.deepcopy(LESSON)
    if change:
        change(data["scenes"])
    return lessons.clean(data)


def test_shape(python):
    assert lessons.problems(checked(), python) == []
    for change, words in ((lambda s: s.pop(0), "first scene"), (lambda s: s[1].update(code="x" * 60), "at most"),
                          (lambda s: s[2].update(answer="D"), "A, B or C"), (lambda s: s[2].update(options=["1"]), "3 entries"),
                          (lambda s: s[1].pop("say"), "needs: say"), (lambda s: s.insert(1, {"type": "dance"}), "unknown type"),
                          (lambda s: s.insert(1, "text"), "unknown type"), (lambda s: s[0].update(text="w" * 61), "longer than"),
                          (lambda s: s[1].update(code="YOUR CODE"), "example text")):
        assert any(words in p for p in lessons.problems(checked(change), python)), words


def test_real_output_always_wins(python, fake_run):
    data = checked()
    assert lessons.run_code(data, python) == [] and data["scenes"][1]["output"] == "7"
    data = checked(lambda s: s[1].update(output="8"))
    assert "really prints '7'" in lessons.run_code(data, python)[0] and data["scenes"][1]["output"] == "7"
    assert "must be the answer" in lessons.run_code(checked(lambda s: s[2].update(answer="A")), python)[0]
    assert "code fails" in lessons.run_code(checked(lambda s: s[1].update(code="boom")), python)[0]
    assert "but the code works" in lessons.run_code(checked(lambda s: s[1].update(fails=True)), python)[0]
    data = checked(lambda s: s[1].update(code="boom", fails=True))
    assert lessons.run_code(data, python) == [] and data["scenes"][1]["output"] == "Error: x"


def test_template_must_be_filled_in(db, cfg, fake_run):
    file, _ = work.draft(db, cfg, "python", None, False, False)
    assert file.stem == "python-print"
    assert any("YOUR" in p for p in work.check(cfg, "python-print")[3])
    with pytest.raises(ValueError, match="exists already"):
        work.draft(db, cfg, "python", 1, False, False)
    assert work.upcoming(cfg, courses.load(cfg, "python"))["number"] == 2


def test_whole_flow(cfg, db, fake_run):
    lessons.save(cfg, {**copy.deepcopy(LESSON), "course": "python"})
    item = work.make(db, cfg, "python-variables")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", item["video"]],
                                     capture_output=True, check=True).stdout)["streams"]
    assert (info[0]["width"], info[0]["height"]) == (1080, 1920) and {s["codec_type"] for s in info} == {"video", "audio"}
    assert abs(float(info[0]["duration"]) - item["seconds"]) < 0.2
    with pytest.raises(ValueError, match="approve"):
        work.approved(db, "python-variables")
    kit = work.approve(db, cfg, "python-variables")
    assert "Lesson 2 of 10 in Python Basics." in (kit / "description.txt").read_text(encoding="utf-8")
    assert work.approved(db, "python-variables")
    with open(item["video"], "ab") as fh:
        fh.write(b"x")
    with pytest.raises(ValueError, match="was changed"):
        work.approved(db, "python-variables")
    work.make(db, cfg, "python-variables")                       # a new video needs a new approval
    with pytest.raises(ValueError, match="approve"):
        work.approved(db, "python-variables")


def test_too_long(cfg, db, fake_run):
    cfg["lessons"]["max_seconds"] = 5
    lessons.save(cfg, {**copy.deepcopy(LESSON), "course": "python"})
    with pytest.raises(ValueError, match="limit is 5"):
        work.make(db, cfg, "python-variables")


def test_letters_that_cannot_be_drawn():
    assert render.unknown_letters(["plain text, é, → and ✓"]) == ""
    assert render.unknown_letters(["ok 你 😀"]) == "".join(sorted("你😀"))


class Reply:
    def __init__(self, data=None, status=200, text=""):
        self.status_code, self.text = status, text
        self.data = {"candidates": [{"content": {"parts": [{"text": json.dumps(data)}]}}]}

    def json(self):
        return self.data


def test_ai_draft_is_checked_and_corrected(db, cfg, fake_run, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-value")
    bad = copy.deepcopy(LESSON)
    bad["scenes"][1]["output"] = "99"
    replies, sent = [Reply(bad), Reply(LESSON), Reply({"problems": ["wrong word"]}), Reply(LESSON), Reply({"problems": []})], []

    def post(url, **kw):
        sent.append((url, kw))
        return replies.pop(0)
    monkeypatch.setattr(ai.requests, "post", post)
    db.set_state("insights:hints", ["Put a number in the title."])
    file, doubts = work.draft(db, cfg, "python", 2, True, False)
    assert doubts == [] and not replies
    assert "Put a number in the title." in sent[0][1]["json"]["contents"][0]["parts"][0]["text"]
    assert "really prints '7'" in sent[1][1]["json"]["contents"][0]["parts"][0]["text"]
    assert all("test-key-value" not in url and kw["headers"] == {"x-goog-api-key": "test-key-value"} for url, kw in sent)
    assert "written_by: ai" in file.read_text(encoding="utf-8") and "test-key-value" not in file.read_text(encoding="utf-8")


def test_doubts_stay_visible(db, cfg, fake_run, monkeypatch):
    monkeypatch.setattr(ai, "ask", lambda cfg, prompt: {"problems": ["still wrong"]} if prompt.startswith("You check") else copy.deepcopy(LESSON))
    file, doubts = work.draft(db, cfg, "python", 2, True, False)
    assert doubts == ["still wrong"] and "# CHECK THIS: still wrong" in file.read_text(encoding="utf-8")


def test_ai_errors_never_show_the_key(cfg, fake_run, monkeypatch):
    with pytest.raises(RuntimeError, match="Missing GEMINI_API_KEY"):
        ai.ask(cfg, "x")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-value")
    monkeypatch.setattr(ai.requests, "post", lambda *a, **k: Reply(status=403))
    with pytest.raises(ai.AIError, match="refused the key"):
        ai.ask(cfg, "x")

    def broken(*a, **k):
        raise ai.requests.ConnectionError("header test-key-value")
    monkeypatch.setattr(ai.requests, "post", broken)
    with pytest.raises(ai.AIError) as err:
        ai.ask(cfg, "x", wait=lambda s: None)
    assert "test-key-value" not in str(err.value)
    used = []
    monkeypatch.setattr(ai.requests, "post", lambda url, **k: used.append(url) or (Reply(status=429) if len(used) == 1 else Reply({"a": 1})))
    assert ai.ask(cfg, "x", wait=lambda s: None) == {"a": 1} and "gemini-3.6" in used[1]


def test_commands(cfg, monkeypatch, capsys):
    monkeypatch.setenv("CHANNELCREW_HOME", cfg["_root"])
    assert cli.main(["course", "list"]) == 0 and cli.main(["course", "show", "python"]) == 0
    assert cli.main(["draft", "python"]) == 0 and cli.main(["list"]) == 0
    assert "python-print: draft" in capsys.readouterr().out
    assert cli.main(["approve", "python-print"]) == 1 and cli.main(["reel", "python-print"]) == 1
    assert "make the video first" in capsys.readouterr().err


def test_long_output_and_long_code_stay_on_the_screen(python):
    error = "Exception in thread \"main\" java.lang.ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 1"
    lines, size = render.output_lines(error)
    assert max(map(len, lines)) <= 40 and size >= 34 and len(lines) <= 6
    painter = render.Painter(python, "Label", "", 0)
    full = {"type": "code", "code": "\n".join(["x = 1"] * 14), "output": "\n".join("123456"), "say": "x"}
    image = painter.frame(full, 9, 10, None, 0)
    strip = image.crop((0, render.BOTTOM + 15, render.W, 1370))          # nothing is drawn over the captions
    assert strip.tobytes() == painter.base.crop((0, render.BOTTOM + 15, render.W, 1370)).tobytes()
