import math
import time

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygon
from PySide6.QtWidgets import QApplication, QWidget

from companion_art import draw_headphones
from pet_assets import PETS, SCENE_SIZE
from scarf_scene import draw_scarf_scene


PAIR_SCENE_RENDERERS = {"shared_scarf": draw_scarf_scene}


class PetWindow(QWidget):
    def __init__(self, cottage, pet):
        super().__init__()
        self.cottage = cottage
        self.pet = pet
        self.pose, self.index, self.flipped = "idle", 0, False
        self.gesture = ("", 0, "")
        self.press = self.offset = None
        self.dragging = False
        self.configure()

    def configure(self):
        old_pos = self.pos()
        visible = self.isVisible()
        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowDoesNotAcceptFocus
        if self.cottage.settings["pinned"]:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if self.windowFlags() != flags:
            self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        zoom = self.cottage.zoom
        self.setFixedSize(round((SCENE_SIZE if self.pet == "scene" else 96) * zoom), round(96 * zoom))
        self.move(old_pos)
        if visible:
            self.show()
        self.update()

    def show_frame(self, pose, index, flipped=False):
        if self.pet == "tonyangduck":
            flipped = False
        if (pose, index, flipped) != (self.pose, self.index, self.flipped):
            self.pose, self.index, self.flipped = pose, index, flipped
            self.update()

    def show_gesture(self, style="", wave=0, headphones=""):
        gesture = style, round(wave, 2), headphones
        if gesture != self.gesture:
            self.gesture = gesture
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.scale(self.cottage.zoom, self.cottage.zoom)
        if self.pet == "scene":
            renderer = PAIR_SCENE_RENDERERS.get(self.pose)
            if renderer:
                renderer(p, self.index, self._paint_staged_pet)
            else:
                p.drawPixmap(0, 0, self.cottage.sprites.frame(self.pet, self.pose, self.index))
            return
        if self.flipped:
            p.translate(96, 0)
            p.scale(-1, 1)
        anchors = self.cottage.sprites.anchors(self.pet, self.pose, self.index)
        style, wave, headphones = self.gesture
        props = self.cottage.props
        trim_head = bool(headphones) or props.has_hat(self.pet)

        def draw_pet():
            self._paint_outfit(p, self.pet, self.pose, self.index, anchors, trim_head)

        if style in ("dance", "sway", "typing"):
            tilt = {"dance": 8, "sway": 5, "typing": 2}[style]
            p.translate(48, 88 - abs(wave) * (4 if style == "dance" else 1))
            p.rotate(wave * tilt)
            p.translate(-48, -88)
        if style in ("feet", "listen"):
            y = anchors.get("feet", [48, 90])[1] - 3
            p.save()
            p.setClipRect(0, 0, 96, y)
            draw_pet()
            p.restore()
            p.save()
            p.setClipRect(0, y, 96, 96 - y)
            p.translate(0, y)
            p.shear(wave * 0.25, 0)
            p.translate(0, -y)
            draw_pet()
            p.restore()
        else:
            draw_pet()
        props.paint(p, self.pet, self.pose, anchors, listening=bool(headphones))
        if headphones:
            draw_headphones(p, self.pet, anchors, headphones)

    def _paint_outfit(self, painter, pet, pose, index, anchors, trim_head):
        wardrobe = self.cottage.wardrobe
        sprite = self.cottage.sprites.frame(pet, pose, index)
        wardrobe.paint(painter, pet, pose, index, anchors, False, trim_head=trim_head)
        painter.drawPixmap(0, 0, wardrobe.body_for(sprite, pet, pose, index))
        wardrobe.paint(painter, pet, pose, index, anchors, True, trim_head=trim_head)

    def _paint_staged_pet(self, painter, pet, pose, index, x, y):
        anchors = self.cottage.sprites.anchors(pet, pose, index)
        props = self.cottage.props
        painter.save()
        painter.translate(x, y)
        self._paint_outfit(painter, pet, pose, index, anchors, props.has_hat(pet))
        props.paint(painter, pet, self.pose, anchors)
        painter.restore()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press = event.globalPosition().toPoint()
            self.offset = self.pos() - self.press
            self.dragging = False
            event.accept()

    def mouseMoveEvent(self, event):
        if self.press is None:
            return
        point = event.globalPosition().toPoint()
        if not self.dragging and (point - self.press).manhattanLength() >= QApplication.startDragDistance():
            self.dragging = self.cottage.begin_drag(self.pet)
        if self.dragging:
            self.move(point + self.offset)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.dragging:
            self.cottage.end_drag(self.pet)
        elif (self.press is not None and self.rect().contains(event.position().toPoint())
              and (event.globalPosition().toPoint() - self.press).manhattanLength() < QApplication.startDragDistance()):
            self.cottage.tap_pet(self.pet, event.position().x() / max(1, self.width()))
        self.press = self.offset = None
        self.dragging = False

    def mouseDoubleClickEvent(self, event):
        # Qt dispatches a double-click event in place of the second press.
        self.mousePressEvent(event)

    def contextMenuEvent(self, event):
        self.cottage.show_menu(event.globalPos(), self.pet)


