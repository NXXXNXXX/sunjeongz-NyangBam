"""Per-pet accessory choices and compact, anchored pixel art."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPoint, QSignalBlocker, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygon
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QVBoxLayout, QWidget,
)

from pet_assets import NAMES, PETS


ASSETS = Path(__file__).resolve().parent / "assets"
SLOTS = {"hand": "手持", "head": "帽子", "face": "眼镜"}
CHOICES = {
    "hand": {
        "guitar": "莓红吉他", "ukulele": "蜂蜜尤克里里", "mic": "银色小话筒",
        "book": "摊开的小书", "flower": "粉色小花", "bouquet": "春日花束",
        "milk_tea": "珍珠奶茶", "soda": "青柠气泡水", "snack": "巧克力曲奇",
        "duck": "掌心小鸭", "bear": "焦糖小熊", "controller": "游戏手柄",
        "wand": "星星魔法棒",
    },
    "head": {
        "duck_cap": "黄色鸭鸭帽", "santa": "圣诞红帽", "beret": "紫星贝雷帽",
        "trail": "森林探险帽", "sailor": "蓝白水手帽", "blossom": "草莓花环",
    },
    "face": {
        "clear": "透明银边圆眼镜", "tortoise": "琥珀半框眼镜", "sun": "烟灰墨镜",
        "hearts": "蜜桃爱心眼镜", "star": "冰蓝星星眼镜",
    },
}
STOCK = {"guitar": 26, "book": 23, "flower": 25, "milk_tea": 24, "snack": 21, "duck": 22}
HAND_BUSY = {
    "cheer", "drag", "flower", "guitar", "milk_tea", "phone", "photo",
    "shared_scarf", "sleep", "snack", "study", "wave",
}
REFERENCES = {
    "tonyangduck": {"hand": (36, 71), "head": (46, 34), "face": (46, 44)},
    "urakbam": {"hand": (31, 71), "head": (48, 32), "face": (48, 45)},
}
INK = "#614252"
CREAM = "#fff1cc"
WHITE = "#fff8e9"
GREEN = "#56866a"


class PixelArt:
    def __init__(self, w, h):
        self.image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        self.image.fill(Qt.GlobalColor.transparent)
        self.p = QPainter(self.image)

    @staticmethod
    def points(coords):
        return QPolygon([QPoint(*xy) for xy in coords])

    def poly(self, coords, fill, edge=INK):
        self.p.setPen(QPen(QColor(edge)) if edge else Qt.PenStyle.NoPen)
        self.p.setBrush(QColor(fill) if fill else Qt.BrushStyle.NoBrush)
        self.p.drawPolygon(self.points(coords))

    def line(self, coords, color, width=1):
        self.p.setPen(QPen(QColor(color), width))
        self.p.drawPolyline(self.points(coords))

    def box(self, x, y, w, h, color):
        self.p.fillRect(x, y, w, h, QColor(color))

    def finish(self):
        self.p.end()
        return self.image


def _hand(key):
    a = PixelArt(28, 28)
    if key == "ukulele":
        a.poly([(4, 19), (7, 16), (11, 17), (19, 9), (19, 6), (23, 2),
                (26, 4), (25, 8), (22, 10), (15, 19), (16, 24), (12, 26), (6, 25), (3, 22)],
               "#dda465")
        a.line([(7, 21), (22, 6)], "#fbe2a2")
        a.line([(7, 23), (22, 8)], "#a5644a")
        a.box(8, 19, 4, 4, "#795044")
        a.box(7, 22, 3, 1, CREAM)
        a.box(21, 4, 3, 1, WHITE)
    elif key == "mic":
        a.poly([(8, 18), (17, 9), (20, 12), (12, 24), (8, 25), (6, 22)], "#66556f")
        a.poly([(15, 8), (17, 4), (21, 3), (25, 6), (25, 11), (21, 14), (17, 12)], "#b9b7c8")
        a.line([(17, 7), (23, 10)], "#858099")
        a.line([(18, 5), (23, 8)], WHITE)
        a.line([(16, 12), (20, 14)], "#f0abbb", 2)
    elif key == "bouquet":
        a.poly([(6, 13), (21, 12), (19, 19), (13, 26), (10, 25)], "#ead3b9", "#956156")
        a.line([(9, 14), (13, 22), (18, 13)], GREEN)
        for x, y, fill in ((7, 9, "#e59eb5"), (13, 6, "#bd9cd1"), (19, 10, "#ffd192")):
            a.poly([(x, y - 3), (x + 3, y - 2), (x + 4, y + 1), (x + 2, y + 3),
                    (x - 2, y + 3), (x - 4, y), (x - 3, y - 2)], fill, "#996178")
            a.box(x, y, 2, 1, CREAM)
        a.line([(10, 22), (16, 22), (18, 24)], "#c1768e")
    elif key == "soda":
        a.line([(16, 10), (18, 4), (22, 3)], "#78a4af", 2)
        a.poly([(6, 8), (22, 8), (19, 25), (10, 25)], "#a9d3bd", "#4d786f")
        a.poly([(8, 15), (21, 15), (19, 24), (10, 24)], "#d2dd85", None)
        a.line([(7, 10), (21, 10)], WHITE)
        for x, y in ((10, 16), (14, 19), (17, 15), (16, 22)):
            a.box(x, y, 2, 2, "#f5f0b2")
        a.poly([(5, 8), (7, 5), (11, 6), (12, 9), (9, 12), (6, 11)], "#d9e499", "#6a985e")
    elif key == "bear":
        a.poly([(6, 13), (4, 8), (6, 5), (10, 5), (12, 7), (16, 7), (18, 5), (22, 5),
                (24, 8), (22, 13), (23, 17), (21, 21), (18, 21), (18, 25), (10, 25),
                (10, 21), (7, 21), (5, 18)], "#c69772", "#7a504e")
        a.box(7, 7, 3, 2, "#e6b3a3")
        a.box(19, 7, 3, 2, "#e6b3a3")
        a.box(9, 12, 2, 2, INK)
        a.box(17, 12, 2, 2, INK)
        a.poly([(11, 15), (17, 15), (18, 17), (16, 19), (12, 19), (10, 17)], CREAM, None)
        a.box(13, 15, 2, 2, INK)
        a.poly([(9, 19), (14, 21), (19, 19), (18, 23), (14, 22), (10, 23)], "#c57686")
    elif key == "controller":
        a.poly([(4, 12), (6, 8), (10, 7), (18, 7), (23, 9), (25, 14), (26, 19),
                (23, 22), (19, 21), (16, 18), (11, 18), (8, 21), (4, 21), (2, 18)],
               "#8a789b", "#473650")
        a.line([(7, 9), (11, 8), (18, 8)], "#ddbad8")
        a.box(8, 11, 2, 6, "#413645")
        a.box(6, 13, 6, 2, "#413645")
        for x, y, color in ((20, 11, "#efa7b4"), (18, 13, "#d9b2e2"), (22, 13, "#9dc8b5"), (20, 15, "#eec489")):
            a.box(x, y, 2, 2, color)
    elif key == "wand":
        a.line([(17, 10), (7, 24)], "#87649c", 3)
        a.line([(17, 10), (7, 24)], "#e2b5e6")
        a.poly([(19, 2), (21, 7), (26, 8), (22, 11), (23, 16), (18, 13), (13, 16),
                (14, 11), (10, 8), (16, 7)], "#f6d288", "#a66d63")
        a.box(18, 7, 2, 3, WHITE)
        a.box(5, 8, 2, 2, "#d3abd8")
        a.box(25, 18, 2, 2, "#e8a1b1")
    return a.finish()


def _hat(key):
    a = PixelArt(40, 30)
    if key == "duck_cap":
        a.poly([(8, 20), (9, 14), (13, 10), (26, 10), (31, 14), (32, 20), (35, 22),
                (31, 26), (10, 26), (5, 24), (5, 22)], "#f3cc67", "#936243")
        a.line([(11, 15), (15, 11), (24, 11)], "#ffef9d")
        a.box(14, 16, 2, 3, "#735347")
        a.box(23, 16, 2, 3, "#735347")
        a.poly([(16, 20), (22, 20), (24, 22), (21, 24), (17, 24), (14, 22)], "#ef9953", "#b17452")
    elif key == "santa":
        a.poly([(11, 22), (12, 17), (15, 11), (19, 7), (23, 7), (27, 11),
                (31, 12), (33, 15), (32, 19), (28, 16), (29, 22)], "#c76b79", "#834456")
        a.line([(15, 15), (19, 10), (23, 10)], "#ea98a0", 2)
        a.poly([(10, 20), (28, 20), (30, 22), (30, 25), (27, 27), (10, 27), (8, 25), (8, 22)],
               WHITE, "#ad7881")
        a.poly([(31, 15), (34, 14), (37, 16), (37, 19), (35, 22), (31, 21), (30, 18)],
               WHITE, "#ad7881")
    elif key == "beret":
        a.poly([(5, 20), (6, 15), (12, 11), (23, 10), (32, 13), (35, 16), (35, 20),
                (30, 24), (10, 25), (7, 23)], "#b994ce", "#67496f")
        a.line([(11, 13), (20, 12), (30, 14)], "#dfbce4")
        a.box(17, 8, 3, 3, "#73597d")
        a.box(22, 15, 2, 7, "#fce39f")
        a.box(20, 18, 6, 1, "#fce39f")
        a.line([(10, 24), (29, 23)], "#946ba4")
    elif key == "trail":
        a.poly([(10, 21), (12, 13), (17, 10), (25, 10), (29, 13), (31, 21),
                (36, 22), (36, 25), (30, 27), (9, 27), (4, 25), (4, 22)], "#b7bd83", "#5f694e")
        a.line([(14, 14), (18, 11), (25, 12)], "#e1d9a8")
        a.line([(12, 21), (30, 21)], "#6d8763", 2)
        a.poly([(25, 20), (27, 15), (31, 15), (30, 19)], "#8fb176", "#537b58")
        a.line([(25, 20), (28, 17)], "#e1edb2")
    elif key == "sailor":
        a.poly([(8, 19), (9, 14), (14, 10), (25, 10), (31, 14), (32, 19), (31, 24),
                (10, 24)], "#fff2d9", "#6b627d")
        a.poly([(7, 19), (32, 19), (34, 22), (30, 26), (11, 26), (6, 23)], "#6b85a7", "#4d516b")
        a.box(19, 13, 2, 6, "#deb070")
        a.box(17, 15, 6, 1, "#deb070")
        a.line([(17, 17), (19, 18), (22, 17)], "#be9270")
    elif key == "blossom":
        a.line([(6, 23), (12, 20), (19, 18), (29, 19), (34, 22)], "#618365", 2)
        for x, y in ((8, 21), (13, 18), (25, 17), (31, 20)):
            a.poly([(x, y), (x + 2, y - 4), (x + 5, y - 4), (x + 4, y - 1)], "#a1be80", "#618365")
        for x, y, fill in ((8, 21, "#ea9ba9"), (19, 17, "#e88f9b"), (29, 20, "#f7afaa")):
            a.poly([(x, y - 4), (x + 3, y - 4), (x + 4, y - 1), (x + 3, y + 2),
                    (x, y + 5), (x - 3, y + 2), (x - 4, y - 1), (x - 3, y - 4)], fill, "#b16b78")
            a.box(x - 2, y - 2, 1, 1, CREAM)
            a.box(x + 1, y, 1, 1, CREAM)
    return a.finish()


def _glasses(key):
    a = PixelArt(42, 17)
    center_y = 8
    for x in (11, 30):
        if key == "hearts":
            lens = [(-7, -4), (-2, -6), (0, -4), (3, -6), (7, -4), (7, 1), (0, 7), (-7, 1)]
            fill, edge = None, "#bd7491"
        elif key == "star":
            lens = [(0, -7), (3, -3), (8, -2), (5, 1), (6, 6), (0, 4), (-6, 6), (-5, 1), (-8, -2), (-3, -3)]
            fill, edge = None, "#5e94b3"
        elif key in {"sun", "tortoise"}:
            lens = [(-7, -5), (7, -5), (8, -4), (7, 4), (5, 6), (-5, 6), (-7, 4), (-8, -4)]
            fill, edge = ("#a670566e", "#514451") if key == "sun" else (None, "#ac745b")
        else:
            lens = [(-4, -6), (4, -6), (7, -3), (7, 3), (4, 6), (-4, 6), (-7, 3), (-7, -3)]
            fill, edge = None, "#a4a5bd"
        a.poly([(x + dx, center_y + dy) for dx, dy in lens], fill, edge)
        if key == "clear":
            a.box(x - 5, center_y - 4, 3, 1, WHITE)
        elif key == "tortoise":
            a.box(x - 4, center_y - 5, 3, 1, "#e3ba8e")
        elif key == "sun":
            a.line([(x - 4, center_y - 3), (x - 1, center_y - 4)], "#d4a7ae")
    a.line([(18, 8), (20, 7), (22, 7), (23, 8)], edge)
    a.line([(0, 6), (3, 7)], edge)
    a.line([(38, 7), (41, 6)], edge)
    return a.finish()


@lru_cache(maxsize=18)
def _accessory(slot, key):
    if slot == "hand":
        if key in STOCK:
            size = STOCK[key]
            art = QImage(str(ASSETS / "props" / key / "00.png"))
            return art.scaled(size, size, Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.FastTransformation)
        return _hand(key)
    if slot == "head":
        return _hat(key)
    return _glasses(key)


@lru_cache(maxsize=2)
def _idle_pet(pet):
    return QImage(str(ASSETS / "characters" / pet / "idle" / "00.png"))


class AccessoryPreview(QWidget):
    def __init__(self, drawer, pet_selector):
        super().__init__()
        self.drawer = drawer
        self.pet_selector = pet_selector
        self.setFixedSize(126, 126)

    def paintEvent(self, event):
        pet = self.pet_selector.currentData()
        if pet not in PETS:
            return
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#f7e6da"))
        p.translate(3, 3)
        p.scale(1.25, 1.25)
        p.drawImage(0, 0, _idle_pet(pet))
        self.drawer.paint(p, pet, "idle", REFERENCES[pet])


class PropsDrawer:
    def __init__(self, root, settings, save, on_change):
        self.settings = settings
        self.save = save
        self.on_change = on_change
        self.dialog = None
        self.pets = None

    def _selected(self, pet):
        choices = self.settings.get("props", {})
        selected = choices.get(pet, {}) if isinstance(choices, dict) else {}
        return selected if isinstance(selected, dict) else {}

    def has_hat(self, pet):
        return self._selected(pet).get("head") in CHOICES["head"]

    def _set(self, pet, slot, key):
        if not isinstance(self.settings.get("props"), dict):
            self.settings["props"] = {}
        selected = dict(self._selected(pet))
        if key:
            selected[slot] = key
        else:
            selected.pop(slot, None)
        self.settings["props"][pet] = selected
        self.save()
        self.on_change()

    def open(self, show, current_pet):
        pet = current_pet if current_pet in PETS else PETS[0]
        if self.dialog is not None:
            self.pets.setCurrentIndex(self.pets.findData(pet))
            self.dialog.show()
            self.dialog.raise_()
            self.dialog.activateWindow()
            return
        dialog = QDialog()
        self.dialog = dialog
        dialog.setWindowTitle("小道具抽屉")
        dialog.setModal(False)
        dialog.finished.connect(self._close)
        layout = QVBoxLayout(dialog)
        content = QHBoxLayout()
        layout.addLayout(content)
        form = QFormLayout()
        content.addLayout(form, 1)
        pets = QComboBox()
        self.pets = pets
        for pet_id in PETS:
            pets.addItem(NAMES[pet_id], pet_id)
        form.addRow("给谁戴", pets)
        pickers = {}
        for slot, label in SLOTS.items():
            combo = QComboBox()
            combo.addItem("不使用", "")
            for key, title in CHOICES[slot].items():
                combo.addItem(title, key)
            form.addRow(label, combo)
            pickers[slot] = combo
        preview = AccessoryPreview(self, pets)
        content.addWidget(preview)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("完成")
        buttons.rejected.connect(dialog.close)
        layout.addWidget(buttons)

        def refresh():
            selected = self._selected(pets.currentData())
            for slot, combo in pickers.items():
                with QSignalBlocker(combo):
                    combo.setCurrentIndex(max(0, combo.findData(selected.get(slot, ""))))
            preview.update()

        def changed(slot, combo):
            self._set(pets.currentData(), slot, combo.currentData())
            preview.update()

        pets.currentIndexChanged.connect(refresh)
        for slot, combo in pickers.items():
            combo.currentIndexChanged.connect(lambda _, slot=slot, combo=combo: changed(slot, combo))
        pets.setCurrentIndex(pets.findData(pet))
        refresh()
        show(dialog)

    def _close(self, _):
        self.dialog = None
        self.pets = None

    def paint(self, painter, pet, pose, anchors, listening=False):
        reference = REFERENCES.get(pet)
        if reference is None:
            return
        selected = self._selected(pet)
        for slot in SLOTS:
            key = selected.get(slot)
            if not isinstance(key, str) or key not in CHOICES[slot]:
                continue
            if (slot == "hand" and pose in HAND_BUSY) or (slot == "head" and listening):
                continue
            art = _accessory(slot, key)
            x, y = anchors.get(slot, reference[slot])
            x -= art.width() // 2
            if slot == "head":
                y -= art.height() - 4
            else:
                y -= art.height() // 2 + (slot == "face" and pet == PETS[0])
            painter.drawImage(QPoint(round(x), round(y)), art)
