import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLockFile, QPoint, QSettings, QSize, QStandardPaths, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
    QListWidget, QMenu, QMessageBox, QPushButton, QSystemTrayIcon, QVBoxLayout,
)

from click_emoji import EmojiPop
from companion import Companion
from pet_assets import EXPRESSIONS, NAMES, PETS, Sprites
from pet_window import PAIR_SCENE_RENDERERS, PetWindow, PhotoCard, SpeechBubble
from props_drawer import PropsDrawer
from settings_panel import open_preferences
from study import Study
from wardrobe import Wardrobe

BASE = Path(__file__).resolve().parent
DEFAULTS = dict(version=1, mode="both", zoom=1.5, pinned=True, stroll=True, dnd=False,
                hidden=False, bubbles=True, frequency="normal", bubble_seconds=4, bounds="screen",
                auto_duo=True, language="zh", locations={}, discovered={},
                speech_frequency="low", scheduled_speech_frequency="normal", bubble_gap=12,
                bubble_limit=1, bubble_typewriter=True, bubble_speed=28, bubble_font_size=10,
                bubble_opacity=100, interaction_bubbles=True, mute_scope="automatic",
                stroll_tonyangduck=True, stroll_urakbam=True,
                bounds_tonyangduck="inherit", bounds_urakbam="inherit")
MODES = {"both": "两只一起", **NAMES}
DAILY_SPEECH = {"low": (120, 180), "normal": (68, 100), "high": (32, 52)}
SCHEDULED_SPEECH = {"low": 65, "normal": 25, "high": 5}
CLICK_GAP = 0.62
CLICK_REACTIONS = {
    PETS[0]: (
        {"smile": "expr_joy", "wink": "expr_wink", "calm": "expr_joy",
         "blush": "expr_shy", "paw": "expr_fond", "duck": "expr_joy",
         "heart": "expr_fond", "cool": "expr_smug", "moon": "expr_yawn"},
        {"spark": "expr_smug", "hearts": "expr_flutter", "blown_kiss": "expr_kiss",
         "guitar": "expr_proud", "note": "expr_joy", "star": "expr_sparkle",
         "kiss": "expr_kiss", "flower": "expr_shy", "party": "expr_laugh"},
        {"puff": "expr_pout", "swirl": "expr_dizzy", "dizzy": "expr_dizzy",
         "sweat": "expr_panic", "shock": "expr_surprise", "question": "expr_puzzled",
         "grin": "expr_laugh", "sleepy": "expr_yawn", "tea": "expr_smug"},
    ),
    PETS[1]: (
        {"blush": "expr_shy", "grin": "expr_joy", "flower": "expr_fond",
         "leaf": "expr_joy", "sun": "expr_joy", "tea": "expr_fond",
         "calm": "expr_joy", "smile": "expr_joy", "paw": "expr_fond"},
        {"star": "expr_sparkle", "note": "expr_joy", "hearts": "expr_flutter",
         "heart": "expr_shy", "party": "expr_laugh", "blown_kiss": "expr_kiss",
         "spark": "expr_sparkle", "wink": "expr_wink", "kiss": "expr_kiss"},
        {"laugh": "expr_laugh", "sweat": "expr_panic", "dizzy": "expr_dizzy",
         "cool": "expr_shy", "shock": "expr_surprise", "question": "expr_puzzled",
         "sleepy": "expr_yawn", "moon": "expr_yawn", "swirl": "expr_dizzy"},
    ),
}
THEME = """
QWidget { color: #593e45; font-family: 'Microsoft YaHei UI'; font-size: 13px; }
QDialog { background: #fff5e9; }
QLabel[hero=true] { font-size: 24px; font-weight: 700; color: #754954; margin: 4px 0 8px; }
QPushButton, QToolButton { background: #f8e3db; border: 1px solid #e4bdb3; border-radius: 8px; padding: 7px 12px; font-weight: 600; }
QPushButton:hover, QToolButton:hover { background: #f1d3df; color: #5e354d; }
QPushButton:disabled { color: #9d8585; background: #f3eae4; }
QComboBox, QSpinBox, QLineEdit, QTextEdit, QPlainTextEdit, QListWidget, QTableWidget, QDateEdit {
  background: #fffdf7; selection-background-color: #eed9ed; selection-color: #513642;
  border: 1px solid #e4c9be; border-radius: 6px; padding: 5px; }
QListWidget::item { padding: 7px; } QHeaderView::section { background: #f5ded5; padding: 6px; border: 0; }
QGroupBox { border: 1px solid #efd6c9; border-radius: 8px; margin-top: 11px; padding-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; }
QMenu { background: #fff5e9; border: 1px solid #e7beb4; padding: 5px; }
QMenu::item { padding: 5px 25px 5px 12px; } QMenu::item:selected { background: #f2dced; border-radius: 5px; }
QMenu::separator { height: 1px; background: #efdbd1; margin: 3px 8px; }
"""


def save_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def entry(menu, text, callback, checked=None):
    action = menu.addAction(text)
    if checked is not None:
        action.setCheckable(True)
        action.setChecked(checked)
    action.triggered.connect(lambda _checked=False: callback())
    return action


