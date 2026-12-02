"""Compile the approved presentation sheet into transparent runtime sprites.

Run with Pillow installed: python tools/build_sprites.py path/to/approved-sheet.png
The approved sheet is an input, not part of the runtime assets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


SIZE = (96, 96)
ROOT = Path(__file__).resolve().parents[1] / "assets"
NEAREST = Image.Resampling.NEAREST
BUNNY = "tonyangduck"
DEER = "urakbam"
BASE_CROPS = {BUNNY: (133, 7, 247, 178), DEER: (294, 8, 418, 178)}
DUAL_CROPS = {
    "cuddle": (102, 352, 216, 423),
    "hug": (238, 343, 339, 423),
    "kiss": (361, 349, 480, 423),
    "sleep": (497, 350, 621, 432),
    "duck": (652, 352, 782, 423),
}
RINGS = {
    "cuddle": ((132, 136, 374, 379), (138, 140, 373, 380), (182, 187, 368, 375)),
    "hug": ((261, 265, 363, 368), (266, 267, 362, 369), (302, 307, 353, 361)),
    "kiss": ((385, 389, 368, 373), (390, 392, 366, 374), (443, 449, 359, 366)),
    "sleep": ((526, 530, 363, 369), (531, 534, 364, 370), (584, 589, 363, 372)),
    "duck": ((671, 675, 366, 370), (676, 677, 364, 371), (742, 747, 362, 369)),
}
# Each marker is measured in the compiled 96px front-facing idle sprites.
IDLE_ANCHORS = {
    BUNNY: {"head": [46, 34], "face": [46, 44], "torso": [46, 74], "hips": [46, 82],
            "feet": [46, 89], "hand": [36, 71], "back": [63, 70]},
    DEER: {"head": [48, 32], "face": [48, 45], "torso": [48, 73], "hips": [48, 82],
           "feet": [48, 89], "hand": [31, 71], "back": [65, 72]},
}
HEART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
STAR = ["0001000", "0001000", "0011100", "1111111", "0011100", "0001000", "0001000"]
LETTER_Z = ["11111", "00010", "00100", "01000", "11111"]
INK = "#412b3c"
PINK = "#ff829b"
GOLD = "#ffce66"


def foreground(sheet: Image.Image, box: tuple[int, int, int, int], *, scene=False, clear=()):
    """Find dark contours, fill their interiors, and drop disconnected layout marks."""
    image = sheet.crop(box).convert("RGBA")
    width, height = image.size
    mask = Image.new("L", image.size)
    mask.putdata([
        255 if a and r * .28 + g * .57 + b * .15 < 151 else 0
        for r, g, b, a in (image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata())
    ])
    mask = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    candidates = set()
    pixels = mask.load()
    for y in range(height):
        for x in range(width):
            if pixels[x, y]:
                candidates.add((x, y))

    components = []
    while candidates:
        start = candidates.pop()
        seen = [start]
        for x, y in seen:
            for offset_x in (-1, 0, 1):
                for offset_y in (-1, 0, 1):
                    point = (x + offset_x, y + offset_y)
                    if point in candidates:
                        candidates.remove(point)
                        seen.append(point)
        components.append(seen)
    components.sort(key=len, reverse=True)

    mask = Image.new("L", image.size)
    pixels = mask.load()
    for component in components[:1]:
        if len(component) >= (28 if scene else 1):
            for x, y in component:
                pixels[x, y] = 255
    # Run flood fill with a one-pixel margin so cropped-at-edge shapes still work.
    padded = Image.new("L", (width + 2, height + 2))
    padded.paste(mask, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), 128)
    mask = padded.crop((1, 1, width + 1, height + 1)).point(lambda value: 0 if value == 128 else 255)
    image.putalpha(mask)
    for x0, x1, y0, y1 in clear:
        left, top, right, bottom = x0-box[0], y0-box[1], x1-box[0], y1-box[1]
        ImageDraw.Draw(image).rectangle((left, top, right, bottom), fill=(0, 0, 0, 0))
        for x in range(left, right+1):
            if mask.getpixel((x, bottom+1)) and min(image.getpixel((x, bottom+1))[:3]) > 110:
                image.putpixel((x, bottom+1), (91, 53, 43, 255))
    return image.crop(image.getbbox())


def place(image, size, center, floor):
    result = Image.new("RGBA", size)
    result.alpha_composite(image, (center - image.width // 2, floor - image.height))
    return result


def base_frame(source, pet):
    drawing = foreground(source, BASE_CROPS[pet])
    resized = drawing.resize((round(drawing.width * .5), round(drawing.height * .5)), NEAREST)
    return place(resized, SIZE, 48, 91)


def region(image, top, bottom):
    return image.crop((0, top, image.width, bottom))


def move(image, x=0, y=0):
    result = Image.new("RGBA", image.size)
    result.alpha_composite(image, (x, y))
    return result


def move_anchors(anchors, x=0, y=0):
    return {key: [anchor[0] + x, anchor[1] + y] for key, anchor in anchors.items()}


def fit_height(image, delta, floor=91):
    box = image.getbbox()
    sprite = image.crop(box)
    sprite = sprite.resize((sprite.width, sprite.height + delta), NEAREST)
    return place(sprite, image.size, (box[0] + box[2]) // 2, floor)


def reshape_anchors(anchors, delta, top, bottom=91):
    return {
        key: [x, round(bottom - (bottom - y) * (bottom - top + delta) / (bottom - top))]
        for key, (x, y) in anchors.items()
    }


def eyes(image, pet, expression):
    out = image.copy()
    draw = ImageDraw.Draw(out)
    rectangles = [(33, 39, 44, 50), (50, 39, 61, 50)] if pet == BUNNY else [(38, 43, 44, 49), (54, 43, 60, 49)]
    for x, y, right, bottom in rectangles:
        if expression == "up":
            for py in range(y, bottom):
                for px in range(x, right):
                    r, g, b, a = image.getpixel((px, py))
                    if a and r < 45 and g < 32 and b < 50:
                        above = image.getpixel((px, py - 2))
                        if above[0] > 50 or above[1] > 42:
                            out.putpixel((px, py - 2), (r, g, b, a))
                        below = image.getpixel((px, py + 2))
                        if min(below[:3]) > 120:
                            out.putpixel((px, py), (238, 227, 224, a))
            continue
        texture = image.crop((x, y - (bottom - y), right, y))
        out.paste(texture, (x, y))
        mid = (x + right - 1) // 2
        line_y = (y + bottom) // 2
        turn = -1 if expression == "happy" else 1
        draw.line([(x+1, line_y), (mid-1, line_y + turn), (mid+1, line_y + turn),
                   (right-2, line_y)], fill="#302438" if pet == BUNNY else "#4b2a23", width=2)
        if expression == "shy":
            draw.line((x-2, line_y+4, x+2, line_y+4), fill="#f3a3a8", width=2)
            draw.line((right-2, line_y+4, right+2, line_y+4), fill="#f3a3a8", width=2)
    return out


def stride(image, pet, offsets, bounce):
    split_y = 81
    split_x = 46 if pet == BUNNY else 48
    body = Image.new("RGBA", SIZE)
    body.alpha_composite(region(image, 0, split_y + 2))
    for dx, dy, left, right in (
        (offsets[0], max(0, offsets[0] // 2), 0, split_x),
        (offsets[1], max(0, offsets[1] // 2), split_x, 96),
    ):
        leg = image.crop((left, split_y, right, 94))
        body.alpha_composite(leg, (left + dx, split_y - dy))
    return move(body, 0, bounce)


def lean(image, dx, cut=61):
    # Shift the head to the side while the first body rows still bridge the seam.
    out = Image.new("RGBA", SIZE)
    out.alpha_composite(region(image, cut - 2, 96), (0, cut - 2))
    out.alpha_composite(region(image, 0, cut), (dx, 0))
    return out


def crouch(image, pet, sleeping=False):
    cut = 61 if pet == BUNNY else 60
    out = Image.new("RGBA", SIZE)
    torso = region(image, cut - 2, 91).resize((96, 17), NEAREST)
    out.alpha_composite(torso, (0, 74))
    head = region(eyes(image, pet, "shut") if sleeping else image, 0, cut)
    out.alpha_composite(head, (-2 if sleeping and pet == BUNNY else 0, 15))
    return out


def stamp(image, xy, pattern, color, scale=1):
    draw = ImageDraw.Draw(image)
    for y, row in enumerate(pattern):
        for x, on in enumerate(row):
            if on == "1":
                left, top = xy[0] + x * scale, xy[1] + y * scale
                draw.rectangle((left, top, left + scale - 1, top + scale - 1), fill=color)


def prop(kind):
    out = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(out)
    if kind == "book":
        draw.polygon([(3, 8), (9, 6), (15, 8), (22, 6), (29, 9), (27, 25), (16, 28), (4, 25)],
                     fill="#b485be", outline=INK)
        draw.polygon([(4, 8), (9, 7), (16, 10), (23, 7), (28, 9), (26, 22), (16, 25), (5, 22)],
                     fill="#fff1ce", outline=INK)
        draw.line((16, 10, 16, 24), fill="#c79687")
        for y in (13, 17, 20):
            draw.line((7, y-1, 13, y+1), fill="#d7aa9d")
            draw.line((19, y+1, 25, y-1), fill="#d7aa9d")
    elif kind == "guitar":
        draw.polygon([(5, 18), (10, 16), (15, 18), (24, 7), (24, 4), (29, 2), (31, 5),
                      (28, 10), (18, 21), (17, 26), (12, 30), (6, 29), (3, 25), (3, 21)],
                     fill="#bf5868", outline=INK)
        draw.line((9, 24, 28, 5), fill="#f6cf8c", width=2)
        draw.line((9, 20, 13, 24), fill="#fff0b8", width=2)
    elif kind == "milk_tea":
        draw.line((19, 13, 23, 2, 26, 2), fill="#a55a83", width=3)
        draw.polygon([(6, 9), (25, 9), (23, 28), (8, 28)], fill="#eab683", outline=INK)
        draw.rectangle((7, 10, 24, 12), fill="#fff0cb", outline=INK)
        for x, y in ((10, 23), (15, 25), (18, 22), (21, 25), (13, 20)):
            draw.rectangle((x, y, x+1, y+1), fill="#704952")
    elif kind == "phone":
        draw.rounded_rectangle((8, 3, 24, 29), radius=3, fill="#a77cc2", outline=INK, width=2)
        draw.rectangle((11, 7, 21, 23), fill="#fff3ce")
        stamp(out, (13, 12), HEART, "#df7e99")
        draw.line((15, 26, 17, 26), fill="#fff3ce")
    elif kind == "cheer":
        draw.rectangle((14, 15, 17, 30), fill="#ae7464", outline=INK)
        draw.rectangle((1, 3, 30, 19), fill="#ffdf8f", outline=INK)
        draw.rectangle((3, 5, 28, 17), fill="#fff2c7", outline="#e8a07a")
        stamp(out, (13, 7), HEART, "#db758a")
        stamp(out, (6, 9), STAR, "#ffc465")
        stamp(out, (20, 9), STAR, "#ffc465")
    elif kind == "flower":
        draw.line((16, 15, 13, 28), fill="#4b7657", width=2)
        draw.polygon([(14, 24), (19, 19), (20, 24)], fill="#82a86f", outline="#4b7657")
        draw.polygon([(15, 5), (20, 6), (21, 9), (25, 11), (24, 16), (20, 17), (18, 20),
                      (13, 19), (11, 17), (7, 17), (6, 12), (9, 9), (11, 9), (12, 6)],
                     fill="#e88eaa", outline="#8b4d74")
        draw.rectangle((13, 11, 18, 15), fill="#ffe299", outline="#c78766")
    elif kind == "snack":
        draw.ellipse((5, 5, 26, 26), fill="#dca667", outline="#86594d", width=2)
        for x, y in ((10, 10), (19, 10), (20, 18), (12, 17), (15, 23)):
            draw.rectangle((x, y, x+2, y+1), fill="#815451")
    elif kind == "photo":
        draw.rectangle((4, 3, 27, 28), fill="#fff4db", outline="#a77375")
        draw.rectangle((7, 6, 24, 22), fill="#ab95bf")
        stamp(out, (12, 11), HEART, "#ffd2cc")
    return out


def held(image, kind, x, y, dimension=25):
    result = image.copy()
    result.alpha_composite(prop(kind).resize((dimension, dimension), NEAREST), (x, y))
    return result


def trim_bunny_paw(image):
    """Keep one continuous outline around the viewer-left paw."""
    out = image.copy()
    for y, edge in enumerate((32, 32, 31, 31, 31, 31, 31, 31, 31, 31, 32, 33, 33), start=64):
        for x in range(26, edge):
            out.putpixel((x, y), (0, 0, 0, 0))
        if out.getpixel((edge, y))[3]:
            out.putpixel((edge, y), (48, 35, 59, 255))
    return out


def wave_bunny(image, height):
    # The paw is extracted once. Rebuild the fur it usually covers before lifting it.
    arm = Image.new("RGBA", (13, 14))
    original = image.crop((30, 63, 43, 77))
    silhouette = Image.new("L", arm.size)
    ImageDraw.Draw(silhouette).polygon(
        [(2, 0), (8, 0), (10, 1), (12, 4), (12, 8),
         (11, 11), (9, 13), (3, 13), (1, 10), (1, 2)], fill=255)
    arm.paste(original, (0, 0), silhouette)
    out = image.copy()
    for y, edge in enumerate((34, 34, 34, 34, 33, 33, 33, 33, 33, 32, 32, 32, 32), start=64):
        for x in range(30, 43):
            if x < edge:
                pixel = (0, 0, 0, 0)
            elif x == edge:
                pixel = (46, 34, 56, 255)
            else:
                pixel = image.getpixel((43 + (x - edge) % 5, y))
            out.putpixel((x, y), pixel)
    out.alpha_composite(arm, (28 if height < 5 else 27, 63 - height))
    return out


def hand_lift(image, pet, height):
    if pet == BUNNY:
        return wave_bunny(image, height)
    box = (25, 62, 38, 76)
    limb = image.crop(box)
    out = image.copy()
    out.alpha_composite(limb, (box[0] - 2, box[1] - height))
    return out


def asleep(image, pet, index):
    out = crouch(image, pet, sleeping=True)
    stamp(out, (69 + index, 33 - index*3), LETTER_Z, "#8d6991", 1)
    if index > 0:
        stamp(out, (76 + index, 24 - index*3), LETTER_Z, "#b189b2", 1)
    return out


def blinking_duck(base):
    out = base.copy()
    draw = ImageDraw.Draw(out)
    for x in (64, 70):
        draw.rectangle((x, 65, x+1, 67), fill="#f8d476")
        draw.line((x, 66, x+2, 66), fill="#634429")
    return out


def duck_from_sheet(source):
    image = source.crop((696, 392, 727, 417))
    outline = [(12, 0), (19, 0), (23, 2), (25, 5), (30, 10), (30, 15),
               (28, 19), (24, 22), (20, 24), (11, 24), (6, 22),
               (3, 19), (1, 15), (1, 9), (5, 6), (9, 3)]
    alpha = Image.new("L", image.size, 0)
    ImageDraw.Draw(alpha).polygon(outline, fill=255)
    image.putalpha(alpha)
    return place(image, (32, 32), 16, 29)


def small_duck_clips(source):
    normal = duck_from_sheet(source)
    closed = normal.copy()
    draw = ImageDraw.Draw(closed)
    for px in (10, 19):
        draw.rectangle((px, 13, px+2, 17), fill="#f9dc86")
        draw.line((px-1, 16, px+2, 16), fill="#664629")
    return [normal, move(normal, y=-1), closed, move(normal, y=-3), move(normal, y=-2), normal]


def character_clips(base, pet):
    if pet == BUNNY:
        base = trim_bunny_paw(base)
    anchors = IDLE_ANCHORS[pet]
    top = base.getbbox()[1]
    sit_anchors = {
        key: [x, y + 15 if key in {"head", "face"} else round(91 - (91 - y)*.52)]
        for key, (x, y) in anchors.items()
    }

    def consistent(frames):
        return frames, [anchors] * len(frames)

    body_poses = {
        "idle": (-1, 0, 1, 0),
        "breathe": (0, 1, 2, 1),
        "nod": (0, -4, -5, -2),
    }
    clips = {
        pose: (
            [fit_height(base, amount) for amount in amounts],
            [reshape_anchors(anchors, amount, top) for amount in amounts],
        )
        for pose, amounts in body_poses.items()
    }
    # The default PNG is the unchanged source silhouette at the runtime scale.
    clips["idle"] = ([base, *clips["idle"][0][1:]], [anchors, *clips["idle"][1][1:]])
    clips["blink"] = consistent([base, eyes(base, pet, "shut"), base])
    clips["look"] = (
        [lean(base, dx) for dx in (0, -2, -3, 0, 2, 3, 0)],
        [{key: [x + dx if key in {"head", "face"} else x, y] for key, (x, y) in anchors.items()}
         for dx in (0, -2, -3, 0, 2, 3, 0)],
    )
    for name, poses in {
        "walk": [((-2, 1), -1), ((0, 0), 0), ((1, -2), -1), ((0, 0), 0)],
        "run": [((-5, 2), -3), ((-1, -1), -5), ((2, -5), -3), ((1, 1), -1)],
        "drag": [((-4, 3), 0), ((1, -2), -2), ((3, -4), 0), ((-1, 2), -1)],
    }.items():
        clips[name] = ([stride(base, pet, offsets, bounce) for offsets, bounce in poses],
                       [move_anchors(anchors, 0, bounce) for _, bounce in poses])
    clip = (0, -3, -7, -8, -6, -2, 0)
    clips["jump"] = ([move(base, y=y) for y in clip], [move_anchors(anchors, y=y) for y in clip])
    clips["sit"] = ([crouch(base, pet), crouch(eyes(base, pet, "shut"), pet)], [sit_anchors] * 2)
    clips["sleep"] = ([asleep(base, pet, index) for index in range(4)], [sit_anchors] * 4)
    clips["wave"] = consistent([hand_lift(base, pet, height) for height in (2, 5, 7, 5)])
    clips["happy"] = consistent([base, eyes(base, pet, "happy"), eyes(base, pet, "happy"), base])
    clips["shy"] = consistent([base, eyes(base, pet, "shy"), eyes(base, pet, "shy"), base])
    if pet == BUNNY:
        clips["roll_eyes"] = consistent([base, eyes(base, pet, "up"), eyes(base, pet, "up"), base])
        clips["duck_blink"] = consistent([base, blinking_duck(base), blinking_duck(base), base])
    else:
        pts = (0, -2, -3, 0, 2, 3)
        clips["wag"] = ([lean(base, x, 27) for x in pts], [anchors] * len(pts))

    study = crouch(base, pet)
    clips["study"] = ([held(study, "book", 35, y, 29) for y in (69, 69, 68, 69)], [sit_anchors] * 4)
    props = {
        "cheer": ((30, 62), (31, 57), (31, 55), (30, 60)),
        "phone": ((56, 56), (55, 58), (56, 56), (55, 58)),
        "photo": ((36, 63), (36, 58), (36, 58), (36, 60)),
        "flower": ((50, 61), (48, 58), (50, 59), (48, 61)),
        "snack": ((45, 63), (43, 58), (43, 58), (46, 61)),
    }
    if pet == BUNNY:
        props["guitar"] = ((34, 63), (33, 61), (35, 62), (34, 61))
    else:
        props["milk_tea"] = ((44, 65), (43, 53), (43, 53), (44, 63))
    for kind, points in props.items():
        clips[kind] = consistent([held(base, kind, x, y, 26) for x, y in points])
    return clips


def restore_blanket(sheet):
    """Complete the few fabric rows interrupted by the caption in the concept layout."""
    scene = sheet.copy()
    draw = ImageDraw.Draw(scene)
    draw.rectangle((497, 418, 620, 431), fill=(255, 240, 229))
    draw.polygon([(503, 418), (612, 418), (615, 426), (609, 431), (506, 431), (500, 426)],
                 fill="#5e3537")
    for y in range(418, 430):
        left, right = (504, 611) if y < 426 else (506, 609)
        for x in range(left, right):
            rose = (x // 7 + y // 6) % 2 == 0
            scene.putpixel((x, y), (244, 158 if rose else 179, 179 if rose else 194, 255))
    return scene


def pair_clips(source, scene, box):
    if scene == "sleep":
        source = restore_blanket(source)
    else:
        source = source.copy()
    if scene == "hug":
        for y in range(343, 358):
            for x in range(256, 276):
                r, g, b, a = source.getpixel((x, y))
                if r > 150 and r > g + 24:
                    source.putpixel((x, y), (255, 239, 228, a))
    drawing = foreground(source, box, scene=True, clear=RINGS[scene])
    size = (160, 96)
    fit = min(1.22, (size[0] - 6) / drawing.width, (size[1] - 8) / drawing.height)
    drawing = drawing.resize((round(drawing.width * fit), round(drawing.height * fit)), NEAREST)
    standing = place(drawing, size, 80, 91)
    frames = []
    for step in range(6):
        if scene == "sleep":
            frame = fit_height(standing, (0, 1, 1, 0, -1, -1)[step])
            stamp(frame, (126 + step, 12 + (5 - step)*2), LETTER_Z, "#966d97", 1)
            if step >= 2:
                stamp(frame, (136 + step, 6 + (5 - step)*2), LETTER_Z, "#c283a9", 1)
        elif scene == "duck":
            frame = move(standing, (-1, 0, 1, 0, -1, 0)[step], -(step % 2))
            if 0 < step < 5:
                stamp(frame, (76 + step, 38 - step*3), STAR, GOLD)
        else:
            frame = fit_height(standing, (0, 1, 2, 1, 0, -1)[step])
            if 0 < step < 5:
                stamp(frame, (62 - step*2, 14 - step*2), HEART, PINK, 1 if scene == "cuddle" else 2)
            if scene in {"hug", "kiss"} and 2 < step < 6:
                stamp(frame, (121 + step, 39 - step*4), HEART, PINK)
        frames.append(frame)
    return frames


def write_clip(folder, frames):
    folder.mkdir(parents=True, exist_ok=True)
    for index, frame in enumerate(frames):
        frame.save(folder / f"{index:02d}.png", optimize=True)


def write_icon(bases):
    icon = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((5, 7, 90, 90), radius=19, fill="#a67278")
    draw.rounded_rectangle((5, 4, 90, 86), radius=19, fill="#fff0db", outline="#a67278", width=3)
    for pet, x in ((BUNNY, 7), (DEER, 47)):
        head = bases[pet].crop((20 if pet == BUNNY else 18, 8, 70 if pet == BUNNY else 78, 61))
        head.thumbnail((46, 55), NEAREST)
        icon.alpha_composite(head, (x, 68-head.height))
    stamp(icon, (44, 14), HEART, PINK)
    stamp(icon, (44, 70), STAR, "#e7aa66")
    folder = ROOT / "ui"
    folder.mkdir(exist_ok=True)
    icon.save(folder / "icon.png", optimize=True)
    icon.resize((256, 256), NEAREST).save(folder / "icon.ico", sizes=[
        (16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (96, 96), (256, 256)
    ])


def build(source):
    metadata = {}
    bases = {}
    for pet in (BUNNY, DEER):
        idle = base_frame(source, pet)
        bases[pet] = idle
        path = ROOT / "characters" / pet
        metadata[pet] = {}
        for pose, (frames, anchors) in character_clips(idle, pet).items():
            write_clip(path / pose, frames)
            metadata[pet][pose] = anchors
    for scene, box in DUAL_CROPS.items():
        write_clip(ROOT / "interactions" / scene, pair_clips(source, scene, box))
    for kind in ("book", "guitar", "milk_tea", "phone", "cheer", "flower", "snack", "photo"):
        write_clip(ROOT / "props" / kind, [prop(kind)])
    write_clip(ROOT / "props" / "duck", small_duck_clips(source))
    write_icon(bases)
    (ROOT / "anchors.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    with Image.open(args.source) as source:
        if source.size != (804, 444):
            parser.error("the approved sheet must measure 804 × 444 pixels")
        build(source)


if __name__ == "__main__":
    main()
