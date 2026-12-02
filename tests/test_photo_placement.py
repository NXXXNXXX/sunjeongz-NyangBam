import os
import time
import unittest
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from pet_window import PhotoCard


class PhotoPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_shrinks_to_stay_on_screen_and_keep_pet_clear(self):
        screen = QRect(-160, -20, 160, 160)
        pet = QRect(-160, -20, 160, 101)
        found = PhotoCard._placement(QSize(150, 100), screen, pet, [pet], False)
        self.assertIsNotNone(found)
        self.assertLess(found.width(), 150)
        self.assertAlmostEqual(found.width() / found.height(), 1.5, delta=0.04)
        self.assertTrue(screen.contains(found))
        self.assertFalse(pet.intersects(found))

    def test_returns_no_placement_when_pets_leave_no_legible_space(self):
        screen = QRect(0, 0, 120, 90)
        bunny = QRect(0, 0, 60, 70)
        deer = QRect(60, 0, 60, 70)
        self.assertIsNone(PhotoCard._placement(QSize(90, 65), screen, bunny, [bunny, deer], False))

    def test_two_visible_cards_remain_stable_and_do_not_intersect_either_pet(self):
        screen = QRect(0, 0, 390, 220)
        geometry = {"bunny": QRect(128, 89, 77, 90), "deer": QRect(207, 89, 77, 90)}
        windows = {pet: SimpleNamespace(isVisible=lambda: True, geometry=lambda r=r: r)
                   for pet, r in geometry.items()}
        cottage = SimpleNamespace(windows=windows, cards={}, area=lambda _: screen)
        cottage.cards = {pet: PhotoCard(cottage) for pet in windows}
        a, b = cottage.cards.values()
        try:
            image = QImage(92, 72, QImage.Format.Format_RGB32)
            image.fill(0xFFE3B7BD)
            b.open(image, ("deer",), 10)
            a.open(image, ("bunny",), 10)
            before = (a.geometry(), b.geometry())
            for card in (b, a, a, b):
                card.advance(time.monotonic())
                self.assertTrue(card.isVisible())
                self.assertTrue(screen.contains(card.geometry()))
                self.assertFalse(any(r.intersects(card.geometry()) for r in geometry.values()))
            self.assertEqual((a.geometry(), b.geometry()), before)
            self.assertFalse(a.geometry().intersects(b.geometry()))
        finally:
            for card in cottage.cards.values():
                card.dismiss()
                card.close()


if __name__ == "__main__":
    unittest.main()
