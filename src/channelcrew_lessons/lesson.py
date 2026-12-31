"""A lesson file: what is said and shown, as YAML the user can read and edit. Nothing here trusts the file's content."""

from __future__ import annotations

from pathlib import Path

import yaml

from channelcrew_core import instagram, youtube_kit
from channelcrew_core.config import resolve
from channelcrew_core.safety import clean_text, safe_id

from . import languages, render, runner

MAX_WIDTH = 40              # characters: more is unreadable on a phone
FIELDS = {"title": ("text",), "code": ("code",), "quiz": ("question", "code", "options", "answer"), "points": ("items",),
          "compare": ("left_title", "left", "right_title", "right"), "outro": ("text",)}
LENGTHS = {"text": 60, "heading": 26, "question": 50, "left_title": 16, "right_title": 16}
LISTS = {"items": (2, 4, 44), "options": (3, 3, 34), "left": (1, 4, 30), "right": (1, 4, 30)}

EXAMPLE = """\
# {goal}
# Fill in this lesson, then run:  channelcrew-lessons check {id}
# Shown text and narration must be your own words. The output of each code box is filled in by really running the code.
id: {id}
course: {course}
number: {number}
language: {language}
written_by: me
title: "{course_name} {number}/{total}: YOUR TITLE"
description: "One or two sentences about what people learn."
hashtags: []            # extra ones for this lesson
tags: []                # YouTube search tags
sources: []             # pages you checked, for example {docs}
scenes:
- type: title
  text: "A short question or surprising fact"
  say: "What the narrator says while this is on screen."
- type: code
  heading: "Try it"
  code: |
    YOUR CODE
  say: "What happens in this code and why."
- type: points          # 2 to 4 short lines, shown one by one
  heading: "Remember"
  items: ["First point", "Second point"]
  say: "The same points in a full sentence."
# More kinds you can use:
# - type: code            # code that is meant to fail
#   fails: true
# - type: quiz
#   question: "What does this print?"
#   code: |
#     YOUR CODE
#   options: ["1", "2", "3"]
#   answer: B
#   say: "What does this print? Pause and guess."
#   answer_say: "It is B, because..."
# - type: compare
#   left_title: "One"
#   left: ["short", "short"]
#   right_title: "Other"
#   right: ["short", "short"]
#   say: "..."
- type: outro
  text: "The one thing to remember"
  say: "The one thing to remember, and what comes next."
"""


def folder(cfg: dict) -> Path:
    return resolve(cfg, "lessons")


def path(cfg: dict, lesson_id: str) -> Path:
    return folder(cfg) / f"{safe_id(lesson_id)}.yaml"


