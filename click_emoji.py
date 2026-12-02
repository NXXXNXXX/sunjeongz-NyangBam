"""Color emoji that appear briefly above a pet after a click."""

import math
from functools import lru_cache

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget


EMOJI_KEYS = frozenset({
    "smile", "blush", "wink", "heart", "spark", "star", "puff", "swirl", "laugh",
    "flower", "note", "sweat", "grin", "calm", "sleepy", "cool", "shock",
    "dizzy", "kiss", "blown_kiss", "hearts", "duck", "tea", "sun", "leaf", "paw",
    "question", "party", "guitar", "moon",
})
FACE_KEYS = frozenset({
    "smile", "blush", "wink", "puff", "laugh", "grin", "calm", "sleepy", "cool",
    "shock", "dizzy", "blown_kiss",
})
DURATION = 0.92
PAPER = "#fff4db"
BROWN = "#613e53"
FACE_COLORS = {
    "blush": ("#ffe2ba", "#f7a7a6", "#ac6979"),
    "puff": ("#ffd7aa", "#f48582", "#9e5159"),
    "grin": ("#fff0ad", "#edb365", "#9b6852"),
    "calm": ("#e2efb8", "#abd7b0", "#63866d"),
    "sleepy": ("#ebe0f2", "#c4afd9", "#7f668f"),
    "shock": ("#fff5bd", "#f8c676", "#ac7960"),
    "dizzy": ("#e4daf9", "#b2a0da", "#756897"),
    "blown_kiss": ("#ffe5c1", "#f0a3ae", "#a35e78"),
}
HEART_COLORS = ("#ffb2ba", "#e77593", "#a45271")


def _ink(color, width=1.6):
    return QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin)


def _line(p, points, color=BROWN, width=1.6):
    p.setPen(_ink(color, width))
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))


def _ellipse(p, rect, fill):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(fill))
    p.drawEllipse(QRectF(*rect))


def _shape(p, path, light, dark, outline):
    gradient = QLinearGradient(0, 5, 0, 29)
    gradient.setColorAt(0, QColor(light))
    gradient.setColorAt(1, QColor(dark))
    p.setBrush(gradient)
    p.setPen(_ink(outline, 1.45))
    p.drawPath(path)


def _path(points):
    path = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def _heart(p, colors=HEART_COLORS):
    sign = QPainterPath(QPointF(16, 27))
    sign.cubicTo(14, 24, 4, 19, 4, 12)
    sign.cubicTo(4, 4, 13, 3, 16, 10)
    sign.cubicTo(19, 3, 28, 4, 28, 12)
    sign.cubicTo(28, 19, 18, 24, 16, 27)
    _shape(p, sign, *colors)
    _line(p, [(7.6, 11.7), (8.8, 9.8), (10.6, 9.4)], "#ffe1cf", 1.4)


def _small_heart(p, x, y, scale, colors=HEART_COLORS):
    p.save()
    p.translate(x, y)
    p.scale(scale, scale)
    _heart(p, colors)
    p.restore()


def _wide_smile(p, teeth=False):
    mouth = QPainterPath(QPointF(10.6, 18))
    mouth.cubicTo(12.5, 16.8, 19.5, 16.8, 21.4, 18)
    mouth.cubicTo(21, 24.7, 11, 24.8, 10.6, 18)
    _shape(p, mouth, "#694557", "#52364b", "#563347")
    if teeth:
        _line(p, [(12, 18.5), (20, 18.5)], PAPER, 2.1)
        _line(p, [(16, 18.2), (16, 19.7)], "#d7ab9c", 0.65)
    else:
        _ellipse(p, (13.4, 20.3, 5.2, 2.4), "#ed9d9e")
        _line(p, [(13, 18), (19, 18)], PAPER, 1.3)


