"""Render the paired starter outfits to the checked-in wardrobe catalog."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont

from build_sprites import BUNNY, DEER, NEAREST, SIZE, crouch, lean, move, stride
from costumes_casual import THEMES as CASUAL
from costumes_classic_photos import ACADEMY_MITTENS, SHIRT_CUFFS, THEMES as CLASSIC_PHOTOS
from costumes_festival import PHOTO_OUTFIT, THEMES as FESTIVAL
from costumes_school import THEMES as SCHOOL
from costumes_stage import THEMES as STAGE

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DEST = ASSETS / "starter_wardrobe"
CLASSIC_THEMES = [*SCHOOL, *CASUAL, *STAGE]
PAIRED_THEMES = [*CLASSIC_THEMES, *FESTIVAL]
THEMES = [*PAIRED_THEMES, *CLASSIC_PHOTOS]
PETS = BUNNY, DEER
STRIDES = {
    "walk": [((-2, 1), -1), ((0, 0), 0), ((1, -2), -1), ((0, 0), 0)],
    "run": [((-5, 2), -3), ((-1, -1), -5), ((2, -5), -3), ((1, 1), -1)],
    "drag": [((-4, 3), 0), ((1, -2), -2), ((3, -4), 0), ((-1, 2), -1)],
}
WAG = (0, -2, -3, 0, 2, 3)
WAVES = (2, 5, 7, 5)
FOREGROUND = frozenset({
    "cheer", "flower", "guitar", "milk_tea", "photo", "phone", "snack", "study",
})
SHORT_HEMS = frozenset({"strawberry_picnic", "retro_varsity", "chestnut_knit"})
LONG_GOWNS = frozenset({"ice_palace", "rose_ball", "lily_bridal"})
PHOTO_LOOK = "合照同款 · 蓝巡逻员 × 绿领带"


def fit_height(overlay, base_top, new_top):
    """Use the sprite's floor and height, not the bounds of the overlay itself."""
    over = overlay.crop((0, base_top, 96, 91))
    fitted = over.resize((96, 91 - new_top), NEAREST)
    result = Image.new("RGBA", SIZE)
    result.alpha_composite(fitted, (0, new_top))
    if base_top > 0:
        result.alpha_composite(overlay.crop((0, 0, 96, base_top)), (0, new_top - base_top))
    result.alpha_composite(overlay.crop((0, 91, 96, 96)), (0, 91))
    return result


def foreground_mask(sprite, plain):
    """Locate real prop pixels without masking fur or fabric around the prop."""
    difference = ImageChops.difference(sprite, plain)
    red, green, blue, alpha = difference.split()
    any_channel = ImageChops.lighter(ImageChops.lighter(red, green), ImageChops.lighter(blue, alpha))
    return any_channel.point([0] + [255] * 255)


def mask_image(alpha):
    out = Image.new("RGBA", SIZE, "white")
    out.putalpha(alpha)
    return out


def clip_alpha(image, block):
    out = image.copy()
    out.putalpha(ImageChops.subtract(image.getchannel("A"), block))
    return out


def anatomy(base, pet, short_hem):
    body, duck = (Image.new("L", SIZE) for _ in range(2))
    src, body_px, duck_px = base.load(), body.load(), duck.load()
    for y in range(62, 91):
        duck_edge = 96
        if pet == BUNNY and y <= 80:
            duck_edge = next((x for x in range(58, 76)
                              if src[x, y][3] and src[x, y][0] > src[x, y][2] + 20
                              and src[x, y][1] > src[x, y][2] + 10), 61)
        for x in range(20, 80):
            if x >= duck_edge:
                duck_px[x, y] = src[x, y][3]
            elif not (short_hem and y >= 86):
                body_px[x, y] = src[x, y][3]
    return body, duck


def swatch(image, bbox, fallback):
    crop = image.crop(bbox)
    rgba = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    pixels = Counter(pixel[:3] for pixel in rgba if pixel[3])
    if not pixels:
        return fallback
    most_common = pixels.most_common(5)
    return max(most_common, key=lambda pair: pair[1] * (120 + sum(pair[0])))[0]


def shade(rgb, ratio):
    return tuple(round(channel * ratio) for channel in rgb)


def paint_sections(mask, section):
    """Color cloth from the exact sprite silhouette, with one tailored edge pixel."""
    result = Image.new("RGBA", SIZE)
    alpha, inner = mask.load(), mask.filter(ImageFilter.MinFilter(3)).load()
    pixels = result.load()
    bbox = mask.getbbox()
    if bbox is None:
        return result
    for y in range(bbox[1], bbox[3]):
        for x in range(bbox[0], bbox[2]):
            if alpha[x, y]:
                fabric, rim = section(x, y)
                pixels[x, y] = (*(fabric if inner[x, y] else rim), alpha[x, y])
    return result


