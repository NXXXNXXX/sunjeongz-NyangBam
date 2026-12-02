"""Pixel headphone overlays for the two pets."""

from functools import lru_cache

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygon


# Outline, band, trim, shell, reflection.
PALETTES = {
    "studio": ("#292b45", "#4c5376", "#b5bbd4", "#687697", "#e3dfeb"),
    "heart": ("#66394f", "#ad657c", "#ffdddc", "#e69aaf", "#fff2de"),
    "mint": ("#365957", "#528a81", "#d5edcf", "#91cdb2", "#f4f7e8"),
    "silver": ("#424953", "#778491", "#eff4f8", "#b8c6d0", "#f4f7fa"),
    "wired": ("#55546c", "#d8dce5", "#fff6e7", "#f5f5ee", "#ffffff"),
    "cream": ("#654c53", "#ad8988", "#ffe6bd", "#ebc8a9", "#fff3dd"),
    "rainbow": ("#60456c", "#b383bb", "#f6bfb9", "#c894c5", "#fff1d8"),
}
HEADPHONE_NAMES = {
    "studio": "深蓝 · 录音室",
    "heart": "玫瑰粉 · 爱心",
    "mint": "薄荷绿 · 音符",
    "silver": "冷银 · 包耳式",
    "wired": "奶白 · 有线入耳",
    "cream": "焦糖奶油 · 软耳罩",
    "rainbow": "糖果紫 · 彩虹",
}
HEAD_REFERENCE = {"tonyangduck": (46, 34, 44), "urakbam": (48, 32, 45)}


def _cup(p, x, y, style, colors):
    edge, band, trim, shell, shine = colors
    p.setPen(Qt.PenStyle.NoPen)

    def polygon(points, fill):
        p.setBrush(fill)
        p.drawPolygon(QPolygon([QPoint(x + a, y + b) for a, b in points]))

    if style == "heart":
        polygon([(-4, -6), (-1, -6), (0, -5), (2, -6), (4, -6), (6, -4), (6, 0), (3, 4),
                 (0, 7), (-3, 4), (-6, 0), (-6, -4)], edge)
        polygon([(-4, -4), (-1, -4), (0, -3), (2, -4), (4, -4), (5, -2), (4, 0), (0, 5),
                 (-4, 1), (-5, -1), (-5, -3)], shell)
        p.fillRect(x - 3, y - 3, 2, 1, shine)
        p.fillRect(x - 4, y - 2, 1, 1, trim)
        return

    if style == "silver":
        polygon([(-3, -7), (3, -7), (6, -4), (6, 4), (3, 7), (-3, 7), (-6, 4), (-6, -4)], edge)
        polygon([(-3, -6), (3, -6), (5, -4), (5, 4), (3, 6), (-3, 6), (-5, 4), (-5, -4)], shell)
        p.fillRect(x - 2, y - 4, 4, 1, shine)
        p.fillRect(x - 1, y - 3, 2, 7, band)
        p.fillRect(x + 2, y - 1, 2, 3, trim)
        return
    if style == "cream":
        polygon([(-3, -6), (3, -6), (6, -3), (6, 3), (3, 6), (-3, 6), (-6, 3), (-6, -3)], edge)
        polygon([(-3, -5), (3, -5), (5, -3), (5, 3), (3, 5), (-3, 5), (-5, 3), (-5, -3)], shell)
        p.fillRect(x - 3, y - 3, 6, 1, trim)
        p.fillRect(x - 3, y + 3, 6, 1, band)
        p.fillRect(x - 1, y - 1, 2, 2, shine)
        return

    polygon([(-3, -6), (3, -6), (5, -4), (5, 4), (3, 6), (-3, 6), (-5, 4), (-5, -4)], edge)
    polygon([(-3, -4), (3, -4), (4, -3), (4, 3), (2, 4), (-2, 4), (-4, 3), (-4, -3)], shell)
    p.fillRect(x - 2, y - 4, 4, 1, trim)
    if style == "mint":
        p.fillRect(x, y - 2, 1, 6, edge)
        p.fillRect(x - 2, y + 2, 3, 2, edge)
        p.fillRect(x + 1, y - 2, 2, 1, edge)
    elif style == "rainbow":
        tiles = ("#f9b5bc", "#ffdbab", "#bae5bd", "#a8dcdf", "#dcc4f5")
        for row, fill in enumerate(tiles):
            p.fillRect(x - 3, y - 2 + row, 6, 1, QColor(fill))
    else:
        p.fillRect(x - 2, y - 2, 4, 5, band)
        p.fillRect(x - 1, y - 1, 2, 2, shine)


