"""Draw animated expressions over each pet's existing idle sprite."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from build_sprites import BUNNY, DEER, NEAREST

ASSETS = Path(__file__).resolve().parents[1] / "assets"
PETS = BUNNY, DEER
FRAMES = 4
TITLES = {
    "joy": "开心",
    "laugh": "大笑",
    "pout": "生气噘嘴",
    "sad": "难过",
    "cry": "掉眼泪",
    "fond": "好喜欢",
    "flutter": "心动",
    "think": "认真思考",
    "surprise": "惊讶",
    "shy": "害羞脸红",
    "wink": "眨一眼",
    "smug": "得意偷笑",
    "yawn": "犯困打哈欠",
    "puzzled": "疑惑",
    "sparkle": "星星眼",
    "dizzy": "晕乎乎",
    "blank": "呆住",
    "panic": "慌慌张张",
    "proud": "神气",
    "kiss": "飞吻",
}
HEART = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")
SMALL_HEART = ("01010", "11111", "01110", "00100")
SPARK = ("00100", "00100", "11111", "00100", "00100")


class Face:
    def __init__(self, base, pet):
        self.image = base.copy()
        self.draw = ImageDraw.Draw(self.image)
        self.bunny = pet == BUNNY
        self.ink = "#312539" if self.bunny else "#533126"
        self.shadow = "#655576" if self.bunny else "#a65d50"
        self.pale = "#fff2ef" if self.bunny else "#fff1da"
        self.blush = "#e195ab" if self.bunny else "#efa096"
        self.centers = (38, 55) if self.bunny else (40, 56)
        self.eye_y = 45
        self.mouth_x = 47 if self.bunny else 48
        self.mouth_y = 54 if self.bunny else 53
        if self.bunny:
            for x0, x1 in ((32, 44), (50, 61)):
                for y in range(39, 51):
                    for x in range(x0, x1):
                        behind = base.getpixel((x, 35 + ((y - 39) % 4)))
                        self.image.putpixel((x, y), behind)
            # Keep the pink nose, ears, chin contour and all six whisker marks.
            for y in range(52, 56):
                for x in range(41, 54):
                    if max(base.getpixel((x, y))[:3]) < 120:
                        self.image.putpixel((x, y), base.getpixel((x, 36 + (y % 3))))
        else:
            for cx in self.centers:
                for y in range(42, 49):
                    for x in range(cx - 3, cx + 4):
                        self.image.putpixel((x, y), base.getpixel((x, 34 + ((y - 42) % 5))))

    def line(self, points, color=None, width=1):
        self.draw.line(points, fill=color or self.ink, width=width)

    def stamp(self, x, y, pattern, color):
        for dy, row in enumerate(pattern):
            for dx, bit in enumerate(row):
                if bit == "1":
                    self.draw.point((x + dx, y + dy), fill=color)

    def open_eye(self, x, y, gaze=0, mood="normal", tall=False, glint=True):
        if not self.bunny:
            x += gaze
            radius = 3 if tall else 2
            self.draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                              fill=self.ink, outline=self.shadow)
            self.draw.point((x - 1, y - 1), fill=self.pale if glint else self.shadow)
            return
        r, down = (5, 5) if tall else (4, 4)
        self.draw.polygon([(x - 2, y - r), (x + 2, y - r), (x + 4, y - r + 2),
                           (x + 4, y + down - 2), (x + 2, y + down), (x - 2, y + down),
                           (x - 4, y + down - 2), (x - 4, y - r + 2)],
                          fill=self.pale, outline=self.ink)
        px = x + 1 + gaze
        self.draw.ellipse((px - 2, y - r + 1, px + 2, y + (1 if tall else 2)), fill=self.ink)
        if mood == "sad":
            self.line([(x - 2, y + 3), (x + 1, y + 3)], "#b6d9ee")
        if glint:
            self.draw.point((px - 1, y - r + 2), fill="#fffef8")
            if tall or mood == "fond":
                self.draw.point((px + 1, y), fill="#e8bbcb")

    def eyes(self, mode, tick=0, gaze=0):
        for i, x in enumerate(self.centers):
            y = self.eye_y + ((1, 1, 2, 1)[tick] if mode == "sad" else 0)
            if mode == "wink" and i == 0:
                self.line([(x - 4, y + 1), (x, y - 2 + tick % 2), (x + 4, y + 1)], width=2)
                continue
            if mode in {"yawn", "kiss", "blank", "proud"}:
                rise = 2 if mode in {"kiss", "proud"} else 0
                drop = 2 if mode == "yawn" else 0
                self.line([(x - 3, y + drop + tick % 2), (x, y + drop - rise), (x + 3, y + drop)], width=2)
                continue
            if mode == "smug":
                self.open_eye(x, y, 1, mood="pout", glint=False)
                self.line([(x - 4, y - 1), (x + 4, y - 3 + i)], self.shadow, 2)
                continue
            if mode == "sparkle":
                self.draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill="#553147", outline=self.ink)
                self.stamp(x - 2, y - 2 - (tick % 2), SPARK, "#fff4b5")
                self.draw.point((x + 2, y + 2), fill="#f7a49c")
                continue
            if mode == "dizzy":
                offset = (tick + i) % 2
                self.line([(x + 3, y + 1), (x + 2, y - 2), (x - 1, y - 3),
                           (x - 3, y - 1), (x - 2, y + 2), (x + 1, y + 2), (x + offset, y)], width=1)
                continue
            if mode in {"joy", "laugh", "cry"}:
                r = 4 if self.bunny else 3
                if mode == "laugh":
                    self.line([(x - r, y - 1), (x - 1, y + 1), (x + 1, y + 1), (x + r, y - 2)],
                              width=2 if tick % 2 else 1)
                elif mode == "cry":
                    j = 1 if i == 0 else -1
                    self.line([(x - 3 * j, y - 2), (x + j, y), (x - 2 * j, y + 3)], width=2)
                else:
                    y += tick % 2
                    self.line([(x - r, y + 2), (x - 2, y), (x, y - 1), (x + 2, y), (x + r, y + 2)])
                continue
            if mode == "heart":
                size = HEART if self.bunny else SMALL_HEART
                left = x - (len(size[0]) // 2)
                self.stamp(left, y - 3, size, "#b64873")
                self.stamp(left, y - 4, size, "#e46d96")
                self.draw.point((left + 2, y - 3), fill="#fff3ef")
                continue
            self.open_eye(x, y, gaze, mode, mode == "wide", glint=(mode != "pout"))

    def brows(self, mode, tick=0):
        x, z = self.centers
        y = 39 if self.bunny else 40
        if mode == "anger":
            self.line([(x - 3, y - 2), (x + 3, y + 1)], self.ink, 2)
            self.line([(z - 3, y + 1), (z + 3, y - 2)], self.ink, 2)
        elif mode == "sad":
            lift = 1 if tick == 1 else 0
            self.line([(x - 3, y + 1), (x, y - 1), (x + 2, y - 2 - lift)], self.shadow)
            self.line([(z - 2, y - 2 - lift), (z, y - 1), (z + 3, y + 1)], self.shadow)
        else:
            self.line([(x - 2, y), (x, y - (2 if tick % 2 else 1)), (x + 2, y - 1)], self.shadow)
            self.line([(z - 2, y - 1), (z + 1, y - 1)], self.shadow)

    def mouth(self, mode, tick=0):
        x, y = self.mouth_x, self.mouth_y
        if mode == "laugh":
            w = (5, 6, 6, 5)[tick]
            self.draw.polygon([(x - w, y - 1), (x + w, y - 1), (x + w - 1, y + 2),
                               (x + 2, y + 4), (x - 2, y + 4), (x - w + 1, y + 2)],
                              fill=self.ink)
            self.line([(x - w + 2, y), (x + w - 2, y)], self.pale)
            self.line([(x - 2, y + 3), (x + 2, y + 3)], "#e48294")
        elif mode == "surprise":
            w = 1 if tick == 2 else 2
            self.draw.ellipse((x - w, y - 1, x + w, y + 3), fill=self.ink)
            self.draw.point((x, y + 2), fill="#d47b88")
        elif mode == "cry":
            drop = 1 if tick == 3 else 0
            self.draw.polygon([(x - 4, y + 2), (x - 2, y), (x + 2, y), (x + 4, y + 2),
                               (x + 2, y + 3 + drop), (x - 2, y + 3 + drop)], fill=self.ink)
            self.line([(x - 1, y + 2), (x + 2, y + 2)], "#e18d98")
        elif mode == "sad":
            dip = 1 if tick == 3 else 0
            self.line([(x - 3, y + 2 + dip), (x - 1, y), (x + 1, y), (x + 3, y + 2 + dip)])
        elif mode == "pout":
            self.line([(x - 3, y + 1), (x - 1, y), (x + 1, y + 1), (x + 3, y)], self.ink, 2)
            self.draw.point((x + 1, y + 3), fill=self.blush)
        elif mode == "think":
            self.line([(x + 1, y + 1), (x + 3, y), (x + 4, y)], self.ink)
        elif mode == "yawn":
            w = (2, 3, 4, 3)[tick]
            self.draw.ellipse((x - w, y - 1, x + w, y + 4), fill=self.ink)
            self.line([(x - 1, y + 3), (x + 1, y + 3)], "#e78da1")
        elif mode in {"dizzy", "panic"}:
            self.line([(x - 4, y + 2), (x - 2, y), (x, y + 2), (x + 2, y), (x + 4, y + 2)], width=2)
        elif mode == "blank":
            self.line([(x - 2, y + 1), (x + 2, y + 1)])
        elif mode == "puzzled":
            self.line([(x - 3, y + 2), (x - 1, y + 1), (x + 2, y + (tick % 2)), (x + 4, y + 2)])
        elif mode == "smug":
            self.line([(x - 4, y + 1), (x - 1, y + 2), (x + 2, y + 1), (x + 4, y - 1)])
            self.draw.point((x + 3, y), fill=self.pale)
        elif mode == "kiss":
            self.line([(x - 1, y), (x, y - 1), (x + 2, y), (x, y + 1), (x + 2, y + 2), (x, y + 3)])
            self.draw.point((x + 2, y + 1), fill=self.blush)
        else:
            width = 4 if mode == "joy" else 3
            self.line([(x - width, y), (x - 1, y + 2), (x + 1, y + 2), (x + width, y)], self.ink)
            if mode == "joy":
                self.draw.point((x, y + 1), fill="#e18e9f")

    def cheeks(self, strong=False, shy=False):
        for cx in ((31, 61) if self.bunny else (34, 62)):
            self.line([(cx - 2, 51), (cx + 2, 51)], self.blush)
            if strong:
                self.line([(cx - 2, 52), (cx + 1, 52)], self.blush)
                self.draw.point((cx - 1, 50), fill="#fbc1c3")
            if shy:
                self.line([(cx - 1, 50), (cx - 2, 52)], "#ffd0cd")
                self.line([(cx + 1, 50), (cx, 52)], "#ffd0cd")

    def tears(self, tick):
        for i, x in enumerate(self.centers):
            y = 47 + (tick + i) % 3
            direction = -1 if i == 0 else 1
            self.line([(x + direction * 2, y), (x + direction * 3, y + 2),
                       (x + direction * 3, y + 4)], "#8ab8dc", 2)
            self.draw.point((x + direction * 3, y + 1), fill="#e7f6f7")
            if tick in {1, 2}:
                self.draw.point((x + direction * 5, y + 6), fill="#9dcbe8")

    def effect(self, pose, tick):
        side = 72 if self.bunny else 78
        x, y = side + (tick % 2), 35 - tick * 2
        if pose in {"fond", "flutter"}:
            color = "#f28eb0" if pose == "fond" else "#ef7499"
            self.stamp(x, y, SMALL_HEART, color)
            if pose == "flutter":
                self.stamp(x + 5, y - 8 + (tick % 2), HEART, "#e2658c")
                self.stamp(14 - tick, y + 5, SMALL_HEART, "#f6a8bc")
        elif pose in {"joy", "laugh", "surprise"}:
            self.stamp(x, y, SPARK, "#efbb73" if pose == "surprise" else "#f6ca7a")
            if pose != "joy":
                self.draw.point((x + 5, y - 3), fill="#e89994")
                if pose == "laugh":
                    self.stamp(15 - tick, y + 4, SPARK, "#f2ba82")
        elif pose == "think":
            for i in range(min(tick + 1, 3)):
                self.draw.rectangle((x + i * 4, 36, x + i * 4 + 1, 37), fill="#ad89b4")
        elif pose == "pout":
            self.line([(x, y + 1), (x + 2, y + 2), (x + 5, y), (x + 7, y + 1)], "#d87582")
            self.line([(x + 2, y + 3), (x + 3, y + 5)], "#d87582")
        elif pose == "shy":
            self.draw.point((side, 39 - (tick % 2)), fill="#e6a0b4")
            self.draw.point((side + 3, 37 - (tick % 2)), fill="#f2b9c4")
        elif pose == "wink":
            self.stamp(side + tick, y, SPARK, "#ffc474")
        elif pose == "smug":
            self.draw.line((side, 36 - tick, side + 3, 37 - tick), fill="#bd8baf", width=2)
        elif pose == "yawn":
            self.stamp(side + tick, 29 - 2 * tick, ("111", "001", "010", "100", "111"), "#9376b2")
        elif pose == "puzzled":
            self.stamp(side + 1, 33 - (tick % 2), ("01110", "10001", "00010", "00100", "00000", "00100"), "#8c72ac")
        elif pose in {"sparkle", "proud"}:
            self.stamp(side + tick, y, SPARK, "#f0ba62")
            self.stamp(12 - tick, y - 4, SPARK, "#e6a48a")
        elif pose == "dizzy":
            self.stamp(side + tick, y, SPARK, "#c28fcf")
            self.stamp(16 - tick, y - 4, SPARK, "#edae80")
        elif pose == "blank":
            for i in range(1 + tick):
                self.draw.point((side + i * 3, 37), fill="#a6a0b2")
        elif pose == "panic":
            self.stamp(side + (tick % 2), 40 + tick * 2, ("0010", "0110", "1111", "1111", "0110"), "#92c9e5")
        elif pose == "kiss":
            self.stamp(side + tick, 44 - tick * 3, SMALL_HEART, "#e67a9f")


def expression(base, pet, pose, tick):
    face = Face(base, pet)
    gazes = (0, 0, 0, 0)
    if pose in {"think", "puzzled"}:
        gazes = (-1, -1, -1, 0)
    elif pose == "shy":
        gazes = (-1, 0, 1, 1)
    eyes = {"flutter": "heart", "surprise": "wide", "panic": "wide"}.get(pose, pose)
    face.eyes(eyes, tick, gazes[tick])
    if pose in {"pout", "sad", "cry", "think", "surprise", "puzzled", "panic", "proud"}:
        face.brows({"pout": "anger", "cry": "sad"}.get(pose, pose), tick)
    mouth = "laugh" if pose == "laugh" else pose
    face.mouth(mouth, tick)
    if pose in {"joy", "laugh", "fond", "flutter", "shy", "pout"}:
        face.cheeks(pose in {"laugh", "flutter", "shy"}, pose == "shy" or (pose == "flutter" and tick % 2))
    if pose == "cry":
        face.tears(tick)
    face.effect(pose, tick)
    return face.image


def build(preview=None):
    source = json.loads((ASSETS / "anchors.json").read_text(encoding="utf-8"))
    output_anchors = {}
    for pet in PETS:
        directory = ASSETS / "characters" / pet
        base = Image.open(directory / "idle" / "00.png").convert("RGBA")
        output_anchors[pet] = {}
        for pose in TITLES:
            folder = directory / f"expr_{pose}"
            folder.mkdir(exist_ok=True)
            for tick in range(FRAMES):
                image = expression(base, pet, pose, tick)
                image.save(folder / f"{tick:02d}.png", optimize=True)
            output_anchors[pet][f"expr_{pose}"] = [source[pet]["idle"][0]] * FRAMES
    result = json.dumps(output_anchors, ensure_ascii=False, separators=(",", ":")) + "\n"
    (ASSETS / "expression_anchors.json").write_text(result, encoding="utf-8")
    if preview:
        draw_preview(preview)


def draw_preview(path):
    page = Image.new("RGB", (1240, ((len(TITLES) + 4) // 5) * 243), "#f8ece4")
    draw = ImageDraw.Draw(page)
    windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
    try:
        font = ImageFont.truetype(str(windows / "Fonts" / "msyh.ttc"), 17)
    except OSError:
        font = ImageFont.load_default()
    for index, (pose, title) in enumerate(TITLES.items()):
        x, y = (index % 5) * 248 + 6, (index // 5) * 243 + 6
        draw.rounded_rectangle((x, y, x + 235, y + 230), radius=12,
                               fill="#fff9f4", outline="#dec7ba", width=2)
        draw.text((x + 15, y + 11), title, fill="#754754", font=font)
        for n, pet in enumerate(PETS):
            for t, tick in enumerate((0, 2)):
                sprite = Image.open(ASSETS / "characters" / pet / f"expr_{pose}" / f"{tick:02d}.png")
                crop = sprite.convert("RGBA").crop((10, 6, 91, 66)).resize((108, 80), NEAREST)
                page.paste(crop, (x + 9 + t * 111, y + 41 + n * 92), crop)
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path, optimize=True)


if __name__ == "__main__":
    argument_parser = argparse.ArgumentParser(description=__doc__)
    argument_parser.add_argument("--preview", type=Path, help="Write a local expression QA preview")
    build(argument_parser.parse_args().preview)
