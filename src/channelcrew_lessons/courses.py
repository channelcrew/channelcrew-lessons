"""Courses: which lessons there are and in what order.

The teaching rule: one idea per lesson, nothing is used before it was taught, and "X vs Y" comes only after X and Y each
had their own lesson.
"""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

import yaml

from channelcrew_core.config import resolve
from channelcrew_core.safety import clean_text, safe_id

from . import languages


def folder(cfg: dict) -> Path:
    return resolve(cfg, "courses")


def built_in() -> list[str]:
    return sorted(f.name[:-5] for f in files(__package__).joinpath("courses").iterdir() if f.name.endswith(".yaml"))


def add(cfg: dict, name: str) -> Path:
    if name not in built_in():
        raise ValueError(f"no starter course '{name}'. There are: {', '.join(built_in())}")
    target = folder(cfg) / f"{name}.yaml"
    if target.exists():
        raise ValueError(f"you already have {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(files(__package__).joinpath("courses", f"{name}.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    return target


def names(cfg: dict) -> list[str]:
    return sorted(f.stem for f in folder(cfg).glob("*.yaml")) if folder(cfg).is_dir() else []


def problems(course) -> list[str]:
    """What breaks the teaching rule, in words the course author can act on."""
    if not isinstance(course, dict) or not isinstance(course.get("lessons"), list) or not course["lessons"]:
        return ["a course needs a list called 'lessons'"]
    out = [f"'{key}' is missing" for key in ("name", "language") if not course.get(key)]
    known = {str(c).lower() for c in course.get("assumes") or []}
    own: set[str] = set()
    for number, lesson in enumerate(course["lessons"], 1):
        where = f"lesson {number}"
        if not isinstance(lesson, dict) or bool(lesson.get("teaches")) == bool(lesson.get("compares")):
            out.append(f"{where} needs either 'teaches' (one idea) or 'compares' (ideas already taught)")
            continue
        if not str(lesson.get("goal") or "").strip():
            out.append(f"{where} needs a 'goal'")
        for need in lesson.get("needs") or []:
            if str(need).lower() not in known:
                out.append(f"{where} needs '{need}', which was not taught before it")
        if lesson.get("compares"):
            ideas = lesson["compares"]
            if not isinstance(ideas, list) or len(ideas) < 2:
                out.append(f"{where}: 'compares' needs a list of two or more ideas")
                continue
            out += [f"{where} compares '{idea}', which has no lesson of its own before it"
                    for idea in ideas if str(idea).lower() not in own]
            continue
        if not isinstance(lesson["teaches"], str):
            out.append(f"{where} teaches more than one idea: split it")
            continue
        idea = lesson["teaches"].lower()
        if idea in own:
            out.append(f"{where} teaches '{lesson['teaches']}' again")
        own.add(idea)
        known.add(idea)
    ids = [lesson_key(x) for x in course["lessons"] if isinstance(x, dict)]
    out += [f"two lessons have the same name: {key}" for key in sorted({k for k in ids if ids.count(k) > 1 and k})
            if not any("again" in p for p in out)]
    return out


def lesson_key(lesson: dict) -> str:
    raw = lesson.get("teaches") or "-vs-".join(map(str, lesson.get("compares") or []))
    return safe_id(str(raw).lower().replace(" ", "-"))


def load(cfg: dict, name: str) -> dict:
    path = folder(cfg) / f"{safe_id(name)}.yaml"
    if not path.is_file():
        have = ", ".join(names(cfg)) or "none yet"
        raise ValueError(f"no course '{name}' (you have: {have}). Add one: channelcrew-lessons course add python")
    course = yaml.safe_load(path.read_text(encoding="utf-8"))
    wrong = problems(course)
    if wrong:
        raise ValueError(f"{path.name}: " + "; ".join(wrong))
    languages.get(cfg, course["language"])
    return {"assumes": [], "hashtags": [], **course, "id": path.stem}


def lesson(course: dict, number: int) -> dict:
    """Everything the writer needs to know about one lesson."""
    if not 1 <= number <= len(course["lessons"]):
        raise ValueError(f"'{course['id']}' has lessons 1 to {len(course['lessons'])}")
    item, all_ = course["lessons"][number - 1], course["lessons"]
    return {"id": f"{safe_id(course['id'])[:24]}-{lesson_key(item)[:36]}", "course": course["id"], "language": course["language"],
            "number": number, "total": len(all_), "course_name": clean_text(str(course["name"]), 40),
            "goal": clean_text(str(item["goal"]), 300), "compares": item.get("compares") or [],
            "quiz": bool(item.get("quiz")), "earlier": [str(x["goal"]) for x in all_[:number - 1]],
            "next": str(all_[number]["goal"]) if number < len(all_) else ""}
