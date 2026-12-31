"""Optional lesson drafts from Google's Gemini, with the user's own key.

The answer is only ever a draft: its shape is checked, its code runs in the sealed container, a second request looks for
mistakes, and the user reads it before anything is made.
"""

from __future__ import annotations

import json
import re
import time

import requests

from channelcrew_core.config import secret
from channelcrew_core.safety import clean_text

from . import lesson as lessons
from . import runner

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
KEY = "GEMINI_API_KEY"

WRITE = """You are a patient teacher. Write ONE short coding lesson for a vertical video of 45 to 75 seconds.
Course: {course_name}, lesson {number} of {total}. Language: {version}.
The ONE idea of this lesson: {goal}
Already taught (you may use, do not teach again): {earlier}
Next lesson (tease it in one short line at the end): {next}
{extra}
Rules:
- Teach only that one idea, with an everyday comparison. Do not use anything that was not taught yet without saying what it is.
- The first sentence is a question or surprise that contains the main search words.
- 110 to 170 spoken words in total. "say" is spoken aloud: plain words, no symbols read out, no code.
- Every code box is complete and runs on its own: at most {max_lines} lines of {width} characters (9 lines in a quiz), always the same result,
  no input, files, internet, time or random numbers. It must print something. Every box is really run and checked.
- Everything must be true. If you are not sure, leave it out. No emoji.
- 6 to 9 scenes: first "title", last "outro", 2 or 3 of "code" or "quiz".
Return ONLY JSON:
{{"title": "at most 70 characters, starts with '{course_name} {number}/{total}:'", "description": "1 or 2 sentences",
"hashtags": ["1 or 2 for this lesson"], "tags": ["6 search phrases"], "sources": ["pages of the official documentation"],
"scenes": [
 {{"type":"title","text":"max 60 characters","say":"..."}},
 {{"type":"code","heading":"max 26","code":"...","output":"exactly what it prints","say":"..."}},
 {{"type":"code","fails":true, "...":"same fields; only if the lesson is about an error"}},
 {{"type":"points","heading":"max 26","items":["2 to 4, max 44 characters"],"say":"..."}},
 {{"type":"compare","left_title":"max 16","left":["1 to 4, max 30"],"right_title":"max 16","right":["1 to 4, max 30"],"say":"..."}},
 {{"type":"quiz","question":"max 50","code":"...","options":["exactly 3, max 34"],"answer":"A, B or C","say":"ask and say pause and guess","answer_say":"the answer and why"}},
 {{"type":"outro","text":"max 60: what to remember","say":"..."}}]}}"""

REVIEW = """You check coding lessons strictly. Language: {version}. The outputs shown are real: the code was run.
Find every statement that is false, misleading or outdated, every place where the narration does not match the code or its
output, and everything beyond the one idea "{goal}". Simple comparisons are fine if they do not mislead.
LESSON: {lesson}
Return ONLY JSON: {{"problems": ["what is wrong and how to fix it"]}}. An empty list means it is correct."""

FIX = """Correct this coding lesson. Keep the same JSON fields and limits, and change only what is needed.
PROBLEMS: {problems}
LESSON: {lesson}
Return ONLY the corrected JSON."""


class AIError(RuntimeError):
    pass


def ask(cfg: dict, prompt: str, wait=time.sleep) -> dict:
    """One request, with the next model tried when one is busy, over its limit or retired."""
    key, last = secret(KEY), ""
    for model in cfg["lessons"]["ai_models"]:
        if not re.fullmatch(r"[\w.-]+", str(model)):
            raise AIError(f"'{model}' in ai_models is not a model name")
        for attempt in range(2):
            try:
                res = requests.post(URL.format(model=model), headers={"x-goog-api-key": key}, timeout=180, allow_redirects=False,
                                    json={"contents": [{"parts": [{"text": prompt}]}],
                                          "generationConfig": {"responseMimeType": "application/json"}})
            except requests.RequestException as exc:
                last = f"no connection to Google ({type(exc).__name__})"      # never the full error: it can hold the request
            else:
                if res.status_code == 200:
                    return _parse(res)
                if res.status_code in (401, 403) or (res.status_code == 400 and "API key" in res.text):
                    raise AIError("Google refused the key. A new key can need a minute to work. See docs/keys/gemini.md")
                last = {429: "the free limit of this model is used up for now", 404: "this model does not exist any more"
                        }.get(res.status_code, f"Google answered with error {res.status_code}")
                if res.status_code < 500:
                    break
            wait(5 * (attempt + 1))
    raise AIError(f"no answer from the AI: {last}. Try later, or change lessons.ai_models in config.yaml")


def _parse(res) -> dict:
    try:
        parts = res.json()["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise AIError("the AI did not send a usable answer. Try again") from None
    return data


def _shown(data: dict) -> str:
    return json.dumps({k: data[k] for k in ("title", "description", "hashtags", "tags", "sources", "scenes")}, ensure_ascii=False)


def _check(info: dict, lang: dict, answer: dict) -> tuple[dict, list[str]]:
    keep = {k: answer.get(k) for k in ("title", "description", "hashtags", "tags", "sources", "scenes")}
    data = lessons.clean({"id": info["id"], "course": info["course"], "number": info["number"], "language": info["language"],
                          "written_by": "ai", **keep})
    wrong = lessons.problems(data, lang)
    return data, wrong or lessons.run_code(data, lang)


def draft(cfg: dict, info: dict, lang: dict, advice: list[str], say=print) -> tuple[dict, list[str]]:
    """-> (lesson, what is still doubtful)."""
    reason = runner.ready(lang)
    if reason:
        raise runner.Unavailable(reason)          # before using up any of the user's free requests
    extra = []
    if info["compares"]:
        extra.append(f"This lesson compares {' and '.join(map(str, info['compares']))}: recall each in one line, then show when to use which.")
    if info["quiz"]:
        extra.append("Include one quiz scene near the end.")
    if advice:
        extra.append("What worked on this channel before (follow it if it fits; the title still starts as required): "
                     + " ".join(clean_text(str(x), 120) for x in advice[:5]))
    say("Asking the AI for a draft...")
    answer = ask(cfg, WRITE.format(**{**info, "earlier": "; ".join(info["earlier"]) or "nothing yet", "next": info["next"] or "none: the last lesson"},
                                   version=lang["version"], max_lines=lang["max_lines"], width=lessons.MAX_WIDTH,
                                   extra="\n".join(extra)))
    wrong: list[str] = []
    for round_ in range(3):
        say("Running its code in the sealed container...")
        data, wrong = _check(info, lang, answer)
        if not wrong:
            say("Asking for a second look at the facts...")
            found = ask(cfg, REVIEW.format(version=lang["version"], goal=info["goal"], lesson=_shown(data))).get("problems")
            wrong = [clean_text(str(p), 300) for p in found if str(p).strip()][:8] if isinstance(found, list) else ["the second look gave no clear answer"]
            if not wrong:
                return data, []
        if round_ < 2:
            say(f"Found {len(wrong)} thing(s) to fix. Asking for a correction...")
            answer = ask(cfg, FIX.format(problems=json.dumps(wrong, ensure_ascii=False), lesson=_shown(data)))
    return data, wrong
