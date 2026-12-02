from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import stat
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QImageReader, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
    QFormLayout, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from pet_assets import EXPRESSIONS

TITLE = "兔喵鸭和乌拉鹿的衣橱"
PETS = {"tonyangduck": "兔喵鸭", "urakbam": "乌拉鹿", "both": "两只通用"}
CATEGORIES = {
    "headwear": ("头饰", "head", 70),
    "hat": ("帽子", "head", 70),
    "glasses": ("眼镜", "face", 60),
    "shirt": ("上衣", "torso", 30),
    "pants": ("裤子", "hips", 35),
    "skirt": ("裙子", "hips", 35),
    "shoes": ("鞋子", "feet", 40),
    "outfit": ("完整套装", "torso", 29),
    "scarf": ("围巾", "torso", 55),
    "backpack": ("背包", "back", -10),
    "held": ("手持物", "hand", 80),
    "accessory": ("其他饰品", "torso", 65),
}
POSE_EXPRESSION = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
STATIC_FIT_POSES = {"idle", "blink", "breathe", "look", "roll_eyes", "ear_twitch", *EXPRESSIONS}
BODY_CATEGORIES = {"shirt", "pants", "skirt", "shoes", "outfit"}
MAX_PNG = 4 * 1024 * 1024
MAX_BUNDLE = 48 * 1024 * 1024
MAX_FRAMES = 120


@dataclass
class CostumeSource:
    frames: dict[str, list[bytes]]
    manifest: dict
    cutouts: dict[str, list[bytes | None]] = field(default_factory=dict)


def _png(data: bytes) -> QImage:
    if len(data) > MAX_PNG or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("请选择不超过 4 MB 的 PNG 文件。")
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, QByteArray(b"png"))
    size = reader.size()
    if not 1 <= size.width() <= 512 or not 1 <= size.height() <= 512:
        raise ValueError("服装 PNG 的宽和高必须在 1～512 像素之间。")
    image = reader.read()
    if image.isNull() or not image.hasAlphaChannel():
        raise ValueError("服装 PNG 必须带有透明通道。")
    rgba = image.convertToFormat(QImage.Format.Format_RGBA8888)
    alpha = bytes(rgba.constBits())[3::4]
    if all(value == 255 for value in alpha) or not any(alpha):
        raise ValueError("服装必须同时包含透明区域和可见像素。")
    return image


def _zip_path(name: str) -> str:
    raw_parts = name.rstrip("/").split("/")
    windows_reserved = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)),
                        *(f"lpt{i}" for i in range(10))}
    if (not name or len(name) > 240 or "\\" in name or
            any(not part or part in {".", ".."} or part.endswith((" ", "."))
                or part.split(".")[0].casefold() in windows_reserved
                or any(char in '<>:"|?*' or ord(char) < 32 for char in part)
                for part in raw_parts)):
        raise ValueError("ZIP 含有无效或不安全的路径。")
    return "/".join(raw_parts)


