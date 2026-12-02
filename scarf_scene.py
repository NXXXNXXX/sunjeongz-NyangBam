"""A six-second shared-scarf scene built from the two live paper dolls."""

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

from pet_assets import PETS


FRAMES = 60
SEAM = QColor("#a46460")
THREAD_LIGHT = QColor(255, 231, 201, 87)
THREAD_DARK = QColor(125, 65, 68, 45)


def _ease(progress):
    t = min(1, max(0, progress))
    return t * t * (3 - 2 * t)


def _blend(a, b, progress):
    return a + (b - a) * progress


def _pen(color, width=1):
    return QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin)


def _fabric(painter, path, light, middle, dark, *, weave=True):
    bounds = path.boundingRect()
    dye = QLinearGradient(0, bounds.top(), 0, bounds.bottom())
    dye.setColorAt(0, QColor(light))
    dye.setColorAt(0.55, QColor(middle))
    dye.setColorAt(1, QColor(dark))
    painter.setPen(_pen(SEAM, 0.95))
    painter.setBrush(dye)
    painter.drawPath(path)
    if not weave:
        return
    painter.save()
    painter.setClipPath(path, Qt.ClipOperation.IntersectClip)
    bright, low = [], []
    top = math.floor(bounds.top()) + 2
    left = math.floor(bounds.left()) + 2
    for y in range(top, math.ceil(bounds.bottom()), 2):
        for x in range(left + ((y - top) % 4), math.ceil(bounds.right()), 4):
            drift = (((x * 5 + y * 3) % 7) - 3) * 0.21
            bright.append(QPointF(x + drift, y))
            low.append(QPointF(x + drift + 0.75, y + 0.65))
    painter.setPen(_pen(THREAD_LIGHT, 0.71))
    painter.drawPoints(QPolygonF(bright))
    painter.setPen(_pen(THREAD_DARK, 0.71))
    painter.drawPoints(QPolygonF(low))
    painter.restore()


def _rear_collar(painter, center, neck, width):
    rim = QPainterPath(QPointF(center - width, neck + 4))
    rim.cubicTo(center - width - 2, neck - 4, center - width * 0.47, neck - 7, center, neck - 5)
    rim.cubicTo(center + width * 0.52, neck - 8, center + width + 2, neck - 3, center + width, neck + 5)
    rim.cubicTo(center + width * 0.63, neck + 8, center - width * 0.60, neck + 8, center - width, neck + 4)
    _fabric(painter, rim, "#e6a492", "#cb887a", "#ab6a66", weave=False)


def _right_tail(painter, x, y, sway):
    landing = x + 20 + sway
    bottom = min(88, y + 24)
    tail = QPainterPath(QPointF(x + 11, y + 1))
    tail.cubicTo(x + 19, y - 1, x + 22, y + 5, landing + 5, bottom - 1)
    tail.quadTo(landing + 1.3, bottom + 2, landing - 5.2, bottom)
    tail.cubicTo(landing - 7.4, bottom - 6, x + 14, y + 7, x + 11, y + 1)
    for i in range(6):
        end_x = landing - 4.7 + i * 1.67
        painter.setPen(_pen(QColor("#ab6a64"), 1.3))
        painter.drawLine(QPointF(end_x, bottom - 1),
                         QPointF(end_x + 0.7 + sway * 0.12, bottom + 2.1 + ((i + 1) % 3) * 0.48))
        painter.setPen(_pen(QColor("#de9f8c"), 0.67))
        painter.drawLine(QPointF(end_x, bottom - 0.4),
                         QPointF(end_x + 0.65, bottom + 1.82 + ((i + 1) % 3) * 0.48))
    _fabric(painter, tail, "#eeb09d", "#d99385", "#bd7b72")
    fold = QPainterPath(QPointF(x + 15.9, y + 4))
    fold.quadTo(x + 18.7, y + 13, landing + 0.4, bottom - 4)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(_pen(QColor(255, 218, 190, 143), 0.78))
    painter.drawPath(fold)