def _face_detail(p, key):
    if key == "cool":
        for x in (7, 17):
            lens = _path([(x, 11.5), (x + 9, 11.5), (x + 8, 17), (x + 6.5, 18), (x + 2, 18), (x + 0.5, 16.8)])
            _shape(p, lens, "#5e5775", "#3c344e", "#5e4258")
            _line(p, [(x + 2, 13), (x + 4.2, 13)], "#aab3cf", 1)
        _line(p, [(15.5, 13), (17.3, 13)], "#5e4258")
        _line(p, [(13.3, 21), (16.7, 22.2), (19.8, 20.5)])
        return True
    if key in {"sleepy", "calm"}:
        for x in (11.2, 20.8):
            _line(p, [(x - 2.6, 14), (x, 15.5), (x + 2.6, 14)], BROWN, 1.45)
        if key == "sleepy":
            _ellipse(p, (14, 18.1, 4, 4.1), "#71556f")
            _ellipse(p, (25, 6, 3.2, 3.2), "#faf3d9")
        else:
            _line(p, [(13.2, 18.9), (16, 20.2), (18.8, 18.9)], "#55705d", 1.3)
        return True
    if key == "shock":
        for x in (10.8, 21.2):
            _ellipse(p, (x - 2.1, 11.2, 4.2, 5.2), PAPER)
            _ellipse(p, (x - 1.1, 12.6, 2.2, 3.6), BROWN)
        _ellipse(p, (13.4, 17.9, 5.2, 6), BROWN)
        _ellipse(p, (14.6, 21.2, 2.8, 1.7), "#eb9a99")
        return True
    if key == "dizzy":
        for x in (11.1, 20.9):
            _line(p, [(x - 1.9, 12.8), (x + 1.9, 16.6)], "#5f4d85")
            _line(p, [(x + 1.9, 12.8), (x - 1.9, 16.6)], "#5f4d85")
        _line(p, [(12.5, 20), (14.4, 18.6), (17, 20.8), (19.6, 19.3)], "#6b4f87", 1.5)
        return True
    if key == "blown_kiss":
        _ellipse(p, (10, 12.4, 2.5, 4), BROWN)
        _line(p, [(18, 15), (20.3, 13.6), (22.2, 15)])
        _line(p, [(13.5, 19), (16.4, 18.2), (17.9, 19.5), (16.4, 20.2), (17.3, 21.5)], "#a94e72", 1.55)
        _small_heart(p, 18.9, 0.4, 0.41)
        return True
    return False


def _face(p, key):
    circle = QPainterPath()
    circle.addEllipse(QRectF(4, 4, 24, 24))
    _shape(p, circle, *FACE_COLORS.get(key, ("#ffe19d", "#f5a878", "#9f615a")))
    _ellipse(p, (8, 7, 5, 2), "#fff2ce")
    _ellipse(p, (7, 17, 5, 3), "#ef8c93")
    _ellipse(p, (20, 17, 5, 3), "#ef8c93")
    if _face_detail(p, key):
        return
    if key == "puff":
        for x in (11, 21):
            _ellipse(p, (x - 1.3, 14.9, 2.6, 2.8), BROWN)
        _line(p, [(8, 12), (12.7, 14.1)])
        _line(p, [(19.3, 14.1), (24, 12)])
        _line(p, [(13.4, 21), (16, 19.4), (18.7, 21)])
        return
    closed = key in {"laugh", "blush"}
    for x in (11.5, 20.5):
        if closed or (key == "wink" and x > 16):
            _line(p, [(x - 2.3, 15), (x, 13.3), (x + 2.3, 15)])
        else:
            _ellipse(p, (x - 1.2, 12.5, 2.4, 3.7), BROWN)
    if key in {"laugh", "grin"}:
        _wide_smile(p, teeth=key == "grin")
    else:
        p.setPen(_ink(BROWN))
        p.setBrush(Qt.BrushStyle.NoBrush)
        smile = QPainterPath(QPointF(13, 18.5))
        smile.quadTo(16, 22.5, 19.4, 18.5)
        p.drawPath(smile)


