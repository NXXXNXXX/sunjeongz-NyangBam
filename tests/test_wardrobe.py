import json
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from wardrobe import Wardrobe, read_source


PROJECT = Path(__file__).resolve().parents[1]
PET = "tonyangduck"


class WardrobeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.png = self.root / "帽子.png"
        image = QImage(8, 8, QImage.Format.Format_RGBA8888)
        image.fill(QColor("transparent"))
        image.setPixelColor(4, 4, QColor("#d43d58"))
        self.assertTrue(image.save(str(self.png)))
        self.wardrobe = Wardrobe(self.root, PROJECT / "assets", lambda: None)

    def test_import_wear_restore_and_export(self):
        source = read_source([self.png])
        fit = {PET: {"x": 2, "y": 3, "scale": 1, "rotation": 0, "layer": 70}}
        item_id = self.wardrobe.import_costume(source, "草莓帽", "both", "hat", fit)
        with self.assertRaisesRegex(ValueError, "已经有"):
            self.wardrobe.import_costume(source, "同一张图", "both", "hat", fit)
        self.wardrobe.wear(PET, item_id)
        self.wardrobe.save_look("出门去")
        self.wardrobe.remove(PET)
        restored = Wardrobe(self.root, PROJECT / "assets", lambda: None)
        restored.load_look("出门去")
        self.assertEqual(restored.catalog["equipped"][PET]["hat"], item_id)

        bundle = self.root / "服装包.zip"
        restored.export(item_id, bundle)
        round_trip = read_source([bundle])
        self.assertEqual(round_trip.manifest["name"], "草莓帽")
        self.assertEqual(round_trip.manifest["fit"], fit)
        self.assertEqual(round_trip.frames, source.frames)

        canvas = QImage(96, 96, QImage.Format.Format_RGBA8888)
        canvas.fill(QColor("transparent"))
        painter = QPainter(canvas)
        restored.paint(painter, PET, "idle", 0, {"head": [40, 20]}, True)
        painter.end()
        self.assertEqual(canvas.pixelColor(42, 19), QColor("#d43d58"))

    def test_zip_rejects_traversal_and_absolute_paths(self):
        for unsafe in ("../outside.png", "C:/outside.png", "frames\\outside.png", "/outside.png"):
            with self.subTest(path=unsafe):
                bundle = self.root / "test.zip"
                with zipfile.ZipFile(bundle, "w") as archive:
                    archive.writestr("manifest.json", json.dumps({"version": 1, "frames": {"idle": ["good.png"]}}))
                    archive.writestr("good.png", self.png.read_bytes())
                    entry = zipfile.ZipInfo("unsafe.png")
                    entry.filename = unsafe
                    archive.writestr(entry, self.png.read_bytes())
                with self.assertRaisesRegex(ValueError, "不安全"):
                    read_source([bundle])

    def test_transparency_is_required(self):
        solid = self.root / "solid.png"
        image = QImage(12, 10, QImage.Format.Format_RGBA8888)
        image.fill(QColor("red"))
        self.assertTrue(image.save(str(solid)))
        with self.assertRaisesRegex(ValueError, "透明"):
            read_source([solid])

    def test_fitted_outfit_masks_underlying_pixels_and_exports_intact(self):
        alpha = QImage(96, 96, QImage.Format.Format_RGBA8888)
        alpha.fill(QColor("transparent"))
        alpha.setPixelColor(31, 72, QColor("black"))
        mask = self.root / "mask.png"
        alpha.save(str(mask))
        source_zip = self.root / "fitted.zip"
        with zipfile.ZipFile(source_zip, "w") as archive:
            archive.writestr("manifest.json", json.dumps({
                "version": 1, "name": "贴身套装", "target": PET, "category": "outfit",
                "frames": {"idle": ["outfit.png"]}, "cutouts": {"idle": ["mask.png"]},
            }))
            archive.writestr("outfit.png", self.png.read_bytes())
            archive.writestr("mask.png", mask.read_bytes())
        source = read_source([source_zip])
        item = self.wardrobe.import_costume(source, "贴身套装", PET, "outfit", {})
        self.wardrobe.wear(PET, item)
        body = QPixmap(96, 96)
        body.fill(QColor("#736881"))
        dressed = self.wardrobe.body_for(body, PET, "idle", 0)
        self.assertEqual(dressed.toImage().pixelColor(31, 72).alpha(), 0)
        self.assertEqual(dressed.toImage().pixelColor(35, 72), QColor("#736881"))
        self.assertEqual(body.toImage().pixelColor(31, 72), QColor("#736881"))
        self.wardrobe.remove(PET)
        self.assertEqual(self.wardrobe.body_for(body, PET, "idle", 0).cacheKey(), body.cacheKey())
        package = self.root / "roundtrip.zip"
        self.wardrobe.export(item, package)
        self.assertEqual(read_source([package]).cutouts, source.cutouts)

    def test_starter_update_replaces_frames_but_keeps_equipped_and_favorite(self):
        starter = json.loads((PROJECT / "assets" / "starter_wardrobe" / "catalog.json").read_text("utf-8"))
        self.assertGreaterEqual(starter["version"], 2)
        selected = "starter_gummy_sleep_tonyangduck"
        removed = next(item for item in starter.get("legacy_items", starter["items"]) if item != selected)
        saved = self.wardrobe.catalog
        saved["starter_version"] = 1
        saved.pop("starter_items", None)
        saved["items"].pop(removed, None)
        saved["items"][selected]["frames"] = {"idle": ["obsolete.png"]}
        saved["items"][selected]["favorite"] = True
        saved["equipped"][PET] = {"outfit": selected}
        self.wardrobe.catalog_file.write_text(json.dumps(saved), "utf-8")
        restored = Wardrobe(self.root, PROJECT / "assets", lambda: None).catalog
        self.assertEqual(restored["items"][selected]["frames"], starter["items"][selected]["frames"])
        self.assertEqual(restored["items"][selected]["cutouts"], starter["items"][selected]["cutouts"])
        self.assertTrue(restored["items"][selected]["favorite"])
        self.assertEqual(restored["equipped"][PET]["outfit"], selected)
        self.assertNotIn(removed, restored["items"])
        new_outfits = set(starter["items"]) - set(starter.get("legacy_items", starter["items"]))
        self.assertTrue(new_outfits <= restored["items"].keys())
        self.assertGreaterEqual(len(restored["looks"]), 34)


if __name__ == "__main__":
    unittest.main()