def _front(painter, lx, ly, rx, ry, gathered, sway):
    # During the wrap the left-hand end travels outward before settling around the second neck.
    free_x = _blend(rx - 22, lx, gathered)
    free_y = _blend(ry + 12, ly, gathered)
    left_edge = _blend(4, 17.5, gathered)
    inner = _blend(4, 16, gathered)
    right_edge = 18.2
    mid_x = _blend(free_x + 7, (lx + rx) / 2, gathered)
    trough = _blend(ry + 8, max(ly, ry) + 11.5 + sway * 0.29, gathered)
    scarf = QPainterPath(QPointF(free_x - left_edge, free_y - 2))
    scarf.quadTo(free_x - left_edge * 0.66, free_y - 4, free_x - left_edge * 0.45, free_y - 0.2)
    scarf.cubicTo(free_x - 5, free_y + 2.4, free_x + inner * 0.65, free_y - 0.8, free_x + inner, free_y + 2.2)
    scarf.cubicTo(free_x + inner + 5, free_y + 5.6, mid_x - 7, trough, mid_x, trough)
    scarf.cubicTo(mid_x + 9, trough + 0.3, rx - 23, ry + 4.8, rx - 16.2, ry + 1.2)
    scarf.cubicTo(rx - 8, ry - 0.1, rx + 6, ry + 0.3, rx + right_edge - 1, ry - 3)
    scarf.quadTo(rx + right_edge + 3.3, ry - 0.3, rx + right_edge - 0.6, ry + 4.4)
    scarf.cubicTo(rx + 8.5, ry + 10.1, rx - 8.5, ry + 8.5, rx - 15.5, ry + 7.4)
    scarf.cubicTo(rx - 24, ry + 14.8, mid_x + 8, trough + 8.4, mid_x, trough + 8)
    scarf.cubicTo(mid_x - 9, trough + 9, free_x + inner + 4, free_y + 12.5, free_x + inner - 0.4, free_y + 8.1)
    scarf.cubicTo(free_x + inner * 0.41, free_y + 10.1, free_x - left_edge * 0.55, free_y + 8.8,
                  free_x - left_edge + 0.8, free_y + 4.7)
    scarf.quadTo(free_x - left_edge - 3.4, free_y + 1.4, free_x - left_edge, free_y - 2)
    _fabric(painter, scarf, "#f4b8a5", "#dda092", "#c58075")
    edge = QPainterPath(QPointF(free_x - left_edge + 2.7, free_y + 3.6))
    edge.cubicTo(free_x - 5, free_y + 6.7, free_x + inner * 0.54, free_y + 5.6, free_x + inner, free_y + 5.7)
    edge.cubicTo(free_x + inner + 4, free_y + 7.5, mid_x - 6, trough + 5, mid_x, trough + 4.7)
    edge.cubicTo(mid_x + 9.3, trough + 4.1, rx - 24, ry + 9.4, rx - 15.9, ry + 5.1)
    edge.cubicTo(rx - 4.7, ry + 4.4, rx + 8.4, ry + 5.3, rx + right_edge - 2.8, ry + 0.8)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(_pen(QColor(255, 213, 188, 123), 1))
    painter.drawPath(edge)
    fold = QPainterPath(QPointF(rx + 10.9, ry + 2.9))
    fold.quadTo(rx + 14.8, ry + 5.6, rx + 18, ry + 2.4)
    painter.setPen(_pen(QColor("#bc796e"), 0.85))
    painter.drawPath(fold)


def draw_scarf_scene(painter, sprite_frame, draw_pet):
    """Draw a 160 × 96 scene. Call draw_pet(painter, pet, pose, frame, x, y) for the two bases."""
    frame = min(FRAMES - 1, max(0, int(sprite_frame)))
    closer = _ease(frame / 13) * (1 - _ease((frame - 50) / 9))
    gathered = _ease((frame - 7) / 17) * (1 - _ease((frame - 48) / 9))
    opacity = _ease(frame / 5) * (1 - _ease((frame - 53) / 6))
    swing = math.sin(frame * 0.44) * _blend(1.55, 0.55, gathered)
    bunny_x = round(_blend(0, 7, closer))
    deer_x = round(_blend(64, 59, closer))
    bunny_y = round(2.35 * closer + 0.62 * math.sin(frame * 0.31))
    deer_y = round(-1.15 * closer + 0.66 * math.sin(frame * 0.31 + 0.7))
    lx, ly = bunny_x + 46, bunny_y + 60.6
    rx, ry = deer_x + 48, deer_y + 59.6

    if 15 <= frame < 23 or 47 <= frame < 51:
        bunny_pose, deer_pose = "expr_shy", "expr_joy"
    elif 24 <= frame <= 44:
        bunny_pose = "blink" if 29 <= frame <= 32 else "expr_joy"
        deer_pose = "blink" if 39 <= frame <= 42 else "idle"
    elif 9 <= frame < 15:
        bunny_pose, deer_pose = "expr_think", "idle"
    else:
        bunny_pose = deer_pose = "idle"

    if opacity > 0.01:
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        _rear_collar(painter, rx, ry, 18)
        if gathered > 0.62:
            _rear_collar(painter, lx, ly, _blend(13, 17, gathered))
        painter.restore()

    seam = frame in (0, FRAMES - 1)
    draw_pet(painter, PETS[0], bunny_pose, 0 if seam else frame // 2, bunny_x, bunny_y)
    draw_pet(painter, PETS[1], deer_pose, 0 if seam else frame // 2 + 1, deer_x, deer_y)

    if opacity > 0.01:
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        _right_tail(painter, rx, ry, swing)
        _front(painter, lx, ly, rx, ry, gathered, swing)
        painter.restore()