def load(cfg: dict, lesson_id: str) -> dict:
    file = path(cfg, lesson_id)
    if not file.is_file():
        raise ValueError(f"no lesson '{lesson_id}'. Your lessons: channelcrew-lessons list")
    data = yaml.safe_load(file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{file.name} is not a lesson")
    return {**data, "id": file.stem}


class _Block(yaml.SafeDumper):
    """Writes code as readable blocks instead of one long quoted line."""


_Block.add_representer(str, lambda dumper, text: dumper.represent_scalar(
    "tag:yaml.org,2002:str", text, style="|" if "\n" in text else None))


def save(cfg: dict, data: dict, note: str = "") -> Path:
    file = path(cfg, data["id"])
    file.parent.mkdir(parents=True, exist_ok=True)
    head = "".join(f"# {line}\n" for line in note.splitlines())
    file.write_text(head + yaml.dump(data, Dumper=_Block, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    return file


def template(cfg: dict, info: dict) -> Path:
    file = path(cfg, info["id"])
    file.parent.mkdir(parents=True, exist_ok=True)
    values = {k: str(v).replace('"', "'") for k, v in info.items()}
    file.write_text(EXAMPLE.format(**values, docs=languages.get(cfg, info["language"])["docs"]), encoding="utf-8")
    return file


def clean(data: dict) -> dict:
    """Same lesson with plain, tidy values. Wrong shapes are left for problems() to report."""
    out = {**data, "title": clean_text(str(data.get("title") or ""), 200),
           "description": clean_text(str(data.get("description") or ""), 1500)}
    for key in ("hashtags", "tags", "sources"):
        out[key] = [clean_text(str(x), 200) for x in data.get(key) or [] if str(x).strip()] if isinstance(data.get(key) or [], list) else []
    scenes = []
    for scene in data.get("scenes") if isinstance(data.get("scenes"), list) else []:
        if not isinstance(scene, dict):
            scenes.append({"type": "?"})
            continue
        scene = dict(scene)
        for key in ("type", "say", "answer_say", "answer", *LENGTHS):
            if key in scene:
                scene[key] = " ".join(clean_text(str(scene[key]), 600).split())
        for key in LISTS:
            if isinstance(scene.get(key), list):
                scene[key] = [clean_text(str(x), 200) for x in scene[key]]
        if "code" in scene:
            scene["code"] = clean_text(str(scene["code"]).replace("\r\n", "\n").rstrip().lstrip("\n").replace("\t", "    ") + "\n", 4000)
        scenes.append(scene)
    out["scenes"] = scenes
    return out


def problems(data: dict, lang: dict) -> list[str]:
    """What is wrong with the shape of a cleaned lesson. The code itself is checked by run_code()."""
    out, scenes = [], data["scenes"]
    if not data["title"]:
        out.append("the lesson needs a title")
    if not 3 <= len(scenes) <= 12:
        out.append(f"a lesson needs 3 to 12 scenes, this one has {len(scenes)}")
    if scenes and (scenes[0]["type"] != "title" or scenes[-1]["type"] != "outro"):
        out.append("the first scene must be a title and the last an outro")
    if not any(s["type"] in ("code", "quiz") for s in scenes):
        out.append("a coding lesson needs at least one code or quiz scene")
    if "YOUR " in str(data):
        out.append("some of the example text is still in the file: look for YOUR")
    for number, scene in enumerate(scenes, 1):
        kind, where = scene["type"], f"scene {number} ({scene['type']})"
        if kind not in FIELDS:
            out.append(f"scene {number}: unknown type. Use {', '.join(FIELDS)}")
            continue
        missing = [k for k in (*FIELDS[kind], "say", *(["answer_say"] if kind == "quiz" else [])) if not scene.get(k)]
        if missing:
            out.append(f"{where} needs: {', '.join(missing)}")
            continue
        out += [f"{where}: '{k}' is longer than {n} characters" for k, n in LENGTHS.items() if len(scene.get(k, "")) > n]
        for key in (k for k in FIELDS[kind] if k in LISTS):
            low, high, size = LISTS[key]
            if not isinstance(scene[key], list) or not low <= len(scene[key]) <= high:
                out.append(f"{where}: '{key}' needs {low} to {high} entries" if low != high else f"{where}: '{key}' needs {low} entries")
            elif any(len(x) > size for x in scene[key]):
                out.append(f"{where}: an entry in '{key}' is longer than {size} characters")
        if kind == "quiz" and scene["answer"] not in ("A", "B", "C"):
            out.append(f"{where}: the answer must be A, B or C")
        if "code" in FIELDS[kind]:
            lines = scene["code"].rstrip().splitlines()
            most = min(9, lang["max_lines"]) if kind == "quiz" else lang["max_lines"]
            if len(lines) > most or max(map(len, lines), default=0) > MAX_WIDTH:
                out.append(f"{where}: code can be at most {most} lines of {MAX_WIDTH} characters")
    return out


def run_code(data: dict, lang: dict) -> list[str]:
    """Runs every code box and puts the REAL output in the lesson. Returns what does not match."""
    reason = runner.ready(lang)
    if reason:
        raise runner.Unavailable(reason)
    out = []
    for number, scene in enumerate(data["scenes"], 1):
        if scene["type"] not in ("code", "quiz"):
            continue
        where, claimed = f"scene {number}", scene.pop("output", None)
        # the code is shown with spaces; languages that care about tabs accept both
        res = runner.run(lang, scene["code"])
        wants_failure = bool(scene.get("fails"))
        if not res["ok"] and not wants_failure:
            out.append(f"{where}: the code fails: {res['error']}")
            continue
        if res["ok"] and wants_failure:
            out.append(f"{where}: marked 'fails: true', but the code works")
            continue
        real = "\n".join(x for x in (res["output"], res["error"]) if x)
        scene["output"] = real
        if not real:
            out.append(f"{where}: the code prints nothing, so there is nothing to show")
        elif scene["type"] == "code" and claimed is not None and runner.tidy(claimed) != real:
            out.append(f"{where}: the file says it prints {claimed!r}, but it really prints {real!r}. Check the narration too")
        elif scene["type"] == "code" and len(render.output_lines(real)[0]) > 6:
            out.append(f"{where}: prints {len(render.output_lines(real)[0])} lines; at most 6 fit on the screen")
        if scene["type"] == "quiz":
            right = [i for i, option in enumerate(scene["options"]) if runner.tidy(option) == real]
            if right != ["ABC".index(scene["answer"])]:
                out.append(f"{where}: the code prints {real!r}, so exactly that option, and only that one, must be the answer")
    return out


def texts(data: dict, info: dict, lang: dict, course_tags: list) -> dict:
    """Title, description and caption, checked against both platforms' limits."""
    seen: dict[str, str] = {}
    for tag in [*lang["hashtags"][:1], *course_tags, *data["hashtags"], *lang["hashtags"][1:]]:
        plain = "".join(c for c in str(tag) if c.isalnum() or c == "_")
        if plain:
            seen.setdefault(plain.lower(), plain)
    tags = list(seen.values())[:5]
    parts = [data["description"], f"Lesson {info['number']} of {info['total']} in {info['course_name']}.",
             "Sources: " + ", ".join(data["sources"][:3]) if data["sources"] else "", " ".join(f"#{t}" for t in tags)]
    result = {"title": data["title"], "tags": [t.replace(",", " ") for t in data["tags"]][:12] or tags,
              "description": "\n\n".join(p for p in parts if p),
              "caption": "\n\n".join(p for p in (data["description"] or data["title"], parts[1], parts[3]) if p)}
    youtube_kit.check(result["title"], result["description"], result["tags"])
    instagram.check_caption(result["caption"])
    return result
