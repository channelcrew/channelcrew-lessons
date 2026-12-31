"""Draws the lesson video. Everything on screen is drawn here, so no one else's pictures or footage are used."""

from __future__ import annotations

import re
import subprocess
import textwrap
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import voice

W, H, FPS = 1080, 1920, 30
TOP, BOTTOM = 330, 1330            # the apps cover the top and bottom edges with their own buttons
PALETTES = [("#0f1035", "#2b1055", "#ffcc00", "#00e5ff"), ("#04293a", "#064663", "#ecb365", "#7cf5c3"),
            ("#1b1b2f", "#3c1053", "#f9ed69", "#08d9d6"), ("#0b3d20", "#14532d", "#fde047", "#a7f3d0"),
            ("#101820", "#20314a", "#fee715", "#7ee8fa")]
WHITE, INK, GREEN = (255, 255, 255), (18, 18, 28), (60, 190, 110)
THINK, PAUSE = 3.0, 0.35            # seconds to guess in a quiz, and between scenes


@lru_cache(maxsize=80)
def font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSansMono-Bold.ttf" if mono else "DejaVuSans-Bold.ttf"
    with files(__package__).joinpath("fonts", name).open("rb") as fh:
        return ImageFont.truetype(fh, size)


def unknown_letters(texts: list[str]) -> str:
    """Letters the fonts cannot draw (they would be empty boxes on screen)."""
    out = set()
    for mono in (False, True):
        face = font(40, mono)
        box = bytes(face.getmask("\uffff"))
        out |= {c for c in set("".join(texts)) if not c.isspace() and bytes(face.getmask(c)) == box}
    return "".join(sorted(out))


def output_lines(text: str) -> tuple[list[str], int]:
    """Program output as it fits on a phone: smaller letters first, then long lines are wrapped."""
    longest = max((len(x) for x in text.splitlines()), default=1)
    size = max(34, min(42, int(840 / longest / 0.602)))
    lines = [part for line in text.splitlines() for part in (textwrap.wrap(line, 40, replace_whitespace=False) or [""])] if longest > 40 else text.splitlines()
    return lines, size


def _rgb(color: str) -> tuple:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _ease(t: float) -> float:
    return 1 - (1 - max(0.0, min(1.0, t))) ** 3


def _wrap(text: str, face, width: int) -> list[str]:
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if face.getlength(longer) <= width or not lines[-1]:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def _fit(text: str, size: int, width: int, max_lines: int) -> tuple:
    """The biggest letters with which the text fits."""
    while True:
        lines = _wrap(text, font(size), width)
        if size <= 28 or (len(lines) <= max_lines and max(font(size).getlength(x) for x in lines) <= width):
            return font(size), lines
        size -= 4


def _block(d, text: str, center: tuple, size: int, width: int, max_lines: int, fill, alpha: float = 1.0) -> None:
    face, lines = _fit(text, size, width, max_lines)
    step = int(face.size * 1.25)
    y = center[1] - step * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        d.text((center[0], y + i * step), line, font=face, fill=(*fill, int(255 * alpha)), anchor="mm")


def _tokens(lang: dict):
    comment = re.escape(lang["comment"])
    # a single quote starts text, except in Rust where 'a can also be a lifetime
    single = r"'(?:\\.|[^'\\\n])'" if lang.get("key") == "rust" else r"'(?:\\.|[^'\\\n])*'"
    return re.compile(rf"(?P<note>{comment}.*$)|(?P<text>\"(?:\\.|[^\"\\\n])*\"|`[^`\n]*`|{single})|(?P<number>\b\d[\d_.]*\b)|(?P<word>\w+)|(?P<other>\s+|.)", re.M)