def tailored_idle(overlay, base, pet, slug):
    """Treat the borrowed sprite pixels as fit guides, not as an extra garment layer."""
    body, duck = anatomy(base, pet, slug in SHORT_HEMS)
    center = 46 if pet == BUNNY else 48
    left_x, right_x = (35, 58) if pet == BUNNY else (31, 65)
    core = swatch(overlay, (center - 8, 65, center + 8, 84), (193, 161, 155))
    left = swatch(overlay, (left_x - 2, 65, left_x + 5, 73), core)
    right = swatch(overlay, (right_x - 5, 65, right_x + 3, 73), core)
    shoes = swatch(overlay, (center - 12, 85, center + 12, 89), core)
    lower = swatch(overlay, (center - 10, 79, center + 10, 86), core)
    if slug == "duck_kindergarten":
        left = right = ImageColor.getrgb("#fff0bd")
    elif slug == "gummy_sleep":
        left = right = core
    left_rim, right_rim = shade(left, .66), shade(right, .66)

    def fabric(x, y):
        if y >= 86:
            return shoes, shade(shoes, .66)
        if y >= 78:
            return lower, shade(lower, .74)
        if x < center - 9:
            return left, left_rim
        if x > center + 9:
            return right, right_rim
        return core, shade(core, .72)

    fitted = paint_sections(body, fabric)
    fitted.alpha_composite(clip_alpha(overlay, duck))
    return fitted, body, duck, (left, left_rim)