def _normalized_fit(values: dict, default_layer: int) -> dict:
    if not isinstance(values, dict):
        raise ValueError("每只角色的 fit 必须是一个对象。")
    result = {}
    for key, low, high, default in (
        ("x", -96, 96, 0), ("y", -96, 96, 0), ("scale", .1, 5, 1),
        ("rotation", -180, 180, 0), ("layer", -30, 100, default_layer),
    ):
        value = values.get(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high or not math.isfinite(value):
            raise ValueError(f"穿戴参数 {key} 必须在 {low} 到 {high} 之间。")
        result[key] = value
    result["layer"] = int(result["layer"])
    return result


def read_source(paths: list[Path]) -> CostumeSource:
    if not paths or len(paths) > MAX_FRAMES:
        raise ValueError(f"每套服装最多导入 {MAX_FRAMES} 张 PNG。")
    if len(paths) == 1 and paths[0].suffix.lower() == ".zip":
        return _read_zip(paths[0])
    if any(path.suffix.lower() != ".png" for path in paths):
        raise ValueError("请放入一套 ZIP，或同一件服装的一张或多张透明 PNG。")
    sizes = [path.stat().st_size for path in paths]
    if max(sizes) > MAX_PNG or sum(sizes) > MAX_BUNDLE:
        raise ValueError("PNG 文件总大小超过导入上限。")
    frames = {}
    for path in sorted(paths, key=lambda path: [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", path.name)]):
        match = re.fullmatch(r"([a-z][a-z0-9_]{0,39})[-_]([0-9]+)", path.stem.casefold())
        pose = match.group(1) if match else "idle"
        data = path.read_bytes()
        _png(data)
        frames.setdefault(pose, []).append(data)
    return CostumeSource(frames, {"name": paths[0].stem if len(paths) == 1 else ""})


def _read_zip(path: Path) -> CostumeSource:
    if path.stat().st_size > MAX_BUNDLE:
        raise ValueError("ZIP 不能超过 48 MB。")
    with zipfile.ZipFile(path) as archive:
        entries = {}
        infos = archive.infolist()
        if len(infos) > 2 * MAX_FRAMES + 40 or sum(info.file_size for info in infos) > MAX_BUNDLE:
            raise ValueError("ZIP 文件过多或解压后超过 48 MB。")
        for info in infos:
            name = _zip_path(info.orig_filename)
            folded = name.casefold()
            if folded in entries or stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1:
                raise ValueError("ZIP 包含重名文件、链接或加密文件。")
            entries[folded] = info
            if not info.is_dir() and folded != "manifest.json" and not folded.endswith(".png"):
                raise ValueError("ZIP 只能包含根目录 manifest.json 和 PNG 帧。")
        manifest_info = entries.get("manifest.json")
        if not manifest_info or manifest_info.file_size > 64 * 1024:
            raise ValueError("ZIP 根目录需要一个不超过 64 KB 的 manifest.json。")
        manifest = json.loads(archive.read(manifest_info).decode("utf-8-sig"))
        if not isinstance(manifest, dict) or manifest.get("version") != 1:
            raise ValueError("manifest.json 的 version 必须是 1。")
        category = manifest.get("category", "accessory")
        target = manifest.get("target", "both")
        if not isinstance(category, str) or category not in CATEGORIES or not isinstance(target, str) or target not in PETS:
            raise ValueError("manifest.json 的 category 或 target 无法识别。")
        frame_paths = manifest.get("frames")
        if not isinstance(frame_paths, dict) or not frame_paths:
            raise ValueError("manifest.json 需要声明 frames 中的动作和 PNG 文件列表。")
        def read_png(filename):
            if not isinstance(filename, str) or not filename.lower().endswith(".png"):
                raise ValueError("帧必须指向 ZIP 内的 PNG 文件。")
            info = entries.get(_zip_path(filename).casefold())
            if not info or info.is_dir() or info.file_size > MAX_PNG:
                raise ValueError(f"找不到有效的 PNG 帧：{filename}")
            data = archive.read(info)
            return data, _png(data)

        frames = {}
        total_frames = 0
        for pose, files in frame_paths.items():
            if not POSE_EXPRESSION.fullmatch(pose) or not isinstance(files, list) or not files:
                raise ValueError("动作名须使用小写英文、数字或下划线，每个动作至少有一帧。")
            total_frames += len(files)
            if total_frames > MAX_FRAMES:
                raise ValueError(f"每包最多导入 {MAX_FRAMES} 张 PNG。")
            frames[pose] = [read_png(filename)[0] for filename in files]
        cutout_paths = manifest.get("cutouts", {})
        if not isinstance(cutout_paths, dict) or (cutout_paths and (category != "outfit" or target == "both")):
            raise ValueError("身体遮片仅用于单角色的完整套装。")
        cutouts = {}
        for pose, files in cutout_paths.items():
            if pose not in frames or not isinstance(files, list) or len(files) != len(frames[pose]):
                raise ValueError("身体遮片必须与动作帧逐张对齐。")
            cutouts[pose] = []
            for filename in files:
                data = None
                if filename is not None:
                    data, mask = read_png(filename)
                    if mask.size() != QSize(96, 96):
                        raise ValueError("身体遮片必须使用 96 × 96 像素的画布。")
                cutouts[pose].append(data)
        fits = manifest.get("fit", {})
        if not isinstance(fits, dict) or any(pet not in ("tonyangduck", "urakbam") for pet in fits):
            raise ValueError("fit 可以包含两只角色各自的位置参数。")
        default_layer = CATEGORIES[category][2]
        manifest["fit"] = {pet: _normalized_fit(fit, default_layer) for pet, fit in fits.items()}
        return CostumeSource(frames, manifest, cutouts)


class Wardrobe:
    def __init__(self, root: Path, assets: Path, on_change, outfits_only=False):
        self.folder = Path(root) / "wardrobe"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.catalog_file = self.folder / "catalog.json"
        self.assets = Path(assets)
        self.starter_folder = self.assets / "starter_wardrobe"
        self.starter_ids = set()
        self.requested_look = None
        self.on_change = on_change
        self.outfits_only = outfits_only
        self.preview_frame = None
        self.preview_anchors = None
        self.preview_poses = None
        self.browser = None
        self.importer = None
        self.cache = {}
        self.body_cache = {}
        try:
            self.asset_anchors = json.loads((self.assets / "anchors.json").read_text("utf-8"))
        except (OSError, ValueError):
            self.asset_anchors = {}
        self.catalog = {"version": 1, "items": {}, "equipped": {}, "looks": {}}
        try:
            data = json.loads(self.catalog_file.read_text("utf-8"))
            if data.get("version") == 1 and all(isinstance(data.get(key), dict) for key in ("items", "equipped", "looks")):
                self.catalog = data
        except (OSError, ValueError, AttributeError):
            pass
        self._include_starter_collection()

    def _include_starter_collection(self):
        try:
            starter = json.loads((self.starter_folder / "catalog.json").read_text("utf-8"))
            version, items, looks = starter["version"], starter["items"], starter["looks"]
        except (OSError, ValueError, KeyError, TypeError):
            return
        self.starter_ids = set(items)
        self.requested_look = starter.get("requested_look")
        if self.catalog.get("starter_version") == version:
            return
        catalog = self._copy()
        known_legacy = starter.get("legacy_items", items) if catalog.get("starter_version") else []
        previous_ids = set(catalog.get("starter_items", known_legacy))
        for key, item in items.items():
            if key in catalog["items"]:
                saved = catalog["items"][key]
                catalog["items"][key] = {**item, "favorite": saved.get("favorite", False)}
            elif key not in previous_ids:
                catalog["items"][key] = item
        for title, look in looks.items():
            catalog["looks"].setdefault(title, look)
        catalog["starter_version"] = version
        catalog["starter_items"] = list(items)
        self._commit(catalog, notify=False)

    def apply_requested_look(self):
        name = self.requested_look
        look = self.catalog["looks"].get(name)
        if not look or self.catalog.get("applied_requested_look") == name:
            return
        catalog = self._copy()
        for pet, slots in look.items():
            item_id = slots.get("outfit")
            if item_id in catalog["items"]:
                catalog["equipped"].setdefault(pet, {})["outfit"] = item_id
        catalog["applied_requested_look"] = name
        self._commit(catalog, notify=False)

    def _commit(self, catalog, notify=True):
        temporary = self.catalog_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), "utf-8")
        temporary.replace(self.catalog_file)
        self.catalog = catalog
        if notify:
            self.on_change()

    def _copy(self):
        return json.loads(json.dumps(self.catalog, ensure_ascii=False))

    def _image_file(self, item_id, filename):
        folder = self.starter_folder if item_id in self.starter_ids else self.folder
        return folder / item_id / filename

    def import_costume(self, source, name, target, category, fits):
        name = name.strip()
        if not name or len(name) > 60 or target not in PETS or category not in CATEGORIES:
            raise ValueError("请填写 1～60 字的服装名称，并选择角色和分类。")
        digest = hashlib.sha256()
        for pose in sorted(source.frames):
            digest.update(pose.encode() + b"\0")
            for data in source.frames[pose]:
                digest.update(hashlib.sha256(data).digest())
        signature = digest.hexdigest()
        if any(item.get("digest") == signature and item.get("target") == target and item.get("category") == category
               for item in self.catalog["items"].values()):
            raise ValueError("同一角色和分类中已经有这套素材。")
        item_id = uuid.uuid4().hex
        directory = self.folder / item_id
        directory.mkdir()
        frames = {}
        try:
            for pose, images in source.frames.items():
                frames[pose] = []
                for index, data in enumerate(images):
                    filename = f"{pose}_{index:02d}.png"
                    self._image_file(item_id, filename).write_bytes(data)
                    frames[pose].append(filename)
            catalog = self._copy()
            catalog["items"][item_id] = {
                "name": name, "target": target, "category": category, "frames": frames,
                "fit": fits, "digest": signature, "favorite": False,
            }
            if source.cutouts and source.manifest.get("target") == target and category == "outfit":
                masks = {}
                for pose, images in source.cutouts.items():
                    masks[pose] = []
                    for index, data in enumerate(images):
                        filename = None
                        if data is not None:
                            filename = f"cutout_{pose}_{index:02d}.png"
                            self._image_file(item_id, filename).write_bytes(data)
                        masks[pose].append(filename)
                catalog["items"][item_id]["cutouts"] = masks
            self._commit(catalog)
        except Exception:
            if item_id not in self.catalog["items"]:
                shutil.rmtree(directory, ignore_errors=True)
            raise
        return item_id

    def wear(self, pet, item_id):
        catalog = self._copy()
        item = catalog["items"][item_id]
        if item["target"] not in {pet, "both"} or (self.outfits_only and item["category"] != "outfit"):
            return
        slots = catalog["equipped"].setdefault(pet, {})
        category = item["category"]
        conflicts = {"outfit", "pants", "skirt", "shirt", "shoes"} if category == "outfit" else {category}
        if category in {"pants", "skirt"}:
            conflicts |= {"pants", "skirt", "outfit"}
        if category in {"shirt", "shoes"}:
            conflicts.add("outfit")
        for conflict in conflicts:
            slots.pop(conflict, None)
        slots[category] = item_id
        self._commit(catalog)

    def remove(self, pet, item_id=None):
        catalog = self._copy()
        slots = catalog["equipped"].get(pet, {})
        catalog["equipped"][pet] = {key: value for key, value in slots.items() if item_id and value != item_id}
        self._commit(catalog)

    def favorite(self, item_id):
        catalog = self._copy()
        item = catalog["items"][item_id]
        item["favorite"] = not item["favorite"]
        self._commit(catalog)

    def delete(self, item_id):
        catalog = self._copy()
        catalog["items"].pop(item_id)
        for collection in [catalog["equipped"], *catalog["looks"].values()]:
            for slots in collection.values():
                for key in [key for key, value in slots.items() if value == item_id]:
                    del slots[key]
        self._commit(catalog)
        # Each generated UUID owns its own files. Avoid following arbitrary paths.
        if re.fullmatch(r"[0-9a-f]{32}", item_id):
            for path in (self.folder / item_id).glob("*.png"):
                path.unlink(missing_ok=True)
            directory = self.folder / item_id
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
        self.cache = {key: image for key, image in self.cache.items() if key[0] != item_id}
        self.body_cache = {key: image for key, image in self.body_cache.items() if key[0] != item_id}

    def save_look(self, name):
        catalog = self._copy()
        catalog["looks"][name] = {pet: dict(slots) for pet, slots in catalog["equipped"].items()}
        self._commit(catalog)

    def load_look(self, name):
        catalog = self._copy()
        catalog["equipped"] = {pet: dict(slots) for pet, slots in catalog["looks"][name].items()}
        self._commit(catalog)

    def export(self, item_id, target: Path):
        item = self.catalog["items"][item_id]
        manifest = {"version": 1, **{key: item[key] for key in ("name", "target", "category", "fit")},
                    "frames": {pose: [f"frames/{filename}" for filename in files] for pose, files in item["frames"].items()}}
        masks = item.get("cutouts", {})
        if masks:
            manifest["cutouts"] = {
                pose: [f"cutouts/{filename}" if filename else None for filename in files]
                for pose, files in masks.items()
            }
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        try:
            with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
                for filename in dict.fromkeys(file for files in item["frames"].values() for file in files):
                    archive.write(self._image_file(item_id, filename), f"frames/{filename}")
                for filename in dict.fromkeys(mask for files in masks.values() for mask in files if mask):
                    archive.write(self._image_file(item_id, filename), f"cutouts/{filename}")
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)

    def frame(self, pet, pose, index):
        if self.preview_frame:
            return self.preview_frame(pet, pose, index)
        directory = self.assets / "characters" / pet
        paths = sorted((directory / pose).glob("*.png")) or sorted((directory / "idle").glob("*.png"))
        return QPixmap(str(paths[index % len(paths)])) if paths else QPixmap()

    def anchors(self, pet, pose="idle", index=0):
        if self.preview_anchors:
            return self.preview_anchors(pet, pose, index)
        source = self.asset_anchors.get(pet, {})
        frames = source.get(pose) or source.get("idle") or []
        return frames[index % len(frames)] if frames else {}

    def poses(self, pet):
        if self.preview_poses:
            return list(dict.fromkeys(["idle", *self.preview_poses(pet)]))
        here = self.assets / "characters" / pet
        return ["idle", *sorted(path.name for path in here.glob("*") if path.is_dir() and path.name != "idle")]

    @staticmethod
    def pick_frame(frames, category, pose, index):
        available = frames.get(pose)
        if available:
            return available[index % len(available)], pose
        if category in BODY_CATEGORIES and pose not in STATIC_FIT_POSES:
            return None, None
        if "idle" in frames:
            return frames["idle"][0], "idle"
        if category in BODY_CATEGORIES:
            return None, None
        return next(iter(frames.values()))[0], "idle"

    @staticmethod
    def fit_supports_cutout(fit):
        return (fit.get("x", 0) == fit.get("y", 0) == fit.get("rotation", 0) == 0
                and fit.get("scale", 1) == 1 and fit.get("layer", 29) >= 0)

    @staticmethod
    def hide_body_pixels(sprite, mask):
        if sprite.isNull() or mask.isNull() or sprite.size() != mask.size():
            return sprite
        dressed_body = sprite.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        painter = QPainter(dressed_body)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
        painter.drawPixmap(0, 0, mask)
        painter.end()
        return QPixmap.fromImage(dressed_body)

    def body_for(self, sprite, pet, pose, index, outfit_id=None):
        item_id = outfit_id or self.catalog["equipped"].get(pet, {}).get("outfit")
        item = self.catalog["items"].get(item_id)
        if not item or not item.get("cutouts") or not self.fit_supports_cutout(item["fit"].get(pet, {})):
            return sprite
        overlay, source_pose = self.pick_frame(item["frames"], "outfit", pose, index)
        masks = item["cutouts"].get(source_pose)
        mask = masks[index % len(masks) if source_pose == pose else 0] if overlay and masks else None
        if not mask:
            return sprite
        key = item_id, mask, sprite.cacheKey()
        if key not in self.body_cache:
            if len(self.body_cache) >= 40:
                self.body_cache.pop(next(iter(self.body_cache)))
            self.body_cache[key] = self.hide_body_pixels(sprite, self._pixmap(item_id, mask))
        return self.body_cache[key]

    def draw_overlay(self, painter, pet, pose, category, sprite, source_pose, current_anchors, fit):
        if sprite.isNull():
            return
        anchor_name = CATEGORIES[category][1]
        actual = current_anchors.get(anchor_name)
        is_canvas = (sprite.width(), sprite.height()) == (96, 96)
        if is_canvas:
            base = self.anchors(pet).get(anchor_name)
            if actual is None or base is None:
                return
            pivot = actual if source_pose == pose else base
            x, y = -pivot[0], -pivot[1]
        else:
            if actual is None:
                return
            x = -sprite.width() / 2
            y = -sprite.height() if category in {"hat", "headwear"} else -sprite.height() / 2
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.translate(actual[0] + fit["x"], actual[1] + fit["y"])
        painter.rotate(fit["rotation"])
        painter.scale(fit["scale"], fit["scale"])
        painter.drawPixmap(QPointF(x, y), sprite)
        painter.restore()

    def _pixmap(self, item_id, filename):
        key = (item_id, filename)
        if key not in self.cache:
            if len(self.cache) >= 144:
                self.cache.pop(next(iter(self.cache)))
            self.cache[key] = QPixmap(str(self._image_file(item_id, filename)))
        return self.cache[key]

    def paint(self, painter, pet_id, pose, frame_index, anchors, front: bool, outfit_id=None, trim_head=False):
        overlays = []
        equipped = (outfit_id,) if outfit_id else self.catalog["equipped"].get(pet_id, {}).values()
        for item_id in equipped:
            item = self.catalog["items"].get(item_id)
            if not item or (self.outfits_only and item["category"] != "outfit"):
                continue
            category = item["category"]
            fit = item["fit"].get(pet_id) or _normalized_fit({}, CATEGORIES[category][2])
            if (fit["layer"] >= 0) != front:
                continue
            filename, source_pose = self.pick_frame(item["frames"], category, pose, frame_index)
            if filename:
                overlays.append((fit["layer"], category, self._pixmap(item_id, filename), source_pose, fit))
        for _, category, pixmap, source_pose, fit in sorted(overlays, key=lambda overlay: overlay[0]):
            if trim_head and category == "outfit" and "face" in anchors:
                top = min(95, max(0, int(anchors["face"][1]) - 1))
                painter.save()
                painter.setClipRect(0, top, 96, 96 - top, Qt.ClipOperation.IntersectClip)
            self.draw_overlay(painter, pet_id, pose, category, pixmap, source_pose, anchors, fit)
            if trim_head and category == "outfit" and "face" in anchors:
                painter.restore()

    def copy_spec(self, target, category):
        pets = ["tonyangduck", "urakbam"] if target == "both" else [target]
        title, key, layer = CATEGORIES[category]
        lines = [f"兔鹿小屋｜{title}制作规范", "",
                 "用随附的对位模板和已确认角色图参考头身比例、现有配色和像素颗粒。只画服装本身，保留透明背景。",
                 "画布 96 × 96 px，RGBA 透明 PNG。使用清晰的像素轮廓和柔和配色，边缘保持干净，不加背景、文字、水印或重复绘制角色。核心遮盖只落在服装应穿戴的部位。",
                 "坐标从左上角 (0, 0) 起，x 向右、y 向下。按模板朝向绘制，桌宠面向反侧时会翻转整张画布。",
                 f"分类用 {category}，默认图层为 {layer}。负值在角色背后，非负值在角色前方，数值越大越靠前。"]
        for pet in pets:
            coordinates = self.anchors(pet)
            point = coordinates.get(key)
            lines.append(f"{PETS[pet]}（{pet}）的 {key} 锚点：{tuple(point) if point else '暂不可从素材读取，请导出软件中的参考模板查看'}。动作：{', '.join(self.poses(pet))}。")
        lines += [
            "两只角色的头宽、身体和锚点不同。单件通用素材可以分别调整坐标。服装轮廓无法共用时，建议分别提交两份素材。",
            "默认优先用与动作匹配的帧。静态小配件可跟随锚点。贴身服装在缺少兼容动作帧时暂时隐藏。绘制跳跃等动作时，为袖子与饰品留出空白，避免越出画布。",
            "单张 PNG 直接导入。PNG 序列按 idle_00.png、idle_01.png、walk_00.png 等命名并一起导入；也可先将精灵表拆成独立 96×96 帧。",
            "ZIP 根目录放 manifest.json，帧放 frames/，每个动作的帧顺序由列表决定。最小示例：",
            json.dumps({"version": 1, "name": title, "target": target, "category": category,
                        "frames": {"idle": ["frames/idle_00.png"]},
                        "fit": {pet: {"x": 0, "y": 0, "scale": 1, "rotation": 0, "layer": layer} for pet in pets}},
                       ensure_ascii=False, indent=2),
        ]
        QApplication.clipboard().setText("\n".join(lines))

    def save_template(self, parent, pet, category):
        filename, _ = QFileDialog.getSaveFileName(parent, "导出 96 × 96 对位模板", f"{pet}_{category}_template.png", "PNG (*.png)")
        if not filename:
            return
        pixmap = self.frame(pet, "idle", 0)
        if pixmap.isNull():
            QMessageBox.warning(parent, "参考素材不可用", "当前角色的待机帧没有加载。")
            return
        template = QImage(96, 96, QImage.Format.Format_RGBA8888)
        template.fill(QColor("#fff4e8"))
        painter = QPainter(template)
        painter.drawPixmap(0, 0, pixmap)
        painter.setPen(QPen(QColor(148, 98, 90, 105)))
        for pos in range(0, 96, 8):
            painter.drawLine(pos, 0, pos, 95)
            painter.drawLine(0, pos, 95, pos)
        anchor = self.anchors(pet).get(CATEGORIES[category][1])
        if anchor:
            x, y = map(round, anchor)
            painter.setPen(QPen(QColor("#ee476f")))
            painter.drawLine(x - 4, y, x + 4, y)
            painter.drawLine(x, y - 4, x, y + 4)
        painter.end()
        if not template.save(filename, "PNG"):
            QMessageBox.warning(parent, "保存失败", "请选择可写入的位置。")

    def open_wardrobe(self):
        if self.browser is None:
            self.browser = WardrobeWindow(self)
        self.browser.refresh()
        self.browser.show()
        self.browser.raise_()
        self.browser.activateWindow()

    def open_importer(self):
        if self.importer is None:
            self.importer = ImporterWindow(self)
        self.importer.show()
        self.importer.raise_()
        self.importer.activateWindow()


