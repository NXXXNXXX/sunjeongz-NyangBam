import os
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QMouseEvent
from PySide6.QtWidgets import QApplication, QSpinBox

from click_emoji import EMOJI_KEYS
from main import CLICK_REACTIONS, Cottage, EXPRESSIONS, PETS
from wardrobe import Wardrobe


class CottageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.cottage = Cottage(self.app, Path(self.dir.name), tray=False)
        self.cottage.timer.stop()

    def tearDown(self):
        self.cottage.clear_speech()
        self.cottage.clear_clicks()
        self.cottage.companion.stop()
        self.cottage.study.end()
        for w in self.cottage.windows.values():
            w.close()
        self.cottage.tray.deleteLater()
        self.app.aboutToQuit.disconnect(self.cottage.finish)
        self.dir.cleanup()

    def test_mode_switch_preserves_focus_and_window_behavior(self):
        c = self.cottage
        self.assertTrue(all(c.windows[p].isVisible() for p in PETS))
        self.assertTrue(c.windows[PETS[0]].windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus)
        c.study.start(25)
        deadline = c.study.seconds_left
        c.set_mode(PETS[1])
        self.assertFalse(c.windows[PETS[0]].isVisible())
        self.assertTrue(c.windows[PETS[1]].isVisible())
        self.assertEqual(c.study.phase, "focus")
        self.assertLessEqual(abs(deadline - c.study.seconds_left), 1)
        c.set_mode("both")
        c.toggle("hidden")
        self.assertFalse(any(w.isVisible() for w in c.windows.values()))
        c.toggle("hidden")
        self.assertTrue(all(c.windows[p].isVisible() for p in PETS))

    def test_duo_approach_play_discover_and_resume(self):
        c = self.cottage
        event = next(e for e in c.events if e["id"] == "hug")
        self.assertTrue(c.trigger_event(event, manual=True))
        self.assertFalse(c.trigger_event(event, manual=True))
        now = c.scene["at"]
        c.advance_scene(now, 0.08)
        self.assertTrue(c.windows["scene"].isVisible())
        self.assertEqual(c.settings["discovered"]["hug"], 1)
        self.assertFalse(c.sprites.frame("scene", "hug", 0).isNull())
        c.advance_scene(c.scene["ends"], 0.08)
        self.assertFalse(c.windows["scene"].isVisible())
        self.assertTrue(all(c.windows[p].isVisible() for p in PETS))

    def test_shared_scarf_draws_one_connected_scarf_and_keeps_outfits(self):
        c = self.cottage
        c.set_zoom(1)
        c.wardrobe.load_look("合照同款 · 黑金学院服")
        equipped = {pet: dict(c.wardrobe.catalog["equipped"][pet]) for pet in PETS}
        event = next(event for event in c.events if event["id"] == "shared_scarf")
        self.assertTrue(c.trigger_event(event, manual=True))
        stage = c.windows["scene"]
        at = c.scene["at"]
        c.advance_scene(at, 0.08)
        self.assertTrue(stage.isVisible())
        self.assertTrue(c.scene["live"])
        self.assertEqual(stage.grab().toImage().pixelColor(80, 76).alpha(), 0)
        c.advance_scene(at + 3.0, 0.08)
        yarn = stage.grab().toImage().pixelColor(80, 76)
        self.assertEqual(stage.index, 30)
        self.assertEqual(yarn.alpha(), 255)
        self.assertGreater(yarn.red(), yarn.blue())
        c.end_scene()
        self.assertEqual(c.wardrobe.catalog["equipped"], equipped)
        self.assertTrue(all(c.windows[pet].isVisible() for pet in PETS))

    def test_mouse_clicks_show_one_click_through_emoji_without_dialogue(self):
        c = self.cottage
        pet = PETS[0]
        window = c.windows[pet]
        local = QPointF(60, 63)
        global_pos = QPointF(window.mapToGlobal(local.toPoint()))

        def event(kind, buttons):
            return QMouseEvent(kind, local, global_pos, Qt.MouseButton.LeftButton,
                               buttons, Qt.KeyboardModifier.NoModifier)

        for press_kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            QApplication.sendEvent(window, event(press_kind, Qt.MouseButton.LeftButton))
            QApplication.sendEvent(window, event(QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton))
        popup = c.emoji_pops[pet]
        self.assertTrue(popup.isVisible())
        self.assertTrue(popup.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        self.assertIn(c.clicks[pet][2], dict(CLICK_REACTIONS[pet][1]))
        self.assertEqual(c.clicks[pet][1], 2)
        self.assertFalse(c.bubbles[pet].isVisible())
        self.assertTrue(c.begin_drag(pet))
        self.assertFalse(popup.isVisible())
        window.move(-10000, -10000)
        c.end_drag(pet)
        self.assertTrue(c.area(window.geometry().center()).contains(window.geometry().center()))

    def test_click_streaks_escalate_separately_and_reset_after_pause(self):
        c = self.cottage
        bunny, deer = PETS
        c.toggle("dnd")
        now = time.monotonic()
        c.tap_pet(bunny, now=now)
        c.tap_pet(deer, now=now)
        self.assertIn(c.clicks[bunny][2], dict(CLICK_REACTIONS[bunny][0]))
        self.assertIn(c.clicks[deer][2], dict(CLICK_REACTIONS[deer][0]))
        self.assertNotEqual(CLICK_REACTIONS[bunny][0].keys(), CLICK_REACTIONS[deer][0].keys())
        first_popup = c.emoji_pops[bunny]
        for i in range(1, 6):
            c.tap_pet(bunny, now=now+i*0.2)
        self.assertIs(c.emoji_pops[bunny], first_popup)
        self.assertIn(c.clicks[bunny][2], dict(CLICK_REACTIONS[bunny][2]))
        self.assertEqual(c.clicks[deer][1], 1)
        c.tap_pet(bunny, now=now+2)
        self.assertEqual(c.clicks[bunny][1], 1)
        self.assertFalse(any(bubble.isVisible() for bubble in c.bubbles.values()))
        c.set_mode(deer)
        self.assertFalse(first_popup.isVisible())

    def test_click_pools_and_drag_lines_rotate_without_replacement(self):
        c = self.cottage
        for pet in PETS:
            for tier in CLICK_REACTIONS[pet]:
                self.assertEqual(len(tier), 9)
                self.assertTrue(tier.keys() <= EMOJI_KEYS)
                self.assertTrue(set(tier.values()) <= EXPRESSIONS.keys())
            now = time.monotonic()
            chosen = []
            for i in range(10):
                c.tap_pet(pet, now=now + i)
                chosen.append(c.clicks[pet][2])
            self.assertEqual(len(set(chosen[:9])), 9)
            self.assertNotEqual(chosen[8], chosen[9])
            for category in ("drag", "land", "pet", "poke", "treat", "flower", "greet", "call"):
                lines = [c.quote(pet, category) for _ in range(11)]
                self.assertEqual(len(set(lines[:10])), 10, category)
                self.assertNotEqual(lines[9], lines[10])

    def test_right_click_menu_switches_do_not_disturb(self):
        c = self.cottage
        menu = c.make_menu(PETS[0])
        action = next(action for action in menu.actions() if action.text() == "免打扰模式")
        self.assertTrue(action.isCheckable())
        self.assertFalse(action.isChecked())
        action.trigger()
        self.assertTrue(c.settings["dnd"])
        self.assertTrue(action.isChecked())
        action.trigger()
        self.assertFalse(c.settings["dnd"])

    def test_photo_reference_pair_is_equipped_on_first_launch_only(self):
        wardrobe = self.cottage.wardrobe
        self.assertEqual(wardrobe.catalog["equipped"][PETS[0]]["outfit"], "starter_cosplay_blue_patrol_tonyangduck")
        self.assertEqual(wardrobe.catalog["equipped"][PETS[1]]["outfit"], "starter_forest_tie_urakbam")
        wardrobe.remove(PETS[0])
        restored = Wardrobe(Path(self.dir.name), wardrobe.assets, lambda: None, outfits_only=True)
        restored.apply_requested_look()
        self.assertEqual(restored.catalog["equipped"][PETS[0]], {})
    def test_local_photo_is_held_and_dismissed_on_mode_change(self):
        c = self.cottage
        photo = QImage(90, 65, QImage.Format.Format_RGB32)
        photo.fill(QColor("#edbabb"))
        c.study.choose_photos = lambda mode, variant: [("both", photo)]
        self.assertTrue(c.photos(manual=True, variant="duo"))
        self.assertTrue(c.cards[PETS[0]].isVisible())
        self.assertEqual(c.cards[PETS[0]].owners, PETS)
        self.assertTrue(all(c.motions[pet].pose == "photo" for pet in PETS))
        c.set_mode(PETS[1])
        self.assertFalse(c.cards[PETS[0]].isVisible())

    def test_original_ear_order_and_expression_wardrobe(self):
        c = self.cottage
        for pet in PETS:
            window = c.windows[pet]
            window.show_frame("walk", 0, True)
            self.assertEqual(window.flipped, pet == PETS[1])
            self.assertTrue(all(len(c.sprites.files(pet, pose)) == 4 for pose in EXPRESSIONS))
        wardrobe = c.wardrobe
        self.assertGreaterEqual(len(wardrobe.catalog["looks"]), 16)
        look = next(iter(wardrobe.catalog["looks"]))
        wardrobe.load_look(look)
        for pet in PETS:
            item = wardrobe.catalog["equipped"][pet]["outfit"]
            self.assertTrue(wardrobe._image_file(item, wardrobe.catalog["items"][item]["frames"]["sit"][0]).is_file())
            c.pet_expression(pet, "expr_flutter")
            self.assertEqual(c.motions[pet].pose, "expr_flutter")

    def test_sound_activity_and_hourly_quiet(self):
        c = self.cottage
        c.companion.change("audio", True)
        c.companion.change("action", "feet")
        c.companion.meter.sample = lambda _: 0.2
        c.companion.meter.close = lambda: None
        now = time.monotonic()
        self.assertFalse(c.advance_companions(now, False))
        self.assertTrue(c.advance_companions(now + 0.23, False))
        self.assertTrue(all(c.windows[pet].gesture[0] == "feet" for pet in PETS))
        self.assertEqual(c.windows[PETS[0]].gesture[2], "studio")
        self.assertFalse(c.advance_companions(now + 0.4, True))
        self.assertTrue(all(not c.windows[pet].gesture[0] for pet in PETS))
        c.toggle("dnd")
        c.companion.change("headphones_tonyangduck", "silver")
        c.companion.change("headphones_urakbam", "wired")
        c.advance_companions(now + 0.7, False)
        self.assertTrue(c.advance_companions(now + 0.9, False))
        self.assertEqual(c.windows[PETS[0]].gesture, ("feet", c.windows[PETS[0]].gesture[1], "silver"))
        self.assertEqual(c.windows[PETS[1]].gesture[2], "wired")
        c.companion.change("audio_dnd", False)
        self.assertFalse(c.advance_companions(now + 1.2, False))
        c.companion.change("clock", True)
        self.assertEqual(c.companion.hourly(now, local=datetime(2026, 12, 1, 13)), 13)
        self.assertIsNone(c.companion.hourly(now + 2, local=datetime(2026, 12, 1, 13, 0, 2)))
        self.assertIsNone(c.companion.hourly(now + 4, True, local=datetime(2026, 12, 1, 14)))

    def test_settings_window_separates_manual_and_automatic_bubbles(self):
        c = self.cottage
        pet = PETS[0]
        settings = c.open_settings("speech")
        self.addCleanup(settings.close)
        self.assertEqual(settings.tabs.currentIndex(), 1)
        self.assertIs(c.open_settings("companion"), settings)
        self.assertEqual(settings.tabs.currentIndex(), 2)
        settings.findChild(QSpinBox, "bubble_seconds").setValue(7)
        self.assertEqual(c.settings["bubble_seconds"], 7)
        c.toggle("bubbles")
        c.speech(pet, "daily", channel="automatic")
        self.assertFalse(c.bubbles[pet].isVisible())
        c.speech(pet, text="我在这里", channel="manual")
        self.assertTrue(c.bubbles[pet].isVisible())
        c.change_setting("bubble_typewriter", False)
        c.preview_bubble()
        self.assertEqual(c.bubbles[pet].ends - c.bubbles[pet].started, 7)
        self.assertEqual(c.bubbles[pet].characters, len(c.bubbles[pet].text))


if __name__ == "__main__":
    unittest.main()