def wave_sleeve(frame, base, pet, height, palette, mitten=None):
    if pet == BUNNY:
        box = 30, 63, 43, 77
        limb = Image.new("L", (13, 14))
        ImageDraw.Draw(limb).polygon([(2, 0), (8, 0), (10, 1), (12, 4), (12, 8),
                                    (11, 11), (9, 13), (3, 13), (1, 10), (1, 2)], fill=255)
        at = (28 if height < 5 else 27), 63 - height
        left_edges = (34, 34, 34, 34, 33, 33, 33, 33, 33, 32, 32, 32, 32)
    else:
        box = 25, 62, 38, 76
        limb = Image.new("L", (13, 14), 255)
        at = 23, 62 - height
        left_edges = (35, 35, 35, 35, 35, 35, 35, 35, 35, 34, 34, 34, 34)

    # Remove the rest pose's sleeve, then place a new sleeve on the lifted paw.
    remove = Image.new("L", SIZE)
    pen = ImageDraw.Draw(remove)
    for y, edge in enumerate(left_edges, 64):
        pen.line((20, y, edge - 1, y), fill=255)
    sleeve = Image.new("L", SIZE)
    sleeve.paste(ImageChops.multiply(limb, base.getchannel("A").crop(box)), at)
    x, y = at
    lifted = paint_sections(sleeve, lambda _x, py: mitten if mitten and py <= y + 7 else palette)
    liner = ImageDraw.Draw(lifted)
    ribbon = tuple((color + 255) // 2 for color in (mitten or palette)[0])
    for cx in range(x + 3, x + 9):
        if sleeve.getpixel((cx, y + 3)) and sleeve.getpixel((cx, y + 4)):
            liner.point((cx, y + 4), fill=ribbon)
    out = clip_alpha(frame, remove)
    out.alpha_composite(lifted)
    return out


def swaying_gown(overlay, offsets, bounce):
    """Move one intact skirt rather than splitting it between the base paws."""
    dx = max(-3, min(3, round((offsets[0] - offsets[1]) / 2)))
    result = Image.new("RGBA", SIZE)
    result.alpha_composite(overlay.crop((0, 0, 96, 75)), (0, 0))
    for y in range(75, 96):
        sway = round(dx * (y - 74) / 20)
        result.alpha_composite(overlay.crop((0, y, 96, y + 1)), (sway, y))
    return move(result, y=bounce)


def seated_gown(overlay, pet, asleep=False):
    """Let the hem pool around the feet when the base character sits down."""
    cut = 61 if pet == BUNNY else 60
    result = Image.new("RGBA", SIZE)
    bodice = overlay.crop((0, cut, 96, 76)).resize((96, 8), NEAREST)
    hem = overlay.crop((0, 76, 96, 96)).resize((102, 13), NEAREST)
    result.alpha_composite(hem, (-3, 81))
    result.alpha_composite(bodice, (0, 74))
    head_x = -2 if asleep and pet == BUNNY else 0
    result.alpha_composite(overlay.crop((0, 0, 96, cut)), (head_x, 15))
    return result


def overlays_for(overlay, pet, slug, sprites, anchors):
    base = sprites["idle"][0]
    base_top = base.getbbox()[1]
    idle_anchors = anchors["idle"][0]
    overlay, cut, duck, palette = tailored_idle(overlay, base, pet, slug)
    if slug in SHIRT_CUFFS:
        palette = tuple(map(ImageColor.getrgb, SHIRT_CUFFS[slug][pet]))
    mitten = (tuple(map(ImageColor.getrgb, ACADEMY_MITTENS[pet]))
              if slug == "classic_photo_academy" else None)
    fit = overlay, mask_image(cut), mask_image(duck)
    seated = (seated_gown(overlay, pet) if slug in LONG_GOWNS else crouch(overlay, pet),
              crouch(fit[1], pet), crouch(fit[2], pet))
    seated_plain = crouch(base, pet)
    if slug in LONG_GOWNS:
        sleeping = (seated_gown(overlay, pet, asleep=True), *seated[1:])
    else:
        sleeping = (lean(seated[0], -2, cut=74), *seated[1:]) if pet == BUNNY else seated
    result = {}
    for pose, frames in sprites.items():
        result[pose] = []
        for index, sprite in enumerate(frames):
            frame, clip, duck = fit
            if pose in STRIDES:
                offsets, bounce = STRIDES[pose][index]
                frame, clip, duck = (stride(layer, pet, offsets, bounce) for layer in fit)
                if slug in LONG_GOWNS:
                    frame = swaying_gown(overlay, offsets, bounce)
            elif pose in {"idle", "breathe", "nod"}:
                frame, clip, duck = (fit_height(layer, base_top, sprite.getbbox()[1]) for layer in fit)
            elif pose == "jump":
                move_y = anchors[pose][index]["torso"][1] - idle_anchors["torso"][1]
                frame, clip, duck = (move(layer, y=move_y) for layer in fit)
            elif pose == "look":
                dx = anchors[pose][index]["head"][0] - idle_anchors["head"][0]
                frame = lean(overlay, dx)
            elif pose == "wag":
                frame = lean(overlay, round(WAG[index] / 2))
            elif pose in {"sit", "study"}:
                frame, clip, duck = seated
            elif pose == "sleep":
                frame, clip, duck = sleeping
            elif pose == "wave":
                frame = wave_sleeve(overlay, base, pet, WAVES[index], palette, mitten)
            protected = duck.getchannel("A")
            if pose in FOREGROUND:
                plain = seated_plain if pose == "study" else base
                protected = ImageChops.lighter(protected, foreground_mask(sprite, plain))
            frame = clip_alpha(frame, protected)
            # The static guide mask excludes the duck, ears and chin. Props stay
            # on the sprite even where they intersect a completely replaced torso.
            cutout = ImageChops.subtract(clip.getchannel("A"), protected)
            if frame.size != SIZE or frame.mode != "RGBA" or frame.getchannel("A").getextrema() != (0, 255):
                raise ValueError(f"invalid overlay for {pet} {pose}/{index:02d}")
            result[pose].append((frame, mask_image(cutout) if cutout.getbbox() else None))
    return result


def png_bytes(image):
    content = io.BytesIO()
    image.save(content, "PNG", optimize=True)
    return content.getvalue()


def load_sprites():
    all_sprites = {}
    for pet in PETS:
        character = ASSETS / "characters" / pet
        all_sprites[pet] = {}
        for folder in sorted(path for path in character.iterdir() if path.is_dir() and not path.name.startswith("expr_")):
            frames = []
            for path in sorted(folder.glob("*.png")):
                with Image.open(path) as sprite:
                    frames.append(sprite.convert("RGBA"))
            if frames:
                all_sprites[pet][folder.name] = frames
    return all_sprites


def write_item(item_id, theme, pet, poses):
    directory = DEST / item_id
    directory.mkdir(parents=True, exist_ok=True)
    files, cutouts = {}, {}
    encoded = {}
    digest = hashlib.sha256()

    def encode(layer, prefix):
        key = prefix, hashlib.sha256(layer.tobytes()).digest()
        if key not in encoded:
            data = png_bytes(layer)
            fingerprint = hashlib.sha256(data).digest()
            filename = f"{prefix}_{fingerprint.hex()[:20]}.png"
            encoded[key] = fingerprint, filename
            path = directory / filename
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
        return encoded[key]

    for pose, frames in sorted(poses.items()):
        digest.update(pose.encode() + b"\0")
        refs, masks = [], []
        for frame, mask in frames:
            fingerprint, filename = encode(frame, "frame")
            digest.update(fingerprint)
            refs.append(filename)
            masks.append(encode(mask, "cut")[1] if mask is not None else None)
        files[pose] = refs
        cutouts[pose] = masks
    keep = {filename for _, filename in encoded.values()}
    for path in directory.glob("*.png"):
        if re.fullmatch(r"(frame|cut)_[0-9a-f]{20}\.png", path.name) and path.name not in keep:
            path.unlink()
    return {
        "name": theme, "target": pet, "category": "outfit", "frames": files,
        "cutouts": cutouts, "fit": {}, "digest": digest.hexdigest(), "favorite": False,
    }


def font(pixels):
    windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
    try:
        return ImageFont.truetype(str(windows / "Fonts" / "msyh.ttc"), pixels)
    except OSError:
        return ImageFont.load_default()


def write_montage(directory, poses, all_sprites):
    directory.mkdir(parents=True, exist_ok=True)
    label_font, small_font = font(17), font(13)
    for page, start in enumerate(range(0, len(THEMES), 8), 1):
        entries = THEMES[start:start + 8]
        sheet = Image.new("RGB", (1256, 244 * ((len(entries) + 1) // 2) + 8), "#f4e8df")
        draw = ImageDraw.Draw(sheet)
        for n, (slug, title, _) in enumerate(entries):
            x, y = 8 + (n % 2) * 625, 8 + (n // 2) * 244
            draw.rounded_rectangle((x, y, x + 613, y + 231), 16, fill="#fffaf2",
                                   outline="#dfc9be", width=2)
            draw.text((x + 22, y + 14), title, fill="#623b49", font=label_font)
            for p, pet in enumerate(PETS):
                for f, pose in enumerate(("idle", "sit")):
                    composed = compose(all_sprites[pet][pose][0], poses[slug][pet][pose][0])
                    composed = composed.crop((13, 6, 83, 94)).resize((140, 176), NEAREST)
                    left = x + 13 + ((f * 2) + p) * 149
                    sheet.paste(composed, (left, y + 39), composed)
                    draw.text((left + 34, y + 208),
                              ("兔喵鸭" if pet == BUNNY else "乌拉鹿") + (" · 坐姿" if f else " · 站姿"),
                              fill="#8f6b74", font=small_font)
        sheet.save(directory / f"outfits-{page:02d}.png", optimize=True)


def compose(base, outfit):
    frame, mask = outfit
    rendered = clip_alpha(base, mask.getchannel("A")) if mask is not None else base.copy()
    rendered.alpha_composite(frame)
    return rendered


def write_motion_preview(directory, poses, all_sprites,
                         names=("ice_palace", "rose_ball", "lily_bridal", "safety_cap"),
                         filename="movement.png"):
    samples = (("idle", 0), ("walk", 0), ("run", 0), ("sit", 0), ("wave", 2), ("study", 0))
    canvas = Image.new("RGB", (1176, 240 * len(names) * len(PETS)), "#f4e8df")
    pen = ImageDraw.Draw(canvas)
    labels = {"idle": "站姿", "walk": "走路", "run": "跑步", "sit": "坐姿", "wave": "挥手", "study": "读书"}
    titles = {slug: label.split(" · ") for slug, label, _ in THEMES}
    for row, (slug, pet) in enumerate((slug, pet) for slug in names for pet in PETS):
        for col, (pose, frame) in enumerate(samples):
            x, y = col * 196 + 5, row * 240 + 5
            pen.rounded_rectangle((x, y, x + 184, y + 224), 12, fill="#fffaf2", outline="#dfc9be", width=2)
            parts = titles[slug]
            label = parts[-1] if parts[0] == "合照同款" else parts[0]
            pen.text((x + 9, y + 9), label, fill="#623b49", font=font(15))
            rendered = compose(all_sprites[pet][pose][frame], poses[slug][pet][pose][frame])
            rendered = rendered.crop((11, 5, 90, 94)).resize((158, 178), NEAREST)
            canvas.paste(rendered, (x + 14, y + 25), rendered)
            pen.text((x + 12, y + 202), ("兔喵鸭" if pet == BUNNY else "乌拉鹿") + " · " + labels[pose],
                     fill="#8f6b74", font=font(14))
    canvas.save(directory / filename, optimize=True)


def write_photo_look_preview(directory, poses, all_sprites):
    canvas = Image.new("RGB", (760, 522), "#f4e8df")
    pen = ImageDraw.Draw(canvas)
    title_font, label_font = font(23), font(16)
    pen.text((20, 14), PHOTO_LOOK, fill="#623b49", font=title_font)
    for col, (pose, index, label) in enumerate((("idle", 0, "站姿"), ("walk", 0, "走路"), ("sit", 0, "坐姿"))):
        for row, (slug, pet) in enumerate(((PHOTO_OUTFIT[0], BUNNY), ("forest_tie", DEER))):
            x, y = 10 + col * 250, 54 + row * 230
            pen.rounded_rectangle((x, y, x + 240, y + 216), 12,
                                  fill="#fffaf2", outline="#dfc9be", width=2)
            rendered = compose(all_sprites[pet][pose][index], poses[slug][pet][pose][index])
            rendered = rendered.crop((10, 6, 86, 94)).resize((152, 176), NEAREST)
            canvas.paste(rendered, (x + 43, y + 7), rendered)
            caption = ("兔喵鸭" if pet == BUNNY else "乌拉鹿") + " · " + label
            pen.text((x + 67, y + 188), caption, fill="#8f6b74", font=label_font)
    canvas.save(directory / "photo-look.png", optimize=True)


def build(preview=None):
    all_sprites = load_sprites()
    anchors = json.loads((ASSETS / "anchors.json").read_text(encoding="utf-8"))
    legacy_items = [f"starter_{slug}_{pet}" for slug, _, _ in CLASSIC_THEMES for pet in PETS]
    catalog = {"version": 5, "legacy_items": legacy_items, "requested_look": PHOTO_LOOK, "items": {}, "looks": {}}
    all_poses = {}
    slugs = set()

    def add_item(slug, title, render, pet):
        item_id = f"starter_{slug}_{pet}"
        if item_id in catalog["items"]:
            raise ValueError(f"duplicate outfit key {item_id}")
        mapped = overlays_for(render(pet), pet, slug, all_sprites[pet], anchors[pet])
        if sum(map(len, mapped.values())) > 120:
            raise ValueError(f"{item_id} exceeds the wardrobe ZIP's 120 frame limit")
        catalog["items"][item_id] = write_item(item_id, title, pet, mapped)
        if preview is not None:
            all_poses.setdefault(slug, {})[pet] = mapped
        return item_id

    def add_pair(slug, title, render):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,38}", slug) or slug in slugs or title in catalog["looks"]:
            raise ValueError(f"duplicate or invalid outfit key {slug}")
        slugs.add(slug)
        catalog["looks"][title] = {pet: {"outfit": add_item(slug, title, render, pet)} for pet in PETS}

    for theme in PAIRED_THEMES:
        add_pair(*theme)
    couples = {
        "礼堂搭档 · 兔喵鸭婚纱／乌拉鹿礼服": ("lily_bridal", "vow_tux"),
        "礼堂搭档 · 兔喵鸭礼服／乌拉鹿婚纱": ("vow_tux", "lily_bridal"),
    }
    for title, looks in couples.items():
        catalog["looks"][title] = {pet: {"outfit": f"starter_{slug}_{pet}"} for pet, slug in zip(PETS, looks)}
    catalog["looks"][PHOTO_LOOK] = {
        BUNNY: {"outfit": add_item(*PHOTO_OUTFIT, BUNNY)},
        DEER: {"outfit": f"starter_forest_tie_{DEER}"},
    }
    for theme in CLASSIC_PHOTOS:
        add_pair(*theme)
    catalog_data = (json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    catalog_path = DEST / "catalog.json"
    if not catalog_path.exists() or catalog_path.read_bytes() != catalog_data:
        pending = catalog_path.with_suffix(".tmp")
        pending.write_bytes(catalog_data)
        pending.replace(catalog_path)
    if preview is not None:
        write_montage(preview, all_poses, all_sprites)
        write_motion_preview(preview, all_poses, all_sprites)
        write_photo_look_preview(preview, all_poses, all_sprites)
        write_motion_preview(preview, all_poses, all_sprites, tuple(slug for slug, _, _ in CLASSIC_PHOTOS),
                             "classic-photo-poses.png")
    print(f"{len(catalog['looks'])} paired outfits / {len(catalog['items'])} wardrobe entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, help="Write visual QA sheets to a separate directory.")
    build(parser.parse_args().preview)