class SpeechBubble(QWidget):
    def __init__(self, cottage):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.WindowStaysOnTopHint)
        self.cottage = cottage
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.font = QFont("Microsoft YaHei UI", 10)
        self.font.setWeight(QFont.Weight.DemiBold)
        self.text = ""
        self.lines = []
        self.follow = self.speaker = PETS[0]
        self.started = self.ends = 0.0
        self.characters = -1
        self.tip = 36
        self.tip_up = False
        self.delta = 0
        self.speed = 28

    def open(self, speaker, follow, text, seconds):
        self.speaker, self.follow, self.text = speaker, follow, text
        settings = self.cottage.settings
        self.font.setPointSize(settings["bubble_font_size"])
        self.setWindowOpacity(settings["bubble_opacity"] / 100)
        self.speed = settings["bubble_speed"] if settings["bubble_typewriter"] else 0
        self.started = time.monotonic()
        self.ends = self.started + seconds + (len(text) / self.speed if self.speed else 0)
        self.characters = -1
        metrics = QFontMetrics(self.font)
        self.lines = []
        for paragraph in text.splitlines() or [""]:
            line = ""
            for char in paragraph:
                if line and metrics.horizontalAdvance(line + char) > 216:
                    self.lines.append(line)
                    line = ""
                line += char
            self.lines.append(line)
        width = max(105, max(metrics.horizontalAdvance(line) for line in self.lines) + 38)
        self.resize(width, 29 + len(self.lines) * metrics.lineSpacing())
        self.advance(self.started)
        self.show()

    def close_bubble(self):
        self.hide()
        self.ends = 0.0

    def advance(self, now):
        if now >= self.ends:
            self.close_bubble()
            return
        w = self.cottage.windows[self.follow]
        screen = self.cottage.area(w.geometry().center())
        age = max(0, now - self.started)
        x = min(max(w.geometry().center().x() - self.width() // 2, screen.left() + 3),
                max(screen.left() + 3, screen.right() - self.width() - 3))
        card = self.cottage.cards.get(self.follow)
        ceiling = min(w.y(), card.y()) if card is not None and card.isVisible() else w.y()
        y = ceiling - self.height() + 7
        tip_up = y < screen.top() + 3
        if tip_up:
            y = min(w.y() + w.height() - 10, screen.bottom() - self.height() - 2)
        y = max(y, screen.top() + 3)
        delta = round(math.sin(age / 0.32 * math.pi) * 5) if age < 0.32 else 0
        tip = min(max(w.geometry().center().x() - x, 18), self.width() - 18)
        chars = min(len(self.text), round(age * self.speed) + 1) if self.speed else len(self.text)
        self.move(x, y - delta if not tip_up else y + delta)
        if (tip, tip_up, chars) != (self.tip, self.tip_up, self.characters):
            self.tip, self.tip_up, self.characters = tip, tip_up, chars
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        palette = {
            "tonyangduck": ("#f6efff", "#80679d", "#4a365c", "#dbabd1"),
            "urakbam": ("#fff0df", "#b87768", "#643738", "#f4a89b"),
            "duck": ("#fff5c9", "#a8763c", "#634327", "#e3a660"),
        }
        paper, border, ink, detail = map(QColor, palette.get(self.speaker, palette["urakbam"]))
        y = 8 if self.tip_up else 1
        bottom = self.height() - (2 if self.tip_up else 9)
        end = self.width() - 3
        tip = self.tip
        points = [(7, y), (end - 5, y), (end - 5, y + 3), (end, y + 3),
                  (end, bottom - 3), (end - 5, bottom - 3), (end - 5, bottom), (7, bottom),
                  (7, bottom - 3), (2, bottom - 3), (2, y + 3), (7, y + 3)]
        if self.tip_up:
            points[1:1] = [(tip - 7, y), (tip - 2, 2), (tip + 1, 2), (tip + 7, y)]
        else:
            points[7:7] = [(tip + 7, bottom), (tip + 2, self.height() - 2),
                           (tip - 1, self.height() - 2), (tip - 7, bottom)]
        polygon = QPolygon([QPoint(a, b) for a, b in points])
        p.setPen(QPen(border, 2))
        p.setBrush(paper)
        p.drawPolygon(polygon)
        sprite = self.cottage.sprites.frame(self.follow if self.follow in PETS else self.speaker, "idle", 0)
        if not sprite.isNull():
            p.drawPixmap(QRect(9, y + 8, 17, 17), sprite, QRect(12, 15, 72, 68))
        p.setFont(self.font)
        p.setPen(ink)
        fm = p.fontMetrics()
        chars = self.characters
        ty = y + 9 + fm.ascent()
        for line in self.lines:
            p.drawText(28, ty, line[:max(0, chars)])
            chars -= len(line)
            ty += fm.lineSpacing()
        hx, hy = self.width() - 14, bottom - 9
        for ox, oy, width in ((0, 0, 2), (3, 0, 2), (-1, 1, 7), (0, 2, 5), (1, 3, 3), (2, 4, 1)):
            p.fillRect(hx + ox, hy + oy, width, 1, detail)

    def mouseReleaseEvent(self, event):
        self.close_bubble()


class PhotoCard(QWidget):
    _GAP = 7
    _MINIMUM_EDGE = 48
    _SCALE_STEPS = (1, 0.87, 0.74, 0.61, 0.48, 0.35)

    def __init__(self, cottage):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.WindowStaysOnTopHint)
        self.cottage = cottage
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.image = None
        self.owners = ()
        self.ends = 0.0
        self._laid_out_at = None

    def open(self, image, owners, seconds):
        now = time.monotonic()
        self.image = image
        self.owners = owners
        self.ends = now + seconds
        self._laid_out_at = None
        self.advance(now)
        self.update()

    def advance(self, now):
        if self._laid_out_at == now:
            return
        # Lay out both cards in slot order, so neither chases the other's previous position.
        visible = {pet: w.geometry() for pet, w in self.cottage.windows.items() if w.isVisible()}
        taken = list(visible.values())
        for card in self.cottage.cards.values():
            card._laid_out_at = now
            if card.image is None:
                continue
            if now >= card.ends:
                card.dismiss()
                continue
            owners = [visible[pet] for pet in card.owners if pet in visible]
            if not owners:
                card.dismiss()
                continue
            screen = self.cottage.area(owners[0].center())
            target = owners[0]
            if len(owners) == 2:
                pair = owners[0].united(owners[1])
                if screen.contains(owners[1].center()) and pair.width() < screen.width() * 0.7:
                    target = pair
            available = card._placement(card.image.deviceIndependentSize().toSize(), screen, target, taken,
                                        target != owners[0])
            if available is None:
                card.dismiss()
                continue
            taken.append(available)
            if card.geometry() != available:
                card.setGeometry(available)
                card.update()
            if not card.isVisible():
                card.show()

    @classmethod
    def _placement(cls, image_size, screen, owner, taken, shared):
        original_w, original_h = image_size.width(), image_size.height()
        if min(original_w, original_h, screen.width(), screen.height()) <= 0:
            return None
        max_fit = min(1, screen.width() / original_w, screen.height() / original_h)
        longest = max(original_w, original_h)
        min_scale = min(cls._MINIMUM_EDGE / longest, 1)
        if max_fit < min_scale:
            return None
        sizes = sorted({max_fit, min_scale, *(s for s in cls._SCALE_STEPS if min_scale <= s <= max_fit)},
                       reverse=True)
        # Extra clearance is preferred, but a tight screen can use the exact window edges.
        for scale in sizes:
            width, height = max(1, round(original_w * scale)), max(1, round(original_h * scale))
            for gap in (cls._GAP, 0):
                available = cls._place_size(screen, owner, taken, width, height, gap, shared)
                if available is not None:
                    return available
        return None

    @staticmethod
    def _place_size(screen, owner, taken, width, height, gap, shared):
        blockers = [r.adjusted(-gap, -gap, gap, gap) for r in taken if r.intersects(screen)]
        xmin, ymin = screen.left(), screen.top()
        xmax, ymax = screen.right() - width + 1, screen.bottom() - height + 1
        mid = owner.center()
        right = owner.right() + 1 + gap, mid.y() - height // 2
        left = owner.left() - width - gap, mid.y() - height // 2
        above = mid.x() - width // 2, owner.top() - height - gap
        below = mid.x() - width // 2, owner.bottom() + 1 + gap
        choices = (above, right, left, below) if shared else (right, left, above, below)

        def clamp_x(x):
            return min(max(x, xmin), xmax)

        def clamp_y(y):
            return min(max(y, ymin), ymax)

        def acceptable(r):
            return not any(r.intersects(blocker) for blocker in blockers)

        for x, y in choices:
            candidate = QRect(clamp_x(x), clamp_y(y), width, height)
            if acceptable(candidate):
                return candidate

        # All candidate edges come from the work area, the owner, or an obstacle.
        xs = {xmin, xmax, *(clamp_x(x) for x, _ in choices)}
        ys = {ymin, ymax, *(clamp_y(y) for _, y in choices)}
        for blocker in blockers:
            xs.update((clamp_x(blocker.left() - width), clamp_x(blocker.right() + 1)))
            ys.update((clamp_y(blocker.top() - height), clamp_y(blocker.bottom() + 1)))
        found = []
        for x in xs:
            for y in ys:
                candidate = QRect(x, y, width, height)
                if acceptable(candidate):
                    distance = min(abs(x - a) + abs(y - b) + i for i, (a, b) in enumerate(choices))
                    found.append((distance, y, x, candidate))
        return min(found)[-1] if found else None

    def dismiss(self):
        self.hide()
        self.image = None
        self.ends = 0.0

    def paintEvent(self, event):
        if self.image is not None:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(self.rect(), self.image)

    def mouseReleaseEvent(self, event):
        self.dismiss()