def next_variant(deck, choices, previous):
    if not deck:
        deck.extend(dict.fromkeys(choices))
        random.shuffle(deck)
    if len(deck) > 1 and deck[-1] == previous:
        deck[-1], deck[0] = deck[0], deck[-1]
    return deck.pop()


class Motion:
    def __init__(self):
        self.pose = "idle"
        self.started = time.monotonic()
        self.ends = 0.0
        self.due = self.started + random.uniform(2, 7)
        self.target = None
        self.flipped = False


class Cottage:
    def __init__(self, app, root, tray=True):
        self.app, self.root = app, root
        self.path = root / "settings.json"
        stored = Sprites.read(self.path, {})
        self.settings = {**DEFAULTS, **(stored if isinstance(stored, dict) else {})}
        if self.settings["mode"] not in MODES:
            self.settings["mode"] = "both"
        self.sprites = Sprites(BASE / "assets")
        self.events = [e for e in Sprites.read(BASE / "data" / "events.json", [])
                       if e["id"] in PAIR_SCENE_RENDERERS or self.sprites.files("scene", e["id"]) or e.get("poses")]
        self.dialogue_path = root / "dialogues.txt"
        self.load_dialogue()
        self.recent = {}
        self.windows = {pet: PetWindow(self, pet) for pet in (*PETS, "scene")}
        self.motions = {pet: Motion() for pet in PETS}
        self.scene = None
        self.dragged = None
        self.drag_started = 0.0
        self.bubbles = {pet: SpeechBubble(self) for pet in PETS}
        self.cards = {pet: PhotoCard(self) for pet in PETS}
        self.clicks = {}
        self.emoji_pops = {}
        self.emoji_decks = {}
        self.lines = []
        self.next_event = time.monotonic() + 18
        self.next_photo = self.next_event + random.uniform(45, 80)
        self.next_speech = time.monotonic() + 45
        self.last_automatic_bubble = self.last_scheduled_bubble = -math.inf
        self.last_tick = time.monotonic()
        self.wardrobe = Wardrobe(root, BASE / "assets", self.refresh_pets, outfits_only=True)
        self.wardrobe.apply_requested_look()
        self.props = PropsDrawer(root, self.settings, self.save, self.refresh_pets)
        self.wardrobe.preview_frame = self.sprites.frame
        self.wardrobe.preview_anchors = self.sprites.anchors
        self.study = Study(root, self.settings, self.save, self.study_phase, self.study_done)
        self.study.on_companions = self.set_mode
        self.companion = Companion(self.settings, root, BASE / "assets" / "sounds" / "cottage_hour.wav", self.save)
        self.companion_pose = ""
        self.companion_resume = 0.0
        self.tray = QSystemTrayIcon(self.icon(), app)
        self.tray_menu = None
        self.tray.setToolTip("兔鹿小屋 · NyangBam Cottage")
        self.tray.activated.connect(self.tray_action)
        if tray and QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        elif self.settings["hidden"]:
            self.settings["hidden"] = False
        self.popup = None
        self.dialogs = {}
        for i, pet in enumerate(PETS):
            w = self.windows[pet]
            screen = self.area(None)
            pos = self.settings["locations"].get(pet)
            start = QPoint(*pos) if isinstance(pos, list) and len(pos) == 2 else QPoint(
                screen.right() - (2 - i) * w.width() - 10, screen.bottom() - w.height() - 1)
            w.move(self.clamp(w, start))
        self.display()
        self.rebuild_tray()
        self.timer = QTimer()
        self.timer.setTimerType(Qt.TimerType.CoarseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(83)
        app.screenRemoved.connect(lambda _: self.reposition())
        app.screenAdded.connect(self.watch_screen)
        for screen in app.screens():
            self.watch_screen(screen)
        app.aboutToQuit.connect(self.finish)
        if self.study.phase == "focus":
            for pet in self.visible_pets():
                self.set_pose(pet, "study")
        QTimer.singleShot(2300, self.exam_reminder)

    @property
    def zoom(self):
        try:
            return min(3.0, max(0.75, float(self.settings["zoom"])))
        except (TypeError, ValueError):
            return 1.5

    def icon(self):
        path = BASE / "assets" / "ui" / "icon.png"
        if path.is_file():
            return QIcon(str(path))
        icon = self.sprites.frame(PETS[0], "idle", 0)
        if icon.isNull():
            icon = QPixmap(32, 32)
            icon.fill(QColor("#e2b4c7"))
        return QIcon(icon)

    def save(self):
        try:
            save_json(self.path, self.settings)
        except OSError:
            return

    def finish(self):
        self.clear_clicks()
        self.companion.stop()
        self.store_positions()
        self.tray.hide()

    def store_positions(self):
        self.settings["locations"] = {pet: [self.windows[pet].x(), self.windows[pet].y()] for pet in PETS}
        self.save()

    def show_dialog(self, dialog):
        name = dialog.windowTitle()
        if name in self.dialogs:
            dialog.deleteLater()
            dialog = self.dialogs[name]
        else:
            self.dialogs[name] = dialog
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.finished.connect(lambda: self.dialogs.pop(name, None))
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        return dialog

    def load_dialogue(self):
        self.dialogue = {}
        self.dialogue_decks = {}
        self.last_dialogue = {}
        source = self.dialogue_path if self.dialogue_path.is_file() else BASE / "data" / "dialogues.txt"
        try:
            for line in source.read_text(encoding="utf-8-sig").splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                fields = line.split("|", 3)
                if len(fields) == 4 and all(field.strip() for field in fields):
                    lang, who, category, body = (field.strip() for field in fields)
                    self.dialogue.setdefault((lang, who, category), []).append(body[:200])
        except (OSError, UnicodeError):
            pass

    def quote(self, speaker, category):
        lang = self.settings["language"]
        if lang == "mix":
            lang = "ko" if random.random() < 0.35 else "zh"
        pool = self.dialogue.get((lang, speaker, category), []) + self.dialogue.get((lang, "*", category), [])
        if not pool:
            lang = "zh"
            pool = self.dialogue.get((lang, speaker, category), []) + self.dialogue.get((lang, "*", category), [])
        if not pool:
            return ""
        cue = speaker, category
        line = next_variant(self.dialogue_decks.setdefault((lang, *cue), []), pool, self.last_dialogue.get(cue))
        self.last_dialogue[cue] = line
        return line

    def speech(self, speaker, category=None, *, text=None, follow=None, channel="manual"):
        options = self.settings
        manual = channel in ("manual", "preview")
        if options["hidden"]:
            return
        if channel != "preview":
            if (manual and not options["interaction_bubbles"]) or (not manual and not options["bubbles"]):
                return
            if options["dnd"] and (not manual or options["mute_scope"] == "all"):
                return
        now = time.monotonic()
        if not manual and now - self.last_automatic_bubble < options["bubble_gap"]:
            return
        if channel == "scheduled":
            cadence = SCHEDULED_SPEECH.get(options["scheduled_speech_frequency"])
            if cadence is None or now - self.last_scheduled_bubble < cadence:
                return
        pet = speaker if speaker in PETS else PETS[0]
        popup = self.emoji_pops.get(pet)
        if not manual and popup is not None and popup.isVisible():
            return
        target = follow or ("scene" if self.scene and self.scene["started"] and self.scene["on_stage"] else pet)
        if target != "scene" and target not in self.visible_pets():
            return
        text = text or (self.quote(speaker, category) if category else "")
        if text:
            others = [b for key, b in self.bubbles.items() if key != pet and b.isVisible()]
            for bubble in sorted(others, key=lambda b: b.started)[:max(0, len(others) - options["bubble_limit"] + 1)]:
                bubble.close_bubble()
            self.bubbles[pet].open(speaker, target, text, options["bubble_seconds"])
            if not manual:
                self.last_automatic_bubble = now
            if channel == "scheduled":
                self.last_scheduled_bubble = now

    def visible_pets(self):
        mode = self.settings["mode"]
        return PETS if mode == "both" else (mode,)

    def display(self):
        hidden = self.settings["hidden"]
        scene = bool(self.scene and self.scene["started"] and self.scene["on_stage"])
        for pet in PETS:
            self.windows[pet].setVisible(not hidden and not scene and pet in self.visible_pets())
        self.windows["scene"].setVisible(scene and not hidden)

    def set_mode(self, mode):
        if mode not in MODES:
            return
        self.end_scene()
        self.clear_speech()
        self.clear_clicks()
        self.settings["mode"] = mode
        self.study.sync_mode()
        self.companion_pose = ""
        for window in self.windows.values():
            window.show_gesture()
        self.reposition()
        self.display()
        self.save()
        self.rebuild_tray()

    def toggle(self, setting, rebuild=True):
        self.settings[setting] = not self.settings[setting]
        if setting == "hidden" and self.settings[setting]:
            self.end_scene()
            self.clear_clicks()
        if setting in ("hidden", "dnd"):
            self.clear_speech()
        elif setting == "bubbles":
            for bubble in self.bubbles.values():
                bubble.close_bubble()
        if setting in ("dnd", "stroll"):
            for motion in self.motions.values():
                motion.target = None
            if setting == "dnd" and self.settings[setting]:
                self.end_scene()
        if setting == "pinned":
            for window in self.windows.values():
                window.configure()
            self.reposition()
        self.display()
        self.save()
        if rebuild:
            self.rebuild_tray()

    def watch_screen(self, screen):
        screen.availableGeometryChanged.connect(lambda _: self.reposition())

    def area(self, p):
        screen = QApplication.screenAt(p) if p is not None else None
        if screen is None and p is not None and self.app.screens():
            screen = min(self.app.screens(), key=lambda s: (s.availableGeometry().center() - p).manhattanLength())
        return (screen or self.app.primaryScreen()).availableGeometry()

    def clamp(self, window, point):
        a = self.area(point + QPoint(window.width() // 2, window.height() // 2))
        return QPoint(min(max(a.left(), point.x()), max(a.left(), a.right() - window.width() + 1)),
                      min(max(a.top(), point.y()), max(a.top(), a.bottom() - window.height() + 1)))

    def reposition(self):
        for window in self.windows.values():
            window.move(self.clamp(window, window.pos()))

    def set_zoom(self, zoom):
        self.settings["zoom"] = zoom
        for w in self.windows.values():
            w.configure()
        self.reposition()
        self.store_positions()
        self.rebuild_tray()

    def clear_speech(self):
        self.lines.clear()
        for bubble in self.bubbles.values():
            bubble.close_bubble()
        for card in self.cards.values():
            card.dismiss()

    def clear_clicks(self):
        self.clicks.clear()
        for popup in self.emoji_pops.values():
            popup.dismiss()

    def refresh_pets(self):
        for w in self.windows.values():
            w.update()

    def set_pose(self, pet, pose, seconds=0.0):
        motion = self.motions[pet]
        now = time.monotonic()
        motion.pose = self.sprites.resolve(pet, pose)
        motion.started = now
        motion.ends = now + seconds if seconds else 0.0
        motion.target = None

    def begin_drag(self, pet):
        if pet == "scene":
            return False
        self.end_scene()
        self.clicks.pop(pet, None)
        if pet in self.emoji_pops:
            self.emoji_pops[pet].dismiss()
        self.dragged = pet
        self.drag_started = time.monotonic()
        self.set_pose(pet, "drag")
        self.speech(pet, "drag")
        return True

    def end_drag(self, pet):
        self.dragged = None
        w = self.windows[pet]
        w.move(self.clamp(w, w.pos()))
        self.set_pose(pet, "jump", 0.7)
        if time.monotonic() - self.drag_started >= 0.8 or not self.bubbles[pet].isVisible():
            self.speech(pet, "land")
        self.store_positions()

    def tap_pet(self, pet, offset=0.5, now=None):
        if self.settings["hidden"]:
            return
        if pet == "scene":
            pet = PETS[int(offset >= 0.5)]
        if pet not in self.visible_pets():
            return
        self.end_scene()
        now = time.monotonic() if now is None else now
        last, count, previous = self.clicks.get(pet, (-math.inf, 0, ""))
        count = count + 1 if now - last <= CLICK_GAP else 1
        tier = 0 if count == 1 else 1 if count < 5 else 2
        pool = CLICK_REACTIONS[pet][tier]
        key = next_variant(self.emoji_decks.setdefault((pet, tier), []), pool, previous)
        pose = pool[key]
        self.clicks[pet] = now, count, key
        self.bubbles[pet].close_bubble()
        if pet not in self.emoji_pops:
            self.emoji_pops[pet] = EmojiPop(self, pet)
        self.emoji_pops[pet].play(key, now)
        if not self.companion_pose and self.study.phase != "focus":
            if self.motions[pet].pose != "photo":
                self.set_pose(pet, pose, 1.1)

    def pet_action(self, pet, kind):
        if pet == "scene":
            self.end_scene()
            return
        if self.scene:
            self.end_scene()
        self.companion_resume = time.monotonic() + 2.7
        if self.study.phase == "focus":
            self.set_pose(pet, "study", 2.6)
            self.speech(pet, "focus")
            return
        choices = {
            "pet": ("happy", "pet"), "poke": ("blink", "poke"),
            "treat": ("snack", "treat"), "flower": ("flower", "flower"),
            "greet": ("wave", "greet"), "duck": ("duck_blink", "duck"),
        }
        pose, category = choices.get(kind, choices["pet"])
        self.set_pose(pet, pose, 1.8)
        self.speech("duck" if kind == "duck" else pet, category)

    def pet_expression(self, pet, pose):
        self.end_scene()
        self.companion_resume = time.monotonic() + 2.5
        self.set_pose(pet, pose, 2.5)

    def open_expressions(self, pet):
        dialog = QDialog()
        dialog.setWindowTitle("兔鹿小屋 · 表情盒")
        layout = QVBoxLayout(dialog)
        picker = QComboBox()
        for name in self.visible_pets():
            picker.addItem(NAMES[name], name)
        picker.setCurrentIndex(max(0, picker.findData(pet)))
        layout.addWidget(picker)
        grid = QGridLayout()
        layout.addLayout(grid)
        buttons = {}
        for i, (pose, label) in enumerate(EXPRESSIONS.items()):
            btn = QPushButton(label)
            btn.setIconSize(QSize(37, 37))
            btn.clicked.connect(lambda _, p=pose: self.pet_expression(picker.currentData(), p))
            buttons[pose] = btn
            grid.addWidget(btn, i // 4, i % 4)

        def preview():
            for pose, btn in buttons.items():
                btn.setIcon(QIcon(self.sprites.frame(picker.currentData(), pose, 1)))

        picker.currentIndexChanged.connect(preview)
        preview()
        self.show_dialog(dialog)

    def eligible_events(self, now):
        found = self.settings["discovered"]
        return [e for e in self.events if now - self.recent.get(e["id"], -1000) >= e.get("cooldown", 50)
                and len(found) >= e.get("unlock", 0)]

    def trigger_event(self, event=None, manual=False):
        if self.scene or self.dragged or self.settings["mode"] != "both" or self.settings["hidden"]:
            return False
        if not manual and (not self.settings["auto_duo"] or self.study.phase == "focus" or self.settings["dnd"]):
            return False
        if not manual and any(popup.isVisible() for popup in self.emoji_pops.values()):
            return False
        now = time.monotonic()
        if event is None:
            candidates = self.eligible_events(now)
            if not candidates:
                return False
            event = random.choices(candidates, [e.get("weight", 1) for e in candidates])[0]
        rabbit, deer = (self.windows[p] for p in PETS)
        center = rabbit.geometry().center()
        a = self.area(center)
        scene_w = self.windows["scene"]
        if a.contains(deer.geometry().center()):
            center = (center + deer.geometry().center()) / 2
        x = max(a.left(), min(center.x() - scene_w.width() // 2, a.right() - scene_w.width() + 1))
        y = max(a.top(), min(rabbit.y(), a.bottom() - scene_w.height() + 1))
        locations = [QPoint(x, y), QPoint(x + round(self.zoom * 64), y)]
        distance = max((self.windows[p].pos() - loc).manhattanLength() for p, loc in zip(PETS, locations))
        live_scene = event["id"] in PAIR_SCENE_RENDERERS
        self.scene = dict(event=event, locations=locations, at=now + min(2.0, max(0.22, distance / 120)),
                          started=0, ends=0, live=live_scene, manual=manual,
                          on_stage=live_scene or bool(self.sprites.files("scene", event["id"])))
        scene_w.move(x, y)
        self.clear_speech()
        self.clear_clicks()
        return True

    def end_scene(self):
        if not self.scene:
            return
        live_scene = self.scene["live"] and self.scene["started"]
        self.scene = None
        for pet in PETS:
            self.set_pose(pet, "idle")
            if live_scene:
                self.motions[pet].flipped = False
                self.windows[pet].show_frame("idle", 0)
        self.clear_speech()
        self.display()

    def advance_scene(self, now, dt):
        s = self.scene
        e = s["event"]
        if not s["started"]:
            for pet, dst in zip(PETS, s["locations"]):
                w = self.windows[pet]
                if now >= s["at"]:
                    w.move(dst)
                else:
                    self.walk_toward(w, dst, dt, now, speed=105)
            if now < s["at"]:
                return
            s["started"] = now
            s["ends"] = now + e.get("seconds", 4)
            self.recent[e["id"]] = now
            found = self.settings["discovered"]
            found[e["id"]] = found.get(e["id"], 0) + 1
            self.save()
            self.rebuild_tray()
            if s["on_stage"]:
                self.windows["scene"].show_frame(e["id"], 0)
            else:
                for pet, pose in zip(PETS, e["poses"]):
                    self.set_pose(pet, pose, e.get("seconds", 4))
            self.display()
            for i, line in enumerate(e.get("lines", [])):
                speaker, value = line
                self.lines.append((now + 0.2 + i * 2.1, speaker, value, "manual" if s["manual"] else "scheduled"))
        if now >= s["ends"]:
            self.end_scene()
            if random.random() < 0.11:
                self.photos()
            return
        if s["on_stage"]:
            elapsed = now - s["started"]
            fps = e.get("fps", 5)
            idx = int(elapsed * fps) if s["live"] else self.sprites.frame_index("scene", e["id"], elapsed, fps)
            self.windows["scene"].show_frame(e["id"], idx)
        else:
            for pet in PETS:
                self.draw_motion(pet, now)

    def walk_toward(self, window, dst, dt, now, speed=44):
        p = window.pos()
        delta = dst - p
        gap = math.hypot(delta.x(), delta.y())
        motion = self.motions[window.pet]
        if delta.x():
            motion.flipped = window.pet != PETS[0] and delta.x() < 0
        step = min(gap, max(1, self.zoom * speed * dt))
        if gap > 0:
            window.move(p + QPoint(round(step * delta.x() / gap), round(step * delta.y() / gap)))
        idx = self.sprites.frame_index(window.pet, "walk", now, 8)
        window.show_frame("walk", idx, motion.flipped)
        return gap <= step

    def next_motion(self, pet, now):
        m = self.motions[pet]
        w = self.windows[pet]
        focus = self.study.phase == "focus"
        quiet = self.settings["dnd"]
        m.due = now + random.uniform(10, 18) if focus or quiet else now + random.uniform(3.5, 8)
        a = self.area(w.geometry().center())
        room = a.width() - w.width()
        if (self.settings["stroll"] and self.settings[f"stroll_{pet}"]
                and not quiet and not focus and room > 10 and random.random() < 0.47):
            chosen = self.settings[f"bounds_{pet}"]
            bounds = self.settings["bounds"] if chosen == "inherit" else chosen
            radius = round(50 * self.zoom if bounds == "near" else 105 * self.zoom)
            x = w.x() + random.choice((-1, 1)) * random.randint(max(1, radius // 4), max(2, radius))
            y = a.bottom() - w.height() + 1 if bounds == "taskbar" else (
                w.y() if bounds == "near" else w.y() + random.randint(-32, 32))
            m.target = self.clamp(w, QPoint(x, y))
        else:
            pool = ["blink", "sit", "idle"] if quiet else ["study", "sit", "blink"] if focus else [
                "idle", "blink", "sit", "jump", "happy", "wave", "sleep",
                "duck_blink" if pet == PETS[0] else "snack",
                "expr_joy", "expr_fond", "expr_think", "expr_shy", "expr_surprise", "expr_flutter",
                "expr_wink", "expr_smug", "expr_yawn", "expr_sparkle", "expr_puzzled",
            ]
            self.set_pose(pet, random.choice(pool), 2.7 if focus or quiet else random.uniform(1, 2.3))

    def draw_motion(self, pet, now):
        m = self.motions[pet]
        pose = m.pose
        if m.ends and now >= m.ends:
            self.set_pose(pet, "study" if self.study.phase == "focus" else "idle")
            pose = m.pose
        idx = self.sprites.frame_index(pet, pose, now - m.started, 5 if pose in ("idle", "study", "sit", "sleep") else 8)
        self.windows[pet].show_frame(pose, idx, m.flipped)

    def advance_companions(self, now, suspended):
        style, wave, _ = self.companion.activity(now, suspended, self.study.phase == "focus", self.settings["dnd"])
        if self.dragged or self.scene or now < self.companion_resume:
            style = ""
        if not style:
            if self.companion_pose:
                for pet in PETS:
                    self.windows[pet].show_gesture()
                    if not self.motions[pet].ends:
                        self.set_pose(pet, "study" if self.study.phase == "focus" else "idle")
                self.companion_pose = ""
            return False
        pose = {"dance": "happy", "sway": "idle"}.get(style, "sit")
        for index, pet in enumerate(self.visible_pets()):
            if style != self.companion_pose or self.motions[pet].pose != pose:
                self.set_pose(pet, pose)
            self.draw_motion(pet, now)
            headphones = self.companion.headphones_for(pet) if style != "typing" else ""
            self.windows[pet].show_gesture(style, -wave if index else wave, headphones)
        self.companion_pose = style
        return True

    def announce_hour(self, hour, manual=False):
        if not self.settings["hidden"]:
            self.speech(self.visible_pets()[-1], text=f"叮咚，现在是 {hour} 点啦～",
                        channel="preview" if manual else "scheduled")
        if manual or not self.settings["dnd"]:
            self.companion.sound()

    def tick(self):
        now = time.monotonic()
        dt = min(0.15, now - self.last_tick)
        self.last_tick = now
        suspended = self.settings["hidden"] or self.settings["dnd"]
        active = self.advance_companions(now, self.settings["hidden"])
        hour = self.companion.hourly(now, suspended)
        if hour is not None:
            self.announce_hour(hour)
        if self.settings["hidden"]:
            if self.timer.interval() != 350:
                self.timer.setInterval(350)
            return
        if self.timer.interval() != (115 if self.settings["dnd"] else 83):
            self.timer.setInterval(115 if self.settings["dnd"] else 83)
        if self.scene:
            self.advance_scene(now, dt)
        elif not active:
            for pet in self.visible_pets():
                motion = self.motions[pet]
                if self.dragged != pet and motion.target is not None:
                    if self.walk_toward(self.windows[pet], motion.target, dt, now):
                        self.set_pose(pet, "idle")
                    continue
                if self.dragged != pet and now >= motion.due and now >= motion.ends:
                    self.next_motion(pet, now)
                self.draw_motion(pet, now)
            if now >= self.next_event:
                frequency = self.settings["frequency"]
                if frequency != "off":
                    self.trigger_event()
                spacing = {"low": 110, "normal": 58, "high": 26}.get(frequency, 58)
                self.next_event = now + random.uniform(0.8, 1.25) * spacing
            if now >= self.next_photo:
                if not self.study.active and not self.settings["dnd"] and self.settings["frequency"] != "off":
                    self.photos()
                self.next_photo = now + random.uniform(105, 180)
            cadence = DAILY_SPEECH.get(self.settings["speech_frequency"])
            if cadence and not self.study.active and not self.dragged and now >= self.next_speech:
                self.next_speech = now + random.uniform(*cadence)
                self.speech(random.choice(self.visible_pets()), "daily", channel="automatic")
        if self.lines and now >= self.lines[0][0]:
            _, speaker, value, channel = self.lines.pop(0)
            self.speech(speaker, text=value, channel=channel)
        for bubble in self.bubbles.values():
            if bubble.isVisible():
                bubble.advance(now)
        for card in self.cards.values():
            if card.isVisible():
                card.advance(now)
        for popup in self.emoji_pops.values():
            if popup.isVisible():
                popup.advance(now)

    def photos(self, manual=False, variant="auto"):
        if self.settings["hidden"] or (not manual and (self.settings["dnd"] or self.scene)):
            return False
        images = self.study.choose_photos(self.settings["mode"], variant)
        if not images:
            if manual:
                QMessageBox.information(None, "照片彩蛋", "还没找到可展示的照片。可以到「照片彩蛋设置」选择文件夹。")
            return False
        self.end_scene()
        duration = self.study.photos.get("seconds", 5)
        self.companion_resume = time.monotonic() + duration
        for pet, image in images:
            speaker = pet if pet in self.visible_pets() else self.visible_pets()[0]
            owners = self.visible_pets() if pet == "both" else (speaker,)
            for owner in owners:
                self.set_pose(owner, "photo", duration)
                self.windows[owner].show_frame("photo", 0, self.motions[owner].flipped)
            self.cards[speaker].open(image, owners, duration)
            self.speech(speaker, "photo", channel="manual" if manual else "scheduled")
        return True

    def exam_reminder(self):
        if self.settings["hidden"] or self.settings["dnd"] or not self.settings["bubbles"]:
            return
        message = self.study.exam_reminder()
        if message:
            self.speech(self.visible_pets()[-1], text=message, channel="scheduled")

    def study_phase(self, phase):
        self.end_scene()
        for pet in self.visible_pets():
            self.set_pose(pet, "study" if phase == "focus" else "sit" if phase == "break" else "idle")
        if phase in ("focus", "break"):
            for i, pet in enumerate(self.visible_pets()):
                self.lines.append((time.monotonic() + i * 2.5, pet, self.quote(pet, phase), "scheduled"))

    def study_done(self, phase):
        if phase != "focus" or self.settings["hidden"] or self.settings["dnd"]:
            return
        if random.random() < 0.45 and self.photos():
            return
        if self.settings["mode"] == "both" and random.random() < 0.6:
            key = random.choice(("hug", "kiss", "dance"))
            event = next((e for e in self.events if e["id"] == key), None)
            if event and self.trigger_event(event, manual=True):
                return
        for pet in self.visible_pets():
            self.set_pose(pet, "jump", 2.5)
            self.speech(pet, "reward", channel="scheduled")

    def fictional_call(self):
        pet = self.visible_pets()[-1]
        self.end_scene()
        self.companion_resume = time.monotonic() + 4.5
        self.set_pose(pet, "phone", 4.5)
        self.speech(pet, "call")

    def tray_action(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.toggle("hidden")

    def rebuild_tray(self):
        old = self.tray_menu
        self.tray_menu = self.make_menu(self.visible_pets()[0])
        self.tray.setContextMenu(self.tray_menu)
        if old is not None:
            old.deleteLater()

    def show_menu(self, pos, pet):
        if pet not in PETS:
            pet = self.visible_pets()[0]
        if self.popup is not None:
            self.popup.close()
            self.popup.deleteLater()
        self.popup = self.make_menu(pet)
        self.popup.popup(pos)

    def make_menu(self, pet):
        menu = QMenu("兔鹿小屋")
        if self.settings["hidden"]:
            entry(menu, "恢复桌宠", lambda: self.toggle("hidden"))
        entry(menu, "免打扰模式", lambda: self.toggle("dnd"), self.settings["dnd"])
        menu.addSeparator()
        duo = menu.addMenu("双人互动")
        duo.setEnabled(self.settings["mode"] == "both" and not self.settings["hidden"])
        entry(duo, "随机互动一下", lambda: self.trigger_event(manual=True))
        duo.addSeparator()
        for event in self.events:
            action = entry(duo, event["title"], lambda e=event: self.trigger_event(e, manual=True))
            action.setEnabled(len(self.settings["discovered"]) >= event.get("unlock", 0))
        touch = menu.addMenu(f"与{NAMES[pet]}玩")
        touch.setEnabled(not self.settings["hidden"])
        for label, kind in (("摸摸头", "pet"), ("戳一下", "poke"), ("送零食", "treat"),
                            ("送小花", "flower"), ("打招呼", "greet")):
            entry(touch, label, lambda k=kind: self.pet_action(pet, k))
        if pet == PETS[0]:
            entry(touch, "找小黄鸭", lambda: self.pet_action(pet, "duck"))
        entry(touch, "阿爸来电 · 娃娃小剧场", self.fictional_call)
        expressions = entry(menu, "表情盒", lambda: self.open_expressions(pet))
        expressions.setEnabled(not self.settings["hidden"])
        menu.addSeparator()
        entry(menu, "学习番茄钟", self.study.open_timer)
        entry(menu, "学习记录", self.study.open_history)
        entry(menu, "兔喵鸭和乌拉鹿的衣橱", self.wardrobe.open_wardrobe)
        entry(menu, "小道具", lambda: self.props.open(self.show_dialog, pet))
        photos = menu.addMenu("照片彩蛋")
        for key, label in (("auto", "随机举照片"), ("solo", "单人照 · 高清"),
                           ("duo_hd", "双人照 · 高清"), ("separate", "各举一张单人照")):
            action = entry(photos, label, lambda k=key: self.photos(True, k))
            action.setEnabled(not self.settings["hidden"] and (key != "separate" or self.settings["mode"] == "both"))
        entry(menu, "彩蛋图鉴", self.open_codex)
        entry(menu, "设置…", self.open_settings)
        menu.addSeparator()
        if not self.settings["hidden"] and self.tray.isVisible():
            entry(menu, "隐藏桌宠", lambda: self.toggle("hidden"))
        entry(menu, "退出兔鹿小屋", self.app.quit)
        return menu

    def set_frequency(self, key):
        self.settings["frequency"] = key
        self.next_event = time.monotonic() + (8 if key == "high" else 20)
        self.save()
        self.rebuild_tray()

    def open_codex(self):
        dialog = QDialog()
        dialog.setWindowTitle("兔鹿小屋 · 彩蛋图鉴")
        dialog.resize(375, 410)
        layout = QVBoxLayout(dialog)
        title = QLabel("彩蛋图鉴")
        title.setProperty("hero", True)
        layout.addWidget(title)
        found = self.settings["discovered"]
        layout.addWidget(QLabel(f"已发现 {sum(e['id'] in found for e in self.events)} / {len(self.events)}"))
        listing = QListWidget()
        for e in self.events:
            count = found.get(e["id"], 0)
            text = f"{e['title']}  ·  {count} 次" if count else (
                "？？？  ·  隐藏彩蛋" if e.get("unlock") else f"{e['title']}  ·  待发现")
            listing.addItem(text)
        layout.addWidget(listing)
        self.show_dialog(dialog)

    def autorun(self, enabled=None):
        if sys.platform != "win32":
            return False
        run = QSettings(r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run",
                        QSettings.Format.NativeFormat)
        command = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{Path(__file__).resolve()}"'
        command += f' --data-dir "{self.root.resolve()}"'
        if enabled is None:
            return run.value("NyangBam", "") == command
        if enabled:
            run.setValue("NyangBam", command)
        else:
            run.remove("NyangBam")
        run.sync()
        return run.status() == QSettings.Status.NoError

    def open_settings(self, tab=None):
        return open_preferences(self, tab)

    def preview_bubble(self):
        self.speech(self.visible_pets()[0], text="嗨，我在这里陪你～", channel="preview")

    def change_setting(self, key, value):
        self.settings[key] = value
        if key == "speech_frequency":
            cadence = DAILY_SPEECH.get(value)
            if cadence:
                self.next_speech = time.monotonic() + cadence[0]
        if key.startswith(("stroll_", "bounds")):
            for pet, motion in self.motions.items():
                if key == "bounds" or key.endswith(pet):
                    motion.target = None
        self.save()

    def open_dialogue(self):
        from PySide6.QtWidgets import QFileDialog, QPlainTextEdit

        dialog = QDialog()
        dialog.setWindowTitle("兔鹿小屋 · 语录")
        dialog.resize(700, 460)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("每行填写 语言|角色|场景|台词。* 代表双角色通用。"))
        editor = QPlainTextEdit()
        source = self.dialogue_path if self.dialogue_path.is_file() else BASE / "data" / "dialogues.txt"
        editor.setPlainText(source.read_text(encoding="utf-8-sig"))
        layout.addWidget(editor)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        import_button = QPushButton("导入文本")
        save_button = QPushButton("保存语录")
        buttons.addWidget(import_button)
        buttons.addWidget(save_button)

        def import_data():
            file, _ = QFileDialog.getOpenFileName(dialog, "导入", "", "UTF-8 文本 (*.txt)")
            if file:
                try:
                    editor.setPlainText(Path(file).read_text(encoding="utf-8-sig"))
                except (OSError, UnicodeError) as error:
                    QMessageBox.warning(dialog, "导入失败", str(error))

        def save_data():
            data = editor.toPlainText()
            for i, line in enumerate(data.splitlines(), 1):
                if line.strip() and not line.lstrip().startswith("#"):
                    if len(line.split("|", 3)) != 4 or not all(s.strip() for s in line.split("|", 3)):
                        QMessageBox.warning(dialog, "语录格式", f"请检查第 {i} 行。")
                        return
            try:
                self.dialogue_path.write_text(data, encoding="utf-8")
            except OSError as error:
                QMessageBox.warning(dialog, "保存失败", str(error))
                return
            self.load_dialogue()
            dialog.accept()

        import_button.clicked.connect(import_data)
        save_button.clicked.connect(save_data)
        self.show_dialog(dialog)


def data_home():
    launcher = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else BASE
    for folder in (launcher, launcher.parent) if launcher.name.lower() == "dist" else (launcher,):
        if (folder / "portable.flag").is_file():
            return folder / "userdata"
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "NyangBam"
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    app = QApplication([sys.argv[0]])
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("NyangBam")
    app.setApplicationDisplayName("兔鹿小屋")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(THEME)
    root = args.data_dir or data_home()
    root.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(root / "cottage.lock"))
    if not lock.tryLock(0):
        if not args.smoke:
            QMessageBox.information(None, "兔鹿小屋", "小屋已经开着啦。你可以从任务栏右下角的托盘找我们。")
        return 1
    cottage = Cottage(app, root, tray=not args.smoke)
    app.setWindowIcon(cottage.icon())
    if args.smoke:
        if any(cottage.sprites.frame(p, "idle", 0).isNull() for p in PETS):
            return 2
        QTimer.singleShot(1200, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