def _symbol(p, key):
    if key == "heart":
        _heart(p)
    elif key == "hearts":
        _small_heart(p, 12, 0, 0.57, ("#ffe2b1", "#f5a994", "#b57973"))
        _small_heart(p, 0, 6, 0.78)
    elif key in {"spark", "star"}:
        points = []
        arms = 4 if key == "spark" else 5
        for i in range(arms * 2):
            angle = math.pi * i / arms - math.pi / 2
            inner = 5.0 if key == "spark" else 6.4
            radius = 12.6 if i % 2 == 0 else inner
            points.append((16 + math.cos(angle) * radius, 16 + math.sin(angle) * radius))
        _shape(p, _path(points), "#fff1ad", "#f6bb69", "#ab754e")
        _ellipse(p, (13, 12, 4, 5), "#fff2c0")
    elif key == "sweat":
        drop = QPainterPath(QPointF(16, 3))
        drop.cubicTo(13, 9, 7.5, 14, 7.5, 19)
        drop.cubicTo(7.5, 30, 24.5, 30, 24.5, 19)
        drop.cubicTo(24.5, 14, 19, 9, 16, 3)
        _shape(p, drop, "#c3eeeb", "#7abecd", "#5483a8")
        _line(p, [(13.5, 13), (11.9, 15.6), (11.4, 18.2)], "#f0fcf1", 2.2)
    elif key == "swirl":
        circle = QPainterPath()
        circle.addEllipse(QRectF(4.3, 4.3, 23.4, 23.4))
        _shape(p, circle, "#d7d4f9", "#a5b7dd", "#6c6491")
        spiral = []
        for i in range(23):
            angle = i * 0.44
            radius = 8.7 - i * 0.34
            spiral.append((16 + math.cos(angle) * radius, 16 + math.sin(angle) * radius))
        _line(p, spiral, "#6b5c9b", 2)
        _ellipse(p, (9, 9, 3.2, 1.4), "#f0e4fa")
    elif key == "flower":
        for i in range(5):
            angle = i * math.tau / 5 - math.pi / 2
            x, y = 16 + 7 * math.cos(angle), 16 + 7 * math.sin(angle)
            petal = QPainterPath()
            petal.addEllipse(QRectF(x - 5.2, y - 5.2, 10.4, 10.4))
            _shape(p, petal, "#ffdae0", "#eb92aa", "#a56085")
        middle = QPainterPath()
        middle.addEllipse(QRectF(11.4, 11.4, 9.2, 9.2))
        _shape(p, middle, "#fff6be", "#facb7d", "#b57d5a")
        _ellipse(p, (14, 13.1, 3, 1.7), "#fff9d3")
    elif key == "note":
        note = QPainterPath(QPointF(9, 27))
        note.cubicTo(2.4, 27, 5.2, 18, 13, 20)
        note.lineTo(13, 7)
        note.quadTo(14.8, 3.5, 17.3, 5)
        note.quadTo(19.2, 8, 24, 9)
        note.quadTo(28, 10, 26, 15)
        note.quadTo(23, 13, 18.5, 12)
        note.lineTo(18.5, 20.6)
        note.cubicTo(18.5, 25.5, 13, 27, 9, 27)
        _shape(p, note, "#d7b6f0", "#a57dc9", "#725591")
        _line(p, [(9.6, 22.2), (12.7, 21.7)], "#f3dbf8", 1.45)
    elif key == "kiss":
        lips = QPainterPath(QPointF(3.4, 17.2))
        lips.cubicTo(9.6, 14.8, 9.8, 8.5, 15.7, 12)
        lips.cubicTo(20.7, 8.1, 23, 14.7, 28.6, 17.2)
        lips.cubicTo(20.1, 27, 12.2, 27, 3.4, 17.2)
        _shape(p, lips, "#ffbac9", "#e07597", "#a84f72")
        crease = QPainterPath(QPointF(6, 17.7))
        crease.quadTo(11.1, 18.3, 16, 16.6)
        crease.quadTo(21.5, 18.2, 26, 17.7)
        p.setPen(_ink("#a05172", 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(crease)
        _line(p, [(13, 21), (18.2, 21)], "#ffd3cf", 1.2)
    elif key == "duck":
        duck = QPainterPath(QPointF(26.7, 19.4))
        duck.cubicTo(26.8, 25.5, 20.2, 28, 13.9, 27.5)
        duck.cubicTo(5, 27.1, 4.1, 22.3, 5.2, 18.4)
        duck.quadTo(7.7, 19.1, 11.2, 16.7)
        duck.cubicTo(8.7, 9.7, 14.1, 4.2, 20.3, 5.7)
        duck.cubicTo(26.3, 6.9, 27.2, 12.1, 25.8, 15.4)
        duck.closeSubpath()
        _shape(p, duck, "#fff3a2", "#f7bd65", "#a97242")
        _shape(p, _path([(24.8, 12), (29, 12.7), (29.7, 14.4), (27.8, 16), (23.7, 15.5)]),
               "#ffc47a", "#f68a65", "#ae6e54")
        _ellipse(p, (20.5, 9.6, 2.8, 3.1), BROWN)
        _ellipse(p, (18.5, 13.3, 3.6, 2.5), "#ed9a8c")
        _line(p, [(9, 21.1), (12.7, 22.8), (17.3, 21.3)], "#ce8d50", 1.2)
    elif key == "tea":
        _line(p, [(19, 10.2), (21, 4.1), (25, 4.1)], "#95638b", 2.7)
        _line(p, [(19.5, 9.8), (21.1, 4.5), (25, 4.5)], "#eeb0c8", 1.2)
        _shape(p, _path([(7.3, 10.2), (25, 10.2), (22.3, 27.5), (10, 27.5)]),
               "#f9d5a5", "#ce9373", "#936151")
        _shape(p, _path([(7.2, 8.8), (24.8, 8.8), (26.1, 10.9), (24.8, 12.8), (7.2, 12.8), (5.8, 10.9)]),
               "#fff1d7", "#edc99a", "#a97664")
        for x, y in ((11, 21.8), (15.2, 23.7), (19.4, 21.8)):
            _ellipse(p, (x, y, 3.1, 3.1), "#775266")
        _line(p, [(11, 15), (11.5, 19)], "#fff0d1", 1.5)
    elif key == "sun":
        for index in range(8):
            angle = index * math.pi / 4
            x, y = math.cos(angle), math.sin(angle)
            _line(p, [(16 + x * 11.3, 16 + y * 11.3), (16 + x * 14.6, 16 + y * 14.6)], "#d99558", 2.25)
        center = QPainterPath()
        center.addEllipse(QRectF(7.1, 7.1, 17.8, 17.8))
        _shape(p, center, "#fff1a6", "#f8bc68", "#be7f56")
        _ellipse(p, (11, 10.5, 5.5, 2.2), "#fff8d4")
    elif key == "leaf":
        shape = QPainterPath(QPointF(5.2, 25.6))
        shape.cubicTo(1.8, 10.1, 17.5, 5.1, 28.2, 4.5)
        shape.cubicTo(24.3, 15.1, 27.4, 27.5, 5.2, 25.6)
        _shape(p, shape, "#d6e6a7", "#8eb88d", "#64876b")
        _line(p, [(5.4, 27.7), (11, 21.5), (17.7, 15.9), (23.8, 9)], "#57866c", 1.7)
        _line(p, [(14, 19.3), (12.3, 14.1)], "#779b72", 1.1)
        _line(p, [(18.4, 15.7), (22.1, 16.9)], "#eff2ba", 1.1)
    elif key == "paw":
        pad = QPainterPath(QPointF(7.5, 23.3))
        pad.cubicTo(7.5, 19.2, 12.6, 15.2, 16, 15.2)
        pad.cubicTo(19.4, 15.2, 24.5, 19.2, 24.5, 23.3)
        pad.cubicTo(24.5, 28.6, 19, 26.8, 16, 25.7)
        pad.cubicTo(13, 26.8, 7.5, 28.6, 7.5, 23.3)
        _shape(p, pad, "#fcd1e1", "#db91b4", "#995f83")
        for x, y in ((4, 11), (9.6, 5.1), (17, 5.1), (22.8, 11)):
            toe = QPainterPath()
            toe.addEllipse(QRectF(x, y, 5.3, 6.6))
            _shape(p, toe, "#f6c3d9", "#e296b4", "#995f83")
        _ellipse(p, (12.1, 20.1, 3.4, 2.1), "#ffe5dc")
    elif key == "question":
        mark = QPainterPath(QPointF(10, 10.6))
        mark.cubicTo(10, 3.5, 23.6, 3.8, 23.6, 11)
        mark.cubicTo(23.6, 15.4, 16.2, 14.8, 16.2, 20)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(_ink("#705587", 5.5))
        p.drawPath(mark)
        p.setPen(_ink("#d3a9df", 2.6))
        p.drawPath(mark)
        dot = QPainterPath()
        dot.addEllipse(QRectF(13.8, 24.1, 4.9, 4.9))
        _shape(p, dot, "#e6c9f2", "#c395da", "#705587")
    elif key == "party":
        cone = QPainterPath(QPointF(4.5, 27.7))
        cone.lineTo(10.6, 10.1)
        cone.quadTo(16.7, 11.2, 22.3, 21.4)
        cone.closeSubpath()
        _shape(p, cone, "#ffeab3", "#f0b977", "#a77364")
        _line(p, [(8.4, 23), (13.8, 24.4)], "#d283a0", 1.8)
        _line(p, [(9.7, 19), (18.4, 22.6)], "#c185b4", 1.8)
        _line(p, [(11.3, 10.7), (17, 13.8), (20.8, 19.5)], "#715784", 2.1)
        _line(p, [(18, 10), (19.6, 5.6), (17.8, 3.7)], "#9bb594", 2)
        _line(p, [(22.3, 14), (25.9, 10), (28.4, 10.6)], "#c97c9c", 2)
        _ellipse(p, (11.2, 6.1, 2.4, 2.4), "#c195c6")
        _ellipse(p, (24.7, 15.4, 3.2, 3.2), "#ebbd70")
    elif key == "guitar":
        body = _path([(4.6, 21.5), (7.5, 16.4), (12.2, 15.7), (16, 18.5), (18.3, 23),
                      (16.2, 27.4), (11, 29), (6.4, 27.8), (3.8, 25)])
        _shape(p, body, "#f7b8bd", "#cf7d93", "#905772")
        neck = _path([(11.1, 21.2), (22, 8.7), (21.8, 6.4), (26.2, 3.6), (29, 6.4),
                      (26.1, 10.2), (24.2, 10.7), (13.3, 23.3)])
        _shape(p, neck, "#f6d8a8", "#ca976e", "#976456")
        _line(p, [(10, 24.4), (25.9, 7.4)], "#fff0ce", 0.9)
        _line(p, [(8.2, 22.4), (11.6, 25.6)], "#ac637d", 1.55)
    elif key == "moon":
        moon = QPainterPath(QPointF(22.2, 4.5))
        moon.cubicTo(13.8, 1.6, 5.7, 7.4, 4.9, 15.5)
        moon.cubicTo(4.8, 24.7, 12.2, 29.2, 19.1, 27.3)
        moon.cubicTo(24.1, 26, 27.4, 22, 28.2, 17.2)
        moon.cubicTo(24.4, 19.8, 18.5, 18.7, 16.5, 14.7)
        moon.cubicTo(14.6, 10.8, 17.8, 6.2, 22.2, 4.5)
        _shape(p, moon, "#fff0c3", "#ebbe8b", "#b18275")
        _line(p, [(8.6, 13.7), (10, 10.8), (11.9, 8.9)], "#fff2d9", 1.5)


@lru_cache(maxsize=len(EMOJI_KEYS))
def _emoji(key):
    image = QImage(64, 64, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.scale(2, 2)
    if key in FACE_KEYS:
        _face(p, key)
    else:
        _symbol(p, key)
    p.end()
    return image


class EmojiPop(QWidget):
    """Click-through reaction overlay, positioned without covering the pet."""

    def __init__(self, cottage, pet):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                 | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.WindowStaysOnTopHint
                 | Qt.WindowType.WindowTransparentForInput)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.cottage, self.pet = cottage, pet
        self.key = ""
        self.started = self.age = 0.0
        self.icon_size = 26

    def play(self, key, now):
        self.key = key if key in EMOJI_KEYS else "smile"
        self.started = now
        self.advance(now)

    def advance(self, now):
        if not self.key:
            return
        pet_window = self.cottage.windows[self.pet]
        self.age = max(0, now - self.started)
        if self.age >= DURATION or not pet_window.isVisible():
            self.dismiss()
            return
        zoom = self.cottage.zoom
        self.icon_size = min(44, max(18, round(23 * zoom)))
        side = self.icon_size + 6
        if (self.width(), self.height()) != (side, side):
            self.resize(side, side)
        target = self._position(pet_window, zoom, side)
        if target is None:
            self.dismiss()
            return
        self.move(target)
        if not self.isVisible():
            self.show()
        self.update()

    def dismiss(self):
        self.key = ""
        self.hide()

    def _position(self, window, zoom, side):
        area = self.cottage.area(window.geometry().center()).adjusted(2, 2, -2, -2)
        if area.width() < side or area.height() < side:
            return None
        anchors = self.cottage.sprites.anchors(self.pet, window.pose, window.index)
        hx, hy = anchors.get("head", (48, 33))
        hx = 96 - hx if window.flipped else hx
        rise = round(self.icon_size * 0.23 * min(self.age / DURATION, 1))
        x = max(area.left(), min(window.x() + round(hx * zoom) - side // 2, area.right() - side + 1))
        y = window.y() - side - 4
        occupied = [pet.geometry() for pet in self.cottage.windows.values() if pet.isVisible()]
        if y - round(self.icon_size * 0.23) >= area.top():
            above = QRect(x, y - rise, side, side)
            if not any(above.intersects(rect) for rect in occupied):
                return above.topLeft()
        y = max(area.top(), min(window.y() + round(hy * zoom) - side // 2 - rise,
                                area.bottom() - side + 1))
        near = (
            QRect(window.geometry().right() + 4, y, side, side),
            QRect(window.x() - side - 3, y, side, side),
            QRect(x, window.geometry().bottom() + 4, side, side),
        )
        for candidate in near:
            if area.contains(candidate) and not any(candidate.intersects(rect) for rect in occupied):
                return candidate.topLeft()
        return None

    def paintEvent(self, event):
        if not self.key:
            return
        pop = min(1, self.age / 0.21)
        scale = 0.55 + 0.45 * (1 - (1 - pop) ** 3) + 0.15 * math.sin(pop * math.pi)
        fade = min(1, (DURATION - self.age) / 0.26)
        size = scale * self.icon_size
        left = (self.width() - size) / 2
        p = QPainter(self)
        p.setOpacity(max(0, fade))
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawImage(QRectF(left, left, size, size), _emoji(self.key))