def _combo(entries):
    box = QComboBox()
    for name, value in entries:
        box.addItem(name, value)
    return box


def _select(box, value):
    index = box.findData(value)
    if index != -1:
        box.setCurrentIndex(index)


def _button(layout, text, callback):
    button = QPushButton(text)
    button.clicked.connect(callback)
    layout.addWidget(button)
    return button


class CostumePreview(QWidget):
    def __init__(self, renderer):
        super().__init__()
        self.renderer = renderer
        self.setMinimumSize(192, 192)
        self.setAccessibleName("角色穿戴预览")

    def sizeHint(self):
        return QSize(216, 216)

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(QPen(QColor("#ead1ca")))
            painter.setBrush(QColor("#fff8f0"))
            painter.drawRoundedRect(QRectF(self.rect().adjusted(1, 1, -2, -2)), 14, 14)
            scale = max(1, min(self.width(), self.height()) // 96)
            painter.translate((self.width() - 96 * scale) / 2, (self.height() - 96 * scale) / 2)
            painter.scale(scale, scale)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
            self.renderer(painter)
        finally:
            painter.end()


class WardrobeWindow(QDialog):
    def __init__(self, wardrobe):
        super().__init__()
        self.wardrobe = wardrobe
        self.setWindowTitle(TITLE)
        self.resize(698, 512)
        outer = QVBoxLayout(self)
        heading = QLabel(TITLE)
        heading.setProperty("hero", True)
        outer.addWidget(heading)

        filters = QHBoxLayout()
        self.pet = _combo((name, pet) for pet, name in PETS.items() if pet != "both")
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索服装名称")
        self.favorites = QCheckBox("只看收藏")
        for control in (self.pet, self.search, self.favorites):
            filters.addWidget(control)
        outer.addLayout(filters)

        content = QHBoxLayout()
        self.items = QListWidget()
        self.items.setIconSize(QSize(38, 38))
        self.items.setAlternatingRowColors(True)
        self.items.itemSelectionChanged.connect(self.show_selection)
        self.items.itemDoubleClicked.connect(lambda _: self.wear())
        content.addWidget(self.items, 3)
        aside = QVBoxLayout()
        self.preview = CostumePreview(self.paint_preview)
        aside.addWidget(self.preview, 1)
        self.details = QLabel()
        self.details.setWordWrap(True)
        self.details.setTextFormat(Qt.TextFormat.PlainText)
        aside.addWidget(self.details)
        content.addLayout(aside, 2)
        outer.addLayout(content, 1)

        row = QHBoxLayout()
        _button(row, "穿戴", self.wear)
        _button(row, "卸下选中", self.take_off)
        _button(row, "恢复默认", self.reset)
        _button(row, "收藏 / 取消", self.toggle_favorite)
        _button(row, "导出素材包", self.export)
        _button(row, "删除", self.delete)
        outer.addLayout(row)

        looks = QHBoxLayout()
        self.look = QComboBox()
        looks.addWidget(self.look, 1)
        _button(looks, "保存两只的穿搭", self.save_look)
        _button(looks, "应用穿搭", self.apply_look)
        outer.addLayout(looks)

        tools = QHBoxLayout()
        _button(tools, "导入新服装", wardrobe.open_importer)
        _button(tools, "一键复制素材规范", self.copy_spec)
        _button(tools, "导出对位模板", self.save_template)
        tools.addStretch()
        outer.addLayout(tools)
        self.status = QLabel()
        outer.addWidget(self.status)
        self.pet.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.favorites.toggled.connect(self.refresh)
        self.refresh()

    def selected_id(self):
        item = self.items.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def refresh(self):
        selected = self.selected_id()
        chosen_look = self.look.currentData()
        pet = self.pet.currentData()
        text = self.search.text().strip().casefold()
        catalog = self.wardrobe.catalog
        equipped = catalog["equipped"].get(pet, {}).values()
        self.items.clear()
        for item_id, item in sorted(catalog["items"].items(), key=lambda entry: (not entry[1]["favorite"], entry[1]["name"])):
            if item["target"] not in {pet, "both"} or item["category"] != "outfit":
                continue
            if text not in item["name"].casefold() or (self.favorites.isChecked() and not item["favorite"]):
                continue
            prefix = "★ " if item["favorite"] else ""
            suffix = "   ·   已穿戴" if item_id in equipped else ""
            row = QListWidgetItem(prefix + item["name"] + suffix)
            filenames = item["frames"].get("idle") or next(iter(item["frames"].values()))
            row.setIcon(QIcon(self.wardrobe._pixmap(item_id, filenames[0])))
            row.setData(Qt.ItemDataRole.UserRole, item_id)
            self.items.addItem(row)
            if item_id == selected:
                self.items.setCurrentItem(row)
        if self.items.currentItem() is None and self.items.count():
            self.items.setCurrentRow(0)
        self.look.clear()
        self.look.addItem("选择双人穿搭", None)
        for name in sorted(catalog["looks"]):
            self.look.addItem(name, name)
        _select(self.look, chosen_look)
        self.status.setText("先导入一件适合娃娃的服装吧。" if not catalog["items"] else "")
        self.show_selection()

    def paint_preview(self, painter):
        pet = self.pet.currentData()
        anchors = self.wardrobe.anchors(pet)
        outfit = self.selected_id()
        self.wardrobe.paint(painter, pet, "idle", 0, anchors, False, outfit)
        frame = self.wardrobe.frame(pet, "idle", 0)
        painter.drawPixmap(0, 0, self.wardrobe.body_for(frame, pet, "idle", 0, outfit))
        self.wardrobe.paint(painter, pet, "idle", 0, anchors, True, outfit)

    def show_selection(self):
        item = self.wardrobe.catalog["items"].get(self.selected_id())
        if item:
            category = CATEGORIES[item["category"]][0]
            self.details.setText(f"{item['name']} · {category}\n{PETS[item['target']]} · {', '.join(item['frames'])}")
        else:
            self.details.setText("这里预览当前角色的穿搭。")
        self.preview.update()

    def wear(self):
        item_id = self.selected_id()
        if item_id:
            self.wardrobe.wear(self.pet.currentData(), item_id)
            self.refresh()

    def take_off(self):
        item_id = self.selected_id()
        if item_id:
            self.wardrobe.remove(self.pet.currentData(), item_id)
            self.refresh()

    def reset(self):
        self.wardrobe.remove(self.pet.currentData())
        self.refresh()

    def toggle_favorite(self):
        item_id = self.selected_id()
        if item_id:
            self.wardrobe.favorite(item_id)
            self.refresh()

    def export(self):
        item_id = self.selected_id()
        if not item_id:
            return
        filename, _ = QFileDialog.getSaveFileName(self, "导出素材包", "costume.zip", "ZIP (*.zip)")
        if filename:
            try:
                self.wardrobe.export(item_id, Path(filename))
                self.status.setText("素材包已导出。")
            except (OSError, zipfile.BadZipFile) as error:
                QMessageBox.warning(self, "导出失败", str(error))

    def delete(self):
        item_id = self.selected_id()
        if item_id and QMessageBox.question(self, "删除这件服装？", "删除衣橱里的副本，并将它从已保存穿搭中移除。") == QMessageBox.StandardButton.Yes:
            try:
                self.wardrobe.delete(item_id)
            except OSError as error:
                QMessageBox.warning(self, "无法删除部分文件", str(error))
            self.refresh()

    def save_look(self):
        name, accepted = QInputDialog.getText(self, "保存穿搭", "穿搭名称")
        name = name.strip()
        if accepted and name:
            if name in self.wardrobe.catalog["looks"] and QMessageBox.question(self, "更新穿搭？", "已有同名穿搭，是否保存这次的组合？") != QMessageBox.StandardButton.Yes:
                return
            self.wardrobe.save_look(name)
            self.refresh()
            _select(self.look, name)
            self.status.setText("穿搭已保存。")

    def apply_look(self):
        name = self.look.currentData()
        if name:
            self.wardrobe.load_look(name)
            self.refresh()

    def spec_selection(self):
        return "outfit"

    def copy_spec(self):
        self.wardrobe.copy_spec(self.pet.currentData(), self.spec_selection())
        self.status.setText("素材规范已复制。")

    def save_template(self):
        self.wardrobe.save_template(self, self.pet.currentData(), self.spec_selection())


class DropArea(QLabel):
    def __init__(self, callback):
        super().__init__("把透明 PNG、PNG 序列或 ZIP 拖到这里")
        self.callback = callback
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMinimumHeight(66)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("padding: 12px; border: 2px dashed #dcbfb7; border-radius: 12px; background: #fff6eb;")

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() and all(url.isLocalFile() for url in mime.urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            event.acceptProposedAction()
            self.callback(paths)


class ImporterWindow(QDialog):
    def __init__(self, wardrobe):
        super().__init__()
        self.wardrobe = wardrobe
        self.setWindowTitle("导入新服装 · 兔鹿小屋")
        self.resize(688, 514)
        self.source = None
        self.thumbnails = {}
        self.fits = {}
        self.editing_pet = None
        self.switching = False
        self.last_saved = None

        outer = QVBoxLayout(self)
        row = QHBoxLayout()
        left = QVBoxLayout()
        form = QFormLayout()
        self.target = _combo((name, key) for key, name in PETS.items())
        self.name = QLineEdit()
        self.name.setMaxLength(60)
        self.name.setPlaceholderText("例如 蓝莓小礼服")
        form.addRow("适用角色", self.target)
        form.addRow("服装名称", self.name)
        left.addLayout(form)
        self.drop = DropArea(self.load_files)
        left.addWidget(self.drop)
        _button(left, "选择文件…", self.choose_files)
        self.coverage = QLabel()
        self.coverage.setWordWrap(True)
        self.coverage.setTextFormat(Qt.TextFormat.PlainText)
        left.addWidget(self.coverage)

        alignment = QFormLayout()
        self.x = QSpinBox()
        self.y = QSpinBox()
        self.rotation = QSpinBox()
        self.layer = QSpinBox()
        for field, lower, upper in ((self.x, -96, 96), (self.y, -96, 96),
                                     (self.rotation, -180, 180), (self.layer, -30, 100)):
            field.setRange(lower, upper)
        self.scale = QDoubleSpinBox()
        self.scale.setRange(.1, 5)
        self.scale.setSingleStep(.1)
        alignment.addRow("左右偏移（像素）", self.x)
        alignment.addRow("上下偏移（像素）", self.y)
        alignment.addRow("缩放", self.scale)
        alignment.addRow("旋转（度）", self.rotation)
        alignment.addRow("图层", self.layer)
        left.addLayout(alignment)
        _button(left, "恢复这只角色的默认位置", self.reset_fit)
        row.addLayout(left, 5)

        right = QVBoxLayout()
        self.preview = CostumePreview(self.paint_preview)
        right.addWidget(self.preview, 1)
        preview_controls = QFormLayout()
        self.pet = _combo([])
        self.pose = _combo([])
        self.index = QSpinBox()
        self.index.setRange(0, 0)
        preview_controls.addRow("预览角色", self.pet)
        preview_controls.addRow("预览动作", self.pose)
        preview_controls.addRow("帧", self.index)
        right.addLayout(preview_controls)
        _button(right, "一键复制素材规范", self.copy_spec)
        _button(right, "导出对位模板", self.save_template)
        row.addLayout(right, 4)
        outer.addLayout(row, 1)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        outer.addWidget(self.status)
        actions = QHBoxLayout()
        actions.addStretch()
        self.try_button = _button(actions, "穿戴已保存服装", self.try_on)
        self.try_button.setEnabled(False)
        self.save_button = _button(actions, "保存到衣橱", self.save)
        self.save_button.setEnabled(False)
        outer.addLayout(actions)

        self.target.currentIndexChanged.connect(self.update_target)
        self.pet.currentIndexChanged.connect(self.update_pet)
        self.pose.currentIndexChanged.connect(self.update_pose)
        self.index.valueChanged.connect(lambda _: self.preview.update())
        for field in self.fit_inputs().values():
            field.valueChanged.connect(self.update_fit)
        self.update_target()

    def fit_inputs(self):
        return {"x": self.x, "y": self.y, "rotation": self.rotation, "scale": self.scale, "layer": self.layer}

    def default_fit(self):
        return _normalized_fit({}, CATEGORIES["outfit"][2])

    def update_target(self):
        target = self.target.currentData()
        current = self.pet.currentData()
        pets = ("tonyangduck", "urakbam") if target == "both" else (target,)
        self.pet.blockSignals(True)
        self.pet.clear()
        for pet in pets:
            self.pet.addItem(PETS[pet], pet)
        _select(self.pet, current)
        self.pet.blockSignals(False)
        self.update_pet()

    def update_pet(self):
        pet = self.pet.currentData()
        if not pet:
            return
        self.editing_pet = pet
        self.switching = True
        fit = self.fits.get(pet, self.default_fit())
        for key, control in self.fit_inputs().items():
            control.setValue(fit[key])
        current = self.pose.currentData()
        self.pose.clear()
        poses = self.wardrobe.poses(pet)
        for pose in poses:
            self.pose.addItem(pose, pose)
        _select(self.pose, current)
        self.switching = False
        self.update_pose()

    def update_pose(self):
        if self.switching:
            return
        pose = self.pose.currentData()
        frames = self.source.frames.get(pose, ()) if self.source else ()
        frame_count = len(frames)
        pet = self.pet.currentData()
        frame_count = max(frame_count, self._available_pose_frames(pet, pose))
        self.index.setMaximum(max(0, frame_count - 1))
        self.preview.update()

    def _available_pose_frames(self, pet, pose):
        if not pet or not pose:
            return 0
        path = self.wardrobe.assets / "characters" / pet / pose
        return len(list(path.glob("*.png")))

    def update_fit(self):
        if self.editing_pet and not self.switching:
            self.fits[self.editing_pet] = {key: field.value() for key, field in self.fit_inputs().items()}
            self.preview.update()

    def reset_fit(self):
        self.fits.pop(self.editing_pet, None)
        self.update_pet()

    def choose_files(self):
        names, _ = QFileDialog.getOpenFileNames(self, "选择透明 PNG 或一套 ZIP", "", "服装素材 (*.png *.zip)")
        if names:
            self.load_files([Path(name) for name in names])

    def load_files(self, paths):
        try:
            source = read_source(paths)
        except (OSError, ValueError, TypeError, OverflowError, zipfile.BadZipFile, NotImplementedError, RuntimeError) as error:
            self.status.setText(f"无法读取素材：{error}")
            return
        if source.manifest.get("category", "outfit") != "outfit":
            self.status.setText("衣橱只导入完整套装。帽子、眼镜和手持款可以在「小道具」选择。")
            return
        self.source = source
        self.thumbnails = {}
        self.last_saved = None
        self.try_button.setEnabled(False)
        manifest = source.manifest
        if not self.name.text().strip() and isinstance(manifest.get("name"), str) and manifest["name"]:
            self.name.setText(manifest["name"])
        if isinstance(manifest.get("target"), str):
            _select(self.target, manifest["target"])
        self.fits = dict(manifest.get("fit", {}))
        self.drop.setText(f"已选 {sum(map(len, source.frames.values()))} 帧\n可拖入其他文件替换预览")
        self.update_pet()
        self.update_coverage()
        self.save_button.setEnabled(True)
        self.status.setText("调整穿戴位置后，保存到衣橱。")

    def update_coverage(self):
        if not self.source:
            self.coverage.setText("")
            return
        listing = " · ".join(f"{pose} {len(files)} 帧" for pose, files in self.source.frames.items())
        fallback = "贴身服装会在缺少专用帧的动作中暂时隐藏。"
        self.coverage.setText(f"支持动作：{listing}\n{fallback}")

    def paint_preview(self, painter):
        pet = self.pet.currentData()
        pose = self.pose.currentData()
        if not pet or not pose:
            return
        index = self.index.value()
        category = "outfit"
        frame = self.wardrobe.frame(pet, pose, index)
        if not self.source:
            painter.drawPixmap(0, 0, frame)
            return
        image, source_pose = self.wardrobe.pick_frame(self.source.frames, category, pose, index)
        fit = self.fits.get(pet, self.default_fit())
        if not image:
            painter.drawPixmap(0, 0, frame)
            return
        if image not in self.thumbnails:
            self.thumbnails[image] = QPixmap.fromImage(QImage.fromData(image, "PNG"))
        pixmap = self.thumbnails[image]
        masks = self.source.cutouts.get(source_pose)
        if (masks and self.target.currentData() == self.source.manifest.get("target") == pet
                and category == "outfit" and self.wardrobe.fit_supports_cutout(fit)):
            data = masks[index % len(masks) if source_pose == pose else 0]
            if data:
                if data not in self.thumbnails:
                    self.thumbnails[data] = QPixmap.fromImage(QImage.fromData(data, "PNG"))
                frame = self.wardrobe.hide_body_pixels(frame, self.thumbnails[data])
        anchors = self.wardrobe.anchors(pet, pose, index)
        if fit["layer"] >= 0:
            painter.drawPixmap(0, 0, frame)
        self.wardrobe.draw_overlay(painter, pet, pose, category, pixmap, source_pose, anchors, fit)
        if fit["layer"] < 0:
            painter.drawPixmap(0, 0, frame)

    def save(self):
        if self.source is None:
            return
        target = self.target.currentData()
        applicable = ("tonyangduck", "urakbam") if target == "both" else (target,)
        try:
            self.last_saved = self.wardrobe.import_costume(
                self.source, self.name.text(), target, "outfit",
                {pet: self.fits.get(pet, self.default_fit()) for pet in applicable},
            )
        except (OSError, ValueError) as error:
            self.status.setText(str(error))
            return
        self.try_button.setEnabled(True)
        self.status.setText("服装已保存。现在可以穿到预览的角色身上。")
        if self.wardrobe.browser is not None:
            self.wardrobe.browser.refresh()

    def try_on(self):
        if not self.last_saved or self.last_saved not in self.wardrobe.catalog["items"]:
            return
        self.wardrobe.wear(self.pet.currentData(), self.last_saved)
        self.status.setText(f"{PETS[self.pet.currentData()]}已经换好啦。")
        if self.wardrobe.browser is not None:
            self.wardrobe.browser.refresh()

    def copy_spec(self):
        self.wardrobe.copy_spec(self.target.currentData(), "outfit")
        self.status.setText("素材规范已复制。")

    def save_template(self):
        self.wardrobe.save_template(self, self.pet.currentData(), "outfit")