class Painter:
    def __init__(self, lang: dict, label: str, brand: str, palette: int):
        top, bottom, accent, second = (_rgb(c) for c in PALETTES[palette % len(PALETTES)])
        ramp = np.linspace(0, 1, H)[:, None, None]
        rows = np.array(top) * (1 - ramp) + np.array(bottom) * ramp
        self.base = Image.fromarray(np.repeat(rows, W, axis=1).astype("uint8"), "RGB")
        self.accent, self.second, self.words, self.pattern = accent, second, set(map(str, lang["keywords"])), _tokens(lang)
        d = ImageDraw.Draw(self.base, "RGBA")
        for x in range(0, W, 90):
            d.line((x, 0, x, H), fill=(255, 255, 255, 9), width=2)
        for y in range(0, H, 90):
            d.line((0, y, W, y), fill=(255, 255, 255, 9), width=2)
        face, lines = _fit(label, 38, 760, 1)
        half = face.getlength(lines[0]) / 2 + 32
        d.rounded_rectangle((W / 2 - half, 150, W / 2 + half, 216), 33, fill=(*second, 235))
        d.text((W / 2, 183), lines[0], font=face, fill=INK, anchor="mm")
        if brand:
            d.text((W / 2, 1560), brand, font=_fit(brand, 36, 800, 1)[0], fill=(255, 255, 255, 170), anchor="mm")
        d.rounded_rectangle((120, 1500, W - 120, 1510), 5, fill=(255, 255, 255, 50))

    def code(self, d, text: str, top: int, shown: int, size: int = 46) -> int:
        lines = text.rstrip().splitlines()
        size = min(size, int(850 / max(map(len, lines)) / 0.602))
        face, step = font(size, True), int(size * 1.42)
        end = top + 100 + step * len(lines)
        d.rounded_rectangle((70, top, W - 70, end), 28, fill=(*INK, 240), outline=(255, 255, 255, 60), width=3)
        for i, color in enumerate(((255, 95, 87), (255, 189, 46), (39, 201, 63))):
            d.ellipse((108 + i * 40, top + 26, 130 + i * 40, top + 48), fill=color)
        colors = {"note": (140, 150, 170), "text": (152, 224, 128), "number": (255, 184, 108), "word": (240, 240, 245), "other": (240, 240, 245)}
        cell = face.getlength("M")
        for row, line in enumerate(lines):
            for found in self.pattern.finditer(line):
                if shown <= 0:
                    return end
                part = found.group(0)[:shown]
                shown -= len(part)
                color = (255, 121, 198) if found.group("word") in self.words else colors[found.lastgroup]
                d.text((115 + cell * found.start(), top + 72 + row * step), part, font=face, fill=color)
            shown -= 1
        return end

    def output(self, d, text: str, top: int, alpha: float, bad: bool) -> None:
        lines, size = output_lines(text)
        color = (255, 120, 110) if bad else self.second
        step = int(size * 1.4)
        d.rounded_rectangle((70, top, W - 70, top + 86 + step * len(lines)), 24, fill=(0, 0, 0, int(190 * alpha)),
                            outline=(*color, int(255 * alpha)), width=4)
        d.text((112, top + 18), "ERROR" if bad else "OUTPUT", font=font(30), fill=(*color, int(255 * alpha)))
        for i, line in enumerate(lines):
            d.text((112, top + 64 + i * step), line, font=font(size, True), fill=(*WHITE, int(255 * alpha)))

    def scene(self, d, s: dict, t: float, length: float) -> None:
        if s.get("heading"):
            _block(d, s["heading"], (W / 2, 272), 52, 940, 1, self.accent)
        getattr(self, "_" + s["type"])(d, s, t, length)

    def _title(self, d, s, t, length):
        a = _ease(t / 0.4)
        _block(d, s["text"], (W / 2, 800 + int(60 * (1 - a))), 108, 900, 5, WHITE, a)
        d.rounded_rectangle((W / 2 - 160 * a, 1130, W / 2 + 160 * a, 1144), 7, fill=(*self.accent, 255))

    def _outro(self, d, s, t, length):
        a = _ease(t / 0.4)
        d.rounded_rectangle((90, 540, W - 90, 1120), 48, fill=(0, 0, 0, int(120 * a)), outline=(*self.accent, int(255 * a)), width=6)
        _block(d, s["text"], (W / 2, 830), 82, 800, 5, WHITE, a)

    def _code(self, d, s, t, length):
        typing = min(length * 0.5, 0.045 * len(s["code"]) + 0.3)
        rows, (lines, small) = len(s["code"].rstrip().splitlines()), output_lines(s["output"])
        below = 122 + int(small * 1.4) * len(lines)
        size = max(20, min(46, int((BOTTOM - TOP - 100 - below) / rows / 1.42)))
        top = max(TOP, int((TOP + BOTTOM - 100 - int(size * 1.42) * rows - below) / 2))
        end = self.code(d, s["code"], top, int(len(s["code"]) * t / typing), size)
        if t > typing:
            self.output(d, s["output"], end + 36, _ease((t - typing) / 0.3), bool(s.get("fails")))

    def _quiz(self, d, s, t, length):
        size = 42 if len(s["code"].rstrip().splitlines()) <= 7 else 34
        _block(d, s["question"], (W / 2, 300), 54, 940, 1, self.accent)
        y = self.code(d, s["code"], 370, 10 ** 6, size) + 30
        for i, option in enumerate(s["options"]):
            good = s.get("reveal") and i == "ABC".index(s["answer"])
            d.rounded_rectangle((90, y, W - 90, y + 92), 24, fill=(*GREEN, 235) if good else (255, 255, 255, 38),
                                outline=(*(GREEN if good else WHITE), 210), width=4)
            d.text((145, y + 46), "ABC"[i], font=font(48), fill=self.accent, anchor="mm")
            d.text((205, y + 46), option.replace("\n", " "), font=font(38, True), fill=WHITE, anchor="lm")
            y += 106
        left = length - t
        if not s.get("reveal") and left <= THINK:
            _block(d, f"Your guess? {int(left) + 1}", (W / 2, y + 34), 46, 900, 1, self.accent)

    def _points(self, d, s, t, length):
        gap = (BOTTOM - 380) // len(s["items"])
        for i, item in enumerate(s["items"]):
            a = _ease((t - i * length * 0.75 / len(s["items"])) / 0.35)
            if a <= 0:
                continue
            y, tall = 380 + i * gap, min(gap - 30, 230)
            d.rounded_rectangle((90, y, W - 90, y + tall), 32, fill=(255, 255, 255, int(40 * a)))
            d.ellipse((125, y + tall / 2 - 42, 209, y + tall / 2 + 42), fill=(*self.accent, int(255 * a)))
            d.text((167, y + tall / 2), str(i + 1), font=font(48), fill=(*INK, int(255 * a)), anchor="mm")
            _block(d, item, (600, y + tall / 2), 52, 700, 3, WHITE, a)

    def _compare(self, d, s, t, length):
        for side, (x, color) in enumerate(((60, self.accent), (555, self.second))):
            key = ("left", "right")[side]
            a = _ease((t - side * length * 0.3) / 0.35)
            if a <= 0:
                continue
            d.rounded_rectangle((x, 400, x + 465, 1280), 34, fill=(0, 0, 0, int(110 * a)), outline=(*color, int(255 * a)), width=6)
            _block(d, s[f"{key}_title"], (x + 232, 480), 56, 420, 1, color, a)
            for i, item in enumerate(s[key]):
                _block(d, item, (x + 232, 640 + i * 175), 44, 410, 3, WHITE, a)

    def caption(self, d, words: list, now: int) -> None:
        group = words[now // 4 * 4:now // 4 * 4 + 4]
        size = 68
        while size > 34 and font(size).getlength(" ".join(group)) > 940:
            size -= 4
        face = font(size)
        x = W / 2 - face.getlength(" ".join(group)) / 2
        for i, word in enumerate(group):
            d.text((x, 1410), word, font=face, fill=self.accent if i == now % 4 else WHITE, anchor="lm", stroke_width=6, stroke_fill=(0, 0, 0))
            x += face.getlength(word + " ")

    def frame(self, s: dict, t: float, length: float, now: int | None, progress: int) -> Image.Image:
        image = self.base.copy()
        d = ImageDraw.Draw(image, "RGBA")
        self.scene(d, s, t, length)
        if now is not None:
            self.caption(d, s["say"].split(), now)
        d.rounded_rectangle((120, 1500, 120 + max(10, progress), 1510), 5, fill=self.accent)
        return image


def beats(scenes: list[dict]) -> list[dict]:
    """A quiz becomes two parts: the question with time to think, then the answer."""
    out = []
    for s in scenes:
        if s["type"] == "quiz":
            out += [{**s, "pause": THINK}, {**s, "reveal": True, "say": s["answer_say"], "pause": 0.6}]
        else:
            out.append({**s, "pause": PAUSE})
    out[-1]["pause"] = 0.8
    return out


def video(cfg: dict, scenes: list[dict], lang: dict, label: str, palette: int, out: Path, max_seconds: float) -> dict:
    parts, sounds = beats(scenes), []
    for s in parts:
        sound = voice.speak(cfg, s["say"])
        s["spoken"], s["length"] = len(sound) / voice.RATE, len(sound) / voice.RATE + s["pause"]
        sounds += [sound, np.zeros(int(s["pause"] * voice.RATE), dtype="float32")]
        weights = np.cumsum([0] + [len(w) + 2 for w in s["say"].split()])
        s["times"] = weights / weights[-1] * s["spoken"]
    total = sum(s["length"] for s in parts)
    if total > max_seconds:
        raise ValueError(f"the lesson would be {total:.0f} seconds; the limit is {max_seconds:.0f}. Shorten what is said, or split the lesson")
    narration, partial = out.with_suffix(".wav"), out.with_suffix(".part.mp4")
    voice.save(np.concatenate(sounds), narration)
    level = [] if cfg["lessons"]["voice"] == "none" else ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(narration),
           *level, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-t", f"{total:.2f}", "-movflags", "+faststart", str(partial)]
    painter = Painter(lang, label, str(cfg["lessons"]["brand"]), palette)
    try:
        encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    except FileNotFoundError:
        raise RuntimeError("ffmpeg is not installed. See docs/setup.md") from None
    start, seen, data = 0.0, None, b""
    try:
        for s in parts:
            first = round(start * FPS)
            for n in range(first, round((start + s["length"]) * FPS)):
                t = (n - first) / FPS
                now = int(np.searchsorted(s["times"], t, "right")) - 1 if t < s["spoken"] else None
                bar = int(840 * n / FPS / total) // 6 * 6
                # frames that look the same are drawn once
                moving = s["type"] != "quiz" and _moving(s, t)
                state = (first, now, bar, int(s["length"] - t) if s["type"] == "quiz" else 0, n if moving else -1)
                if state != seen:
                    data, seen = painter.frame(s, t, s["length"], now, bar).tobytes(), state
                encoder.stdin.write(data)
            start += s["length"]
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("ffmpeg could not make the video")
    except BrokenPipeError:
        encoder.wait()
        raise RuntimeError("ffmpeg stopped while making the video") from None
    except BaseException:
        encoder.kill()
        encoder.wait()
        raise
    finally:
        narration.unlink(missing_ok=True)
        if encoder.returncode != 0:
            partial.unlink(missing_ok=True)
    partial.replace(out)
    return {"seconds": round(total, 1)}


def _moving(s: dict, t: float) -> bool:
    if s["type"] in ("title", "outro"):
        return t < 0.45
    if s["type"] == "code":
        return t < min(s["length"] * 0.5, 0.045 * len(s["code"]) + 0.3) + 0.4
    if s["type"] == "points":
        step = s["length"] * 0.75 / len(s["items"])
        return any(0 <= t - i * step < 0.4 for i in range(len(s["items"])))
    return any(0 <= t - side * s["length"] * 0.3 < 0.4 for side in (0, 1))
