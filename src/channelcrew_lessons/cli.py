"""The `channelcrew-lessons` command."""

from __future__ import annotations

import argparse
import sqlite3
import sys

from channelcrew_core import publish, support, youtube_kit
from channelcrew_core.config import load_config, resolve
from channelcrew_core.db import DB
from channelcrew_core.locks import lock
from channelcrew_core.safety import redact

from . import __version__, courses, languages, runner, work
from . import lesson as lessons


def _ask(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def _channel(cfg: dict, name: str) -> None:
    if name not in cfg["channels"]:
        raise ValueError(f"channel '{name}' is not in config.yaml. Run `channelcrew init` first")


def _languages(args, cfg, db) -> None:
    for key in languages.load(cfg):
        lang = languages.get(cfg, key)
        print(f"{key}: {lang['name']} | {runner.ready(lang) or 'ready'}")


def _install(args, cfg, db) -> None:
    lang = languages.get(cfg, args.language)
    print(f"Downloading {lang['image']} from Docker Hub...")
    runner.install(lang)
    print(f"{lang['name']} is ready.")


def _course_list(args, cfg, db) -> None:
    for name in courses.names(cfg):
        try:
            course = courses.load(cfg, name)
        except ValueError as exc:
            print(f"{name}: PROBLEM: {exc}")
            continue
        done = sum(lessons.path(cfg, courses.lesson(course, n + 1)["id"]).exists() for n in range(len(course["lessons"])))
        print(f"{name}: {course['name']} | {done} of {len(course['lessons'])} lessons started")
    print(f"Starter courses you can add: {', '.join(courses.built_in())}")


def _course_add(args, cfg, db) -> None:
    print(f"Added {courses.add(cfg, args.name)}\nChange it as you like, then: channelcrew-lessons course show {args.name}")


def _course_show(args, cfg, db) -> None:
    course = courses.load(cfg, args.name)
    print(f"{course['name']} ({course['language']}). The order follows the teaching rule.")
    for number in range(1, len(course["lessons"]) + 1):
        info = courses.lesson(course, number)
        print(f"{number:3} {'started' if lessons.path(cfg, info['id']).exists() else '       '} {info['id']}: {info['goal']}")


def _draft(args, cfg, db) -> None:
    file, doubts = work.draft(db, cfg, args.course, args.number, args.ai, args.replace)
    for doubt in doubts:
        print(f"CHECK THIS: {doubt}")
    print(f"{'AI draft' if args.ai else 'Lesson file'}: {file}\n{'Read and correct it' if args.ai else 'Fill it in'} with a text editor, then: "
          f"channelcrew-lessons check {file.stem}")


def _check(args, cfg, db) -> int:
    print("Running the code in the sealed container...")
    data, _, _, wrong = work.check(cfg, args.id)
    for scene in data["scenes"]:
        if scene.get("output"):
            print(f"\n{scene['code'].rstrip()}\n  prints:\n    " + scene["output"].replace("\n", "\n    "))
    print()
    for problem in wrong:
        print(f"PROBLEM: {problem}")
    if not wrong:
        print(f"The code is right. You still have to check the words. Then: channelcrew-lessons make {args.id}")
    return 1 if wrong else 0


def _make(args, cfg, db) -> None:
    print("Checking the code, then making the video. This can take a few minutes...")
    with lock(cfg, "lessons"):
        item = work.make(db, cfg, args.id)
    print(f"Video ({item['seconds']:.0f} s): {item['video']}\nWatch it to the end, then: channelcrew-lessons approve {args.id}")


def _approve(args, cfg, db) -> None:
    item = work.get(db, args.id)
    print(f"{item['texts']['title']}\n\n{item['texts']['description']}\n\nBefore you approve:\n- You watched it to the end.\n"
          "- Everything said and shown is true.\n- It teaches in your own way and does not copy someone else's lesson.")
    if not _ask("Is all of this right?"):
        print("Not approved.")
        return
    kit = work.approve(db, cfg, args.id)
    print(f"Approved.\nYouTube: follow STEPS.txt in {kit}\n  then: channelcrew-lessons posted {args.id} VIDEO_LINK\n"
          f"Instagram: channelcrew-lessons reel {args.id}")


def _support(db) -> None:
    line = support.message(db)
    if line:
        print(f"\n{line}")


def _posted(args, cfg, db) -> None:
    _channel(cfg, args.channel)
    work.approved(db, args.id)
    try:
        youtube_kit.record(db, work.PROJECT, args.id, args.channel, args.url)
    except sqlite3.IntegrityError:
        raise ValueError("this lesson is already saved as posted on YouTube") from None
    print("Saved.")
    _support(db)


def _reel(args, cfg, db) -> None:
    _channel(cfg, args.channel)
    item = work.approved(db, args.id)
    label = bool(item["narrated"]) or args.ai            # Instagram wants realistic AI voices labelled
    print(f"Video: {item['video']}\nAI label: {'yes' if label else 'no'}\nCaption:\n{item['texts']['caption']}\n")
    if not _ask("Post this publicly on Instagram now?"):
        print("Nothing was posted.")
        return
    print("Posting. This can take a few minutes...")
    _, link = publish.post_reel(db, cfg, work.PROJECT, args.id, args.channel, item["video"], item["texts"]["caption"], label)
    print(f"Posted: {link or 'live, but Instagram did not return the link'}")
    _support(db)


def _reel_clear(args, cfg, db) -> None:
    if _ask(f"Have you checked Instagram, and '{args.id}' is NOT there?"):
        publish.clear_unfinished(db, work.PROJECT, args.id, args.channel)
        print("Cleared. You can post it again.")
    else:
        print("Nothing was changed.")


def _list(args, cfg, db) -> None:
    files = sorted(lessons.folder(cfg).glob("*.yaml")) if lessons.folder(cfg).is_dir() else []
    if not files:
        print("No lessons yet: channelcrew-lessons draft COURSE")
    for file in files:
        row = db.one("SELECT status FROM lessons WHERE id=?", (file.stem,))
        online = ", ".join(r["platform"] for r in db.q("SELECT platform FROM posts WHERE project=? AND item_id=?", (work.PROJECT, file.stem)))
        print(f"{file.stem}: {row['status'] if row else 'draft'}{' | posted: ' + online if online else ''}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="channelcrew-lessons", description="Make short vertical coding lessons whose code is really run.")
    parser.add_argument("--version", action="version", version=__version__)
    top = parser.add_subparsers(required=True, metavar="command")

    def command(where, name, func, text, *names):
        item = where.add_parser(name, help=text, description=text)
        if func:
            item.set_defaults(func=func)
        for arg in names:
            item.add_argument(arg)
        return item

    sub = command(top, "languages", None, "programming languages").add_subparsers(required=True, metavar="action")
    command(sub, "list", _languages, "show the languages and whether they are ready")
    command(sub, "install", _install, "download the official container image of a language", "language")
    sub = command(top, "course", None, "your courses").add_subparsers(required=True, metavar="action")
    command(sub, "list", _course_list, "show your courses")
    command(sub, "add", _course_add, "copy a starter course to your folder", "name")
    command(sub, "show", _course_show, "show the lessons and check their order", "name")

    item = command(top, "draft", _draft, "start the next lesson of a course", "course")
    item.add_argument("--number", type=int, help="a certain lesson instead of the next one")
    item.add_argument("--ai", action="store_true", help="let Google's Gemini write a draft, with your own key")
    item.add_argument("--replace", action="store_true", help="write an existing lesson file again")
    command(top, "check", _check, "run the lesson's code and check the file", "id")
    command(top, "make", _make, "make the video", "id")
    command(top, "approve", _approve, "approve a lesson you have watched", "id")
    command(top, "posted", _posted, "save the link after you upload to YouTube", "id", "url").add_argument("--channel", default="main")
    item = command(top, "reel", _reel, "post an approved lesson to Instagram (asks first)", "id")
    item.add_argument("--channel", default="main")
    item.add_argument("--ai", action="store_true", help="add Instagram's AI label even without the narrator")
    command(top, "reel-clear", _reel_clear, "allow a new try after an interrupted Reel", "id").add_argument("--channel", default="main")
    command(top, "list", _list, "list your lessons")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = _parser().parse_args(argv)
    try:
        cfg = load_config(defaults=work.DEFAULTS)
        with DB(resolve(cfg, cfg["paths"]["db"])) as db:
            db.add_schema(work.SCHEMA)
            return args.func(args, cfg, db) or 0
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.", file=sys.stderr)
        return 130
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"Error: {redact(str(exc))}", file=sys.stderr)
        return 1