def _earbuds(p, cx, cy, reach, colors):
    edge, band, trim, shell, _ = colors
    for sign in (-1, 1):
        ear_x = cx + sign * reach
        points = [
            (ear_x, cy + 3), (ear_x, cy + 10), (ear_x - sign * 3, cy + 10),
            (ear_x - sign * 3, cy + 15), (cx + sign * 10, cy + 21),
            (cx + sign * 4, cy + 21), (cx, cy + 25),
        ]
        path = QPolygon([QPoint(*point) for point in points])
        p.setPen(QPen(edge, 2))
        p.drawPolyline(path)
        p.setPen(QPen(band, 1))
        p.drawPolyline(path)
        p.fillRect(ear_x - 3, cy, 7, 6, edge)
        p.fillRect(ear_x - 2, cy + 1, 5, 4, shell)
        p.fillRect(ear_x - 1, cy + 1, 3, 2, trim)
        p.fillRect(ear_x - 1, cy + 5, 3, 3, edge)
        p.fillRect(ear_x, cy + 5, 1, 2, band)
    p.fillRect(cx - 1, cy + 25, 3, 6, edge)
    p.fillRect(cx, cy + 25, 1, 5, trim)


@lru_cache(maxsize=8)
def _headset(pet, style):
    cx, _, cy = HEAD_REFERENCE[pet]
    bunny = pet == "tonyangduck"
    colors = tuple(map(QColor, PALETTES[style]))
    edge, band, trim, _, _ = colors
    sprite = QImage(96, 96, QImage.Format.Format_ARGB32_Premultiplied)
    sprite.fill(Qt.GlobalColor.transparent)
    p = QPainter(sprite)
    top = 30 if bunny else 27
    reach = 26 if bunny else 27
    if style == "wired":
        _earbuds(p, cx, cy, reach, colors)
        p.end()
        return sprite
    # Put the band just below the ears or antlers, with a stepped profile.
    points = [
        (-reach, cy - 4), (-reach, top + 7), (-reach + 4, top + 7),
        (-reach + 4, top + 4), (-reach + 10, top + 4), (-reach + 10, top + 1),
        (-10, top + 1), (-10, top), (10, top), (10, top + 1),
        (reach - 10, top + 1), (reach - 10, top + 4), (reach - 4, top + 4),
        (reach - 4, top + 7), (reach, top + 7), (reach, cy - 4),
    ]
    path = QPolygon([QPoint(cx + x, y) for x, y in points])
    for color, width in ((edge, 5 if style == "silver" else 3), (band, 2 if style == "silver" else 1)):
        pen = QPen(color, width)
        pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        p.setPen(pen)
        p.drawPolyline(path)
    p.fillRect(cx - 8, top, 17, 1, trim)
    _cup(p, cx - reach, cy + 1, style, colors)
    _cup(p, cx + reach, cy + 1, style, colors)
    p.end()
    return sprite


def draw_headphones(painter, pet, anchors, style):
    """Draw the selected 96-pixel overlay relative to this frame's head."""
    if not style or style not in PALETTES or pet not in HEAD_REFERENCE:
        return
    cx, hy, fy = HEAD_REFERENCE[pet]
    head = anchors.get("head", (cx, hy))
    face = anchors.get("face", (head[0], fy + head[1] - hy))
    x = round(head[0] - cx)
    y = round((head[1] - hy + face[1] - fy) / 2)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
    painter.drawImage(QPoint(x, y), _headset(pet, style))
    painter.restore()
