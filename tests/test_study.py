import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from study import Study, TONY, URAK


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.settings_file = self.root / 'settings.json'
        self.events = []
        self.settings = {'mode': 'both', 'dnd': True}
        self.now = 0.0
        clock = SimpleNamespace(monotonic=lambda: self.now, time=lambda: 1790000000.0 + self.now)
        clock_patch = patch('study.time', clock)
        clock_patch.start()
        self.addCleanup(clock_patch.stop)
        self.study = self.make_study(self.settings)

    def make_study(self, settings):
        def save():
            self.settings_file.write_text(json.dumps(settings), encoding='utf-8')

        service = Study(self.root, settings, save, lambda phase: self.events.append(('phase', phase)),
                        lambda phase: self.events.append(('completed', phase)))
        self.addCleanup(lambda: service.timer.stop())
        return service

    def test_timer_pauses_restores_and_records_focus_before_break(self):
        self.study.options.update(task='韩语复习', cycle=True, long_every=1)
        self.study.start(1)
        self.now = 19
        self.study.toggle_pause()
        self.now = 31
        self.assertEqual(self.study.seconds_left, 41)
        self.settings['mode'] = TONY
        self.study.toggle_pause()
        self.now = 42
        self.study.timer.stop()
        before_completion = self.settings_file.read_text(encoding='utf-8')
        restored = self.make_study(json.loads(before_completion))
        self.assertEqual(restored.seconds_left, 30)
        self.now = 73
        restored._tick()
        self.assertEqual(restored.phase, 'break')
        self.assertTrue(restored.is_long_break)
        self.assertEqual(restored.seconds_left, 900)
        self.assertEqual(self.events[-2:], [('phase', 'break'), ('completed', 'focus')])
        saved = json.loads(restored.history_path.read_text(encoding='utf-8'))['sessions']
        self.assertEqual([(row['task'], row['seconds'], row['completed']) for row in saved], [('韩语复习', 60, True)])
        replay = self.make_study(json.loads(before_completion))
        replay._tick()
        self.assertEqual(len(replay.history), 1)

    def test_photo_cards_filter_visible_character_and_skip_invalid_files(self):
        for group, color in ((TONY, '#5a6b8a'), (URAK, '#efb491'), ('duo', '#d5808d')):
            path = self.root / group
            path.mkdir()
            self.study.photos[group] = str(path)
            (path / 'invalid.jpg').write_bytes(b'this is not a picture')
            image = QImage(360, 216, QImage.Format.Format_RGB32)
            image.fill(QColor(color))
            self.assertTrue(image.save(str(path / 'card.png')))
        self.study.photos.update(size=104, frame='poster', pixel_detail=12, style='pixel')
        [(owner, hd)] = self.study.choose_photos(TONY, 'hd')
        [(pixel_owner, pixel)] = self.study.choose_photos(TONY, 'pixel')
        self.assertEqual(owner, TONY)
        self.assertEqual(pixel_owner, TONY)
        self.assertEqual(hd.devicePixelRatio(), 2.0)
        self.assertEqual(hd.deviceIndependentSize().width(), 104)
        self.assertLess(hd.height(), hd.width())
        self.assertEqual(hd, pixel)
        self.assertEqual(hd.pixelColor(5, 5), QColor('#5a6b8a'))
        self.assertEqual(self.study.choose_photos(TONY, 'auto'), [(TONY, hd)])
        [(solo_owner, solo)] = self.study.choose_photos('both', 'solo')
        solo_colors = {TONY: QColor('#5a6b8a'), URAK: QColor('#efb491')}
        self.assertEqual(solo.pixelColor(5, 5), solo_colors[solo_owner])
        [(duo_owner, duo_hd)] = self.study.choose_photos('both', 'duo_hd')
        [(duo_pixel_owner, duo_pixel)] = self.study.choose_photos('both', 'duo_pixel')
        self.assertEqual((duo_owner, duo_pixel_owner), ('both', 'both'))
        self.assertEqual(duo_hd.size(), duo_pixel.size())
        self.assertEqual(duo_hd.pixelColor(5, 5), QColor('#d5808d'))
        self.assertEqual(duo_hd, duo_pixel)
        self.assertEqual(self.study.choose_photos(TONY, 'duo_hd'), [(TONY, duo_hd)])
        self.assertEqual([owner for owner, _ in self.study.choose_photos('both', 'duo')], ['both'])
        separate = self.study.choose_photos('both', 'separate')
        self.assertEqual([owner for owner, _ in separate], [TONY, URAK])
        self.assertTrue(all(image.pixelColor(5, 5) == solo_colors[owner] for owner, image in separate))
        self.study.photos[URAK] = str(self.root / 'missing')
        self.assertEqual(self.study.choose_photos(URAK), [])
        self.assertEqual(self.study.choose_photos('both', 'solo'), [(TONY, hd)])

    def test_photo_respects_exif_and_does_not_upscale_small_source(self):
        source = QImage(640, 360, QImage.Format.Format_RGB32)
        source.fill(QColor('#d18a7e'))
        filename = self.root / 'rotation.jpg'
        self.assertTrue(source.save(str(filename), 'JPEG'))
        # Insert EXIF orientation 6 (clockwise 90°) before the JPEG's image segments.
        tiff = struct.pack('<2sHIHHHIHI', b'II', 42, 8, 1, 274, 3, 1, 6, 0) + b'\0\0'
        marker = b'Exif\0\0' + tiff
        original = filename.read_bytes()
        filename.write_bytes(original[:2] + b'\xff\xe1' + struct.pack('>H', len(marker) + 2) + marker + original[2:])
        self.study.photos.update({TONY: str(self.root), 'size': 180, 'frame': 'poster'})
        [(owner, card)] = self.study.choose_photos(TONY)
        self.assertEqual(owner, TONY)
        self.assertLess(card.width(), card.height())
        self.assertEqual(card.devicePixelRatio(), 2.0)

        source = QImage(40, 20, QImage.Format.Format_RGB32)
        small = Study._decorate_photo(source, 180, 'poster')
        self.assertEqual((small.width(), small.height()), (44, 24))
        self.assertEqual(small.devicePixelRatio(), 1.0)

    def test_legacy_mosaic_preference_is_removed_from_settings_and_photo_panel(self):
        restored = self.make_study({'photos': {'style': 'pixel', 'pixel_detail': 8, 'size': 192}})
        self.assertNotIn('style', restored.photos)
        self.assertNotIn('pixel_detail', restored.photos)
        self.assertEqual(restored.photos['size'], 192)
        panel = restored.photo_settings_widget()
        self.addCleanup(panel.close)
        self.assertTrue(any('高清' in label.text() for label in panel.findChildren(QLabel)))
        self.assertFalse(any('拼豆' in label.text() for label in panel.findChildren(QLabel)))

    def test_timer_window_controls_use_the_same_session(self):
        self.study.open_timer()
        dialog = self.study._windows['timer']
        self.addCleanup(dialog.close)
        buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
        buttons['45 分钟'].click()
        buttons['开始专注'].click()
        self.assertEqual(self.study.seconds_left, 45 * 60)
        buttons['暂停'].click()
        self.assertFalse(self.study.running)
        self.assertEqual(buttons['暂停'].text(), '继续')
        buttons['暂停'].click()
        self.assertTrue(self.study.running)
        self.study.open_history()
        self.addCleanup(self.study._windows['history'].close)
        self.study.open_photos()
        self.addCleanup(self.study._windows['photos'].close)


if __name__ == '__main__':
    unittest.main()
