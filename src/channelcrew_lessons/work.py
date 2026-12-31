"""From a course to a lesson video that is ready to post."""

from __future__ import annotations

import json
import time
from pathlib import Path

from channelcrew_core import youtube_kit
from channelcrew_core.config import resolve
from channelcrew_core.db import DB
from channelcrew_core.safety import file_hash

from . import ai, courses, languages, render
from . import lesson as lessons

PROJECT = "lessons"
DEFAULTS = {"lessons": {"brand": "", "voice": "am_michael", "voice_language": "en-us", "speed": 1.05, "max_seconds": 95,
                        "ai_models": ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]}}
SCHEMA = """
CREATE TABLE IF NOT EXISTS lessons (
  id TEXT PRIMARY KEY, video TEXT NOT NULL, file_hash TEXT NOT NULL, texts TEXT NOT NULL, narrated INTEGER NOT NULL,
  seconds REAL NOT NULL, status TEXT NOT NULL, created REAL NOT NULL
);
"""


def upcoming(cfg: dict, course: dict) -> dict:
    """The first lesson of the course that has no file yet."""
    for number in range(1, len(course["lessons"]) + 1):
        info = courses.lesson(course, number)
        if not lessons.path(cfg, info["id"]).exists():
            return info
    raise ValueError(f"every lesson of '{course['id']}' has a file already")


def draft(db: DB, cfg: dict, course_id: str, number: int | None, use_ai: bool, replace: bool) -> tuple[Path, list[str]]:
    course = courses.load(cfg, course_id)
    info = courses.lesson(course, number) if number else upcoming(cfg, course)
    file = lessons.path(cfg, info["id"])
    if file.exists() and not replace:
        raise ValueError(f"{file} exists already. Add --replace to write it again; your changes in it will be lost")
    if not use_ai:
        return lessons.template(cfg, info), []
    # advice the user approved in channelcrew-insights, if they use it
    data, doubts = ai.draft(cfg, info, languages.get(cfg, info["language"]), db.get_state("insights:hints") or [])
    note = "AI draft. Read all of it and correct it: the AI can be wrong even when the code runs."
    return lessons.save(cfg, data, "\n".join([note, *(f"CHECK THIS: {' '.join(d.split())}" for d in doubts)])), doubts


def check(cfg: dict, lesson_id: str) -> tuple[dict, dict, dict, list[str]]:
    """-> (lesson with real outputs, its place in the course, language, problems)"""
    data = lessons.clean(lessons.load(cfg, lesson_id))
    course = courses.load(cfg, str(data.get("course") or ""))
    try:
        info = next(i for i in (courses.lesson(course, n + 1) for n in range(len(course["lessons"]))) if i["id"] == data["id"])
    except StopIteration:
        raise ValueError(f"'{data['id']}' is no longer in the course '{course['id']}'") from None
    lang = languages.get(cfg, course["language"])
    wrong = lessons.problems(data, lang)
    if not wrong:
        wrong = lessons.run_code(data, lang)
    if not wrong:
        shown = [data["title"], str(cfg["lessons"]["brand"]), *(str(v) for s in data["scenes"] for v in s.values())]
        odd = render.unknown_letters(shown)
        if odd:
            wrong.append(f"these letters cannot be drawn: {odd}")
    if not wrong:
        try:
            data["texts"] = lessons.texts(data, info, lang, course["hashtags"])
        except ValueError as exc:
            wrong.append(str(exc))
    return data, info, lang, wrong


def make(db: DB, cfg: dict, lesson_id: str) -> dict:
    row = db.one("SELECT status FROM lessons WHERE id=?", (lesson_id,))
    if db.one("SELECT 1 FROM posts WHERE project=? AND item_id=?", (PROJECT, lesson_id)):
        raise ValueError("this lesson is already posted")
    data, info, lang, wrong = check(cfg, lesson_id)
    if wrong:
        raise ValueError("fix the lesson first: " + "; ".join(wrong))
    out = resolve(cfg, "lessons") / "videos" / f"{data['id']}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    if row:
        db.x("DELETE FROM lessons WHERE id=?", (lesson_id,))       # an old approval must not cover the new video
    done = render.video(cfg, data["scenes"], lang, f"{info['course_name']}  {info['number']}/{info['total']}",
                        sum(map(ord, info["course"])), out, float(cfg["lessons"]["max_seconds"]))
    db.x("INSERT INTO lessons VALUES (?,?,?,?,?,?,'ready',?)",
         (data["id"], str(out), file_hash(out), json.dumps(data["texts"]), int(cfg["lessons"]["voice"] != "none"), done["seconds"], time.time()))
    return get(db, data["id"])


def get(db: DB, lesson_id: str) -> dict:
    row = db.one("SELECT * FROM lessons WHERE id=?", (lesson_id,))
    if not row:
        raise ValueError(f"make the video first: channelcrew-lessons make {lesson_id}")
    item = {**dict(row), "texts": json.loads(row["texts"])}
    if not Path(item["video"]).is_file() or file_hash(Path(item["video"])) != item["file_hash"]:
        raise ValueError(f"the video file is missing or was changed. Make it again: channelcrew-lessons make {lesson_id}")
    return item


def approve(db: DB, cfg: dict, lesson_id: str) -> Path:
    item = get(db, lesson_id)
    t = item["texts"]
    kit = youtube_kit.build(cfg, PROJECT, lesson_id, Path(item["video"]), t["title"], t["description"], t["tags"])
    db.x("UPDATE lessons SET status='approved' WHERE id=?", (lesson_id,))
    return kit


def approved(db: DB, lesson_id: str) -> dict:
    item = get(db, lesson_id)
    if item["status"] != "approved":
        raise ValueError(f"watch and approve this lesson first: channelcrew-lessons approve {lesson_id}")
    return item
