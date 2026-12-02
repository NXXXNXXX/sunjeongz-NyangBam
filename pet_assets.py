import json
from functools import lru_cache

from PySide6.QtGui import QPixmap

PETS = ("tonyangduck", "urakbam")
NAMES = dict(zip(PETS, ("兔喵鸭", "乌拉鹿")))
SCENE_SIZE = 160
EXPRESSIONS = {
    "expr_joy": "开心", "expr_laugh": "笑出声", "expr_pout": "气鼓鼓", "expr_sad": "委屈",
    "expr_cry": "掉眼泪", "expr_fond": "喜欢", "expr_flutter": "心动", "expr_think": "认真思考",
    "expr_surprise": "惊讶", "expr_shy": "害羞",
    "expr_wink": "眨一眼", "expr_smug": "得意偷笑", "expr_yawn": "犯困打哈欠", "expr_puzzled": "疑惑",
    "expr_sparkle": "星星眼", "expr_dizzy": "晕乎乎", "expr_blank": "呆住", "expr_panic": "慌慌张张",
    "expr_proud": "神气", "expr_kiss": "飞吻",
}


class Sprites:
    def __init__(self, root):
        self.root = root
        self.anchors_data = self.read(root / "anchors.json", {})
        for pet, expressions in self.read(root / "expression_anchors.json", {}).items():
            self.anchors_data.setdefault(pet, {}).update(expressions)

    @staticmethod
    def read(path, default):
        try:
            return json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return default

    @lru_cache(maxsize=128)
    def files(self, pet, pose):
        directory = (
            self.root / "interactions" / pose if pet == "scene"
            else self.root / "characters" / pet / pose
        )
        return tuple(sorted(directory.glob("*.png")))

    def resolve(self, pet, pose):
        if self.files(pet, pose):
            return pose
        return "idle"

    @staticmethod
    @lru_cache(maxsize=112)
    def load(path):
        return QPixmap(str(path))

    def frame(self, pet, pose, index):
        frames = self.files(pet, self.resolve(pet, pose))
        return self.load(frames[index % len(frames)]) if frames else QPixmap()

    def anchors(self, pet, pose, index):
        poses = self.anchors_data.get(pet, {})
        frames = poses.get(self.resolve(pet, pose), poses.get("idle", []))
        return frames[index % len(frames)] if frames else {}

    def frame_index(self, pet, pose, seconds, fps=8):
        count = len(self.files(pet, self.resolve(pet, pose)))
        return int(max(seconds, 0) * fps) % max(count, 1)
