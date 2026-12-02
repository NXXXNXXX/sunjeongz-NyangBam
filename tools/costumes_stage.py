"""Original 96 × 96 wardrobe overlays for the two idle sprite silhouettes."""

from PIL import Image, ImageDraw


class Suit:
    """Draw in character-centred coordinates on a transparent pixel canvas."""

    def __init__(self, pet):
        self.bunny = pet == "tonyangduck"
        self.cx = 46 if self.bunny else 48
        self.image = Image.new("RGBA", (96, 96))
        self.d = ImageDraw.Draw(self.image)

    def points(self, points):
        return [(self.cx + x, y) for x, y in points]

    def poly(self, points, color, border=None):
        self.d.polygon(self.points(points), fill=color, outline=border)

    def line(self, points, color, width=1):
        self.d.line(self.points(points), fill=color, width=width)

    def box(self, x, y, w, h, color):
        self.d.rectangle((self.cx + x, y, self.cx + x + w - 1, y + h - 1), fill=color)

    def star(self, x, y, color):
        self.box(x, y - 2, 1, 5, color)
        self.box(x - 2, y, 5, 1, color)

    def sleeves(self, color, border, shadow, cuff, short=False):
        if self.bunny:
            for sign in (-1, 1):
                arm = [(sign * 9, 64), (sign * 14, 63), (sign * 17, 67), (sign * 17, 72),
                       (sign * 14, 75), (sign * 9, 73)]
                self.poly(arm, color, border)
                self.line([(sign * 16, 68), (sign * 16, 72), (sign * 14, 74)], shadow)
                self.line([(sign * 10, 72), (sign * 14, 73), (sign * 16, 71)], cuff)
                if short:
                    self.box(sign * 13 - 1, 72, 2, 1, border)
        else:
            for sign in (-1, 1):
                arm = [(sign * 9, 63), (sign * 15, 62), (sign * 20, 67), (sign * 22, 71),
                       (sign * 20, 74), (sign * 16, 73), (sign * 11, 69)]
                self.poly(arm, color, border)
                self.line([(sign * 18, 67), (sign * 21, 71), (sign * 20, 73)], shadow)
                self.line([(sign * 18, 70), (sign * 20, 71), (sign * 19, 73)], cuff)
                if short:
                    self.box(sign * 20 - 1, 71, 2, 1, border)

    def legs(self, left, right, border, seam, boot=None):
        for sign, color in ((-1, left), (1, right)):
            hip = 13 if self.bunny else 14
            toe_y = 88 if self.bunny else 89
            self.poly([(sign * 1, 77), (sign * hip, 77), (sign * hip, toe_y - 3),
                       (sign * (hip - 3), toe_y), (sign * 4, toe_y), (sign * 2, toe_y - 2)],
                      color, border)
            self.line([(sign * (hip - 2), 80), (sign * (hip - 2), toe_y - 4)], seam)
            if boot:
                self.poly([(sign * 2, toe_y - 3), (sign * (hip - 2), toe_y - 3),
                           (sign * (hip - 1), toe_y), (sign * (hip - 4), toe_y + 2),
                           (sign * 4, toe_y + 2)], boot, border)
                self.box(sign * 6 - 1, toe_y - 1, 3, 1, seam)


def jazz(pet):
    s = Suit(pet)
    if s.bunny:
        border, coat, shade, light, trim = "#472638", "#87485d", "#643349", "#aa6478", "#eeae72"
        trouser = "#453342"
    else:
        border, coat, shade, light, trim = "#343945", "#505769", "#3a4051", "#778291", "#f1c884"
        trouser = "#3c415b"
    ivory, under = ("#fff0dc", "#e3cebb") if s.bunny else ("#f6eee1", "#c9c8cd")
    s.legs(trouser, shade, border, light)
    s.sleeves(coat, border, shade, ivory)
    s.poly([(-12, 63), (-7, 61), (7, 61), (13, 64), (14, 72), (12, 78),
            (14, 84), (7, 86), (0, 81), (-7, 86), (-14, 84), (-12, 77), (-14, 69)],
           coat, border)
    s.poly([(-7, 62), (7, 62), (4, 73), (0, 80), (-4, 73)], ivory, under)
    s.poly([(-7, 62), (-11, 65), (-8, 68), (-11, 71), (-2, 79), (-4, 70)], light, border)
    s.poly([(7, 62), (11, 65), (8, 68), (11, 71), (2, 79), (4, 70)], light, border)
    s.poly([(-5, 64), (0, 66), (5, 64), (5, 68), (0, 67), (-5, 68)], shade, border)
    s.box(-1, 65, 3, 2, trim)
    s.line([(-11, 77), (-8, 79), (-10, 84)], shade)
    s.line([(11, 77), (8, 79), (10, 84)], shade)
    s.line([(7, 74), (10, 73)], ivory)
    for y in (72, 76, 80):
        s.box(-1, y, 2, 1, trim if y != 72 else shade)
    return s.image


def rock(pet):
    s = Suit(pet)
    if s.bunny:
        border, jacket, shadow, seam, accent = "#242033", "#423b53", "#312b43", "#827293", "#e7a3d1"
    else:
        border, jacket, shadow, seam, accent = "#22293b", "#394a66", "#2c364e", "#7c8eaa", "#aed0eb"
    metal = "#dcd0ed" if s.bunny else "#d1deed"
    s.legs(shadow, jacket, border, seam, border)
    s.sleeves(jacket, border, shadow, seam, short=True)
    s.poly([(-13, 65), (-8, 61), (-5, 63), (6, 63), (9, 61), (14, 65),
            (13, 72), (14, 79), (12, 84), (-13, 84), (-14, 80)], jacket, border)
    s.poly([(-6, 63), (-3, 64), (4, 64), (7, 63), (5, 82), (-5, 82)], shadow)
    s.poly([(-8, 61), (-11, 64), (-7, 71), (-5, 68)], seam, border)
    s.poly([(9, 61), (12, 64), (9, 71), (6, 68)], seam, border)
    s.line([(-6, 67), (-3, 74), (0, 83)], metal)
    for y, x in [(69, -5), (72, -4), (75, -3)]:
        s.box(x, y, 2, 1, shadow)
    s.box(-1, 80, 2, 2, metal)
    s.box(-11, 78, 4, 1, seam)
    s.box(7, 78, 4, 1, seam)
    s.line([(-11, 64), (-9, 63), (-8, 63)], accent)
    s.line([(9, 63), (11, 64)], accent)
    s.poly([(3, 69), (7, 69), (5, 73), (8, 73), (2, 78), (3, 74), (0, 74)], accent)
    s.line([(-13, 82), (-9, 82), (-7, 84), (-4, 84)], seam)
    s.box(9, 66, 1, 1, metal)
    s.box(-9, 66, 1, 1, metal)
    return s.image


def hanbok(pet):
    s = Suit(pet)
    border = "#673c54" if s.bunny else "#254d4d"
    first = ("#f5c1aa", "#d27c84", "#9a526e") if s.bunny else ("#c0d3aa", "#69a594", "#427b74")
    pale, cloth, shade = first
    gold = "#ffdfa0"
    if s.bunny:
        s.poly([(-9, 70), (9, 70), (14, 75), (17, 82), (17, 86), (13, 89),
                (6, 90), (-6, 90), (-13, 89), (-17, 86), (-17, 81), (-14, 75)],
               cloth, border)
        s.poly([(-9, 73), (-13, 84), (-10, 89), (-5, 89), (-5, 82), (-3, 74)], pale)
        s.poly([(8, 73), (8, 80), (11, 88), (14, 88), (15, 85), (12, 76)], shade)
        s.line([(-14, 86), (-11, 88), (11, 88), (14, 86)], gold)
    else:
        s.legs("#547c8e", "#648e9a", border, "#94aeb2")
        s.box(-11, 84, 6, 1, pale)
        s.box(6, 84, 6, 1, pale)
    s.sleeves(cloth, border, shade, pale)
    s.poly([(-11, 64), (-7, 61), (7, 61), (13, 65), (12, 72),
            (14, 76 if s.bunny else 81), (7, 77 if s.bunny else 83),
            (-8, 77 if s.bunny else 83), (-14, 75 if s.bunny else 80)],
           pale, border)
    s.poly([(-6, 62), (-2, 65), (5, 67), (13, 73), (12, 76 if s.bunny else 81),
            (2, 77 if s.bunny else 82), (-3, 74), (-2, 69), (-7, 65)], cloth)
    s.line([(-7, 62), (-3, 66), (2, 68), (10, 72)], "#ffefd7", 2)
    s.line([(7, 62), (5, 65), (2, 67)], "#ffefd7", 2)
    s.line([(-10, 75 if s.bunny else 80), (7, 75 if s.bunny else 80)], shade)
    s.poly([(2, 69), (5, 68), (9, 69), (7, 72), (4, 71), (0, 73), (-1, 72)], shade, border)
    s.line([(4, 71), (6, 73), (4, 80)], gold, 2)
    s.line([(5, 72), (8, 74), (9, 78)], gold)
    s.box(3, 70, 3, 1, gold)
    s.star(-8, 79, gold)
    s.box(-11, 81, 1, 1, pale)
    return s.image


def astronaut(pet):
    s = Suit(pet)
    border, suit, panel, shade = "#5b6279", "#f5edde", "#b3b8c1", "#cfd7da"
    accent = "#d57f81" if s.bunny else "#6fa9bc"
    bright = "#ffbb9f" if s.bunny else "#a1d4d4"
    s.legs(suit, shade, border, panel, "#8795a6")
    s.sleeves(suit, border, panel, accent)
    s.poly([(-13, 65), (-9, 61), (9, 61), (14, 65), (13, 72), (14, 77), (12, 83),
            (-12, 83), (-14, 78), (-13, 70)], suit, border)
    s.poly([(-12, 67), (-9, 65), (-8, 74), (-10, 80), (-12, 78)], shade)
    s.poly([(12, 67), (9, 65), (9, 73), (11, 81), (12, 77)], shade)
    s.poly([(-12, 62), (-8, 60), (8, 60), (13, 63), (10, 66), (-9, 66)],
           panel, border)
    s.line([(-8, 61), (8, 61), (11, 63)], bright, 2)
    s.box(-7, 69, 14, 8, border)
    s.box(-6, 70, 12, 6, "#e7e7dc")
    s.box(-4, 71, 5, 3, accent)
    s.box(3, 71, 2, 1, "#ebaa53")
    s.box(3, 73, 2, 1, "#69aaa3")
    s.line([(-10, 79), (10, 79), (11, 80)], accent, 2)
    s.box(-2, 78, 5, 4, border)
    s.box(-1, 79, 3, 2, bright)
    s.star(-10, 68, bright)
    return s.image


def captain(pet):
    s = Suit(pet)
    ink, navy, dark, mid = "#26364c", "#476179", "#30455e", "#68849a"
    cream, gold, signal = "#fff0d3", "#e9b56a", "#bc7463"
    top, shade = (navy, dark) if s.bunny else ("#eee0c7", "#c9b899")
    s.legs(dark, navy, ink, mid)
    s.sleeves(top, ink, shade, gold)
    s.poly([(-13, 64), (-8, 61), (8, 61), (14, 65), (12, 69), (14, 83),
            (12, 86), (-12, 86), (-14, 82), (-12, 70)], top, ink)
    s.poly([(-7, 61), (7, 61), (6, 65), (1, 69), (-3, 68)], cream, shade)
    s.poly([(-8, 62), (-12, 65), (-9, 69), (-5, 69), (1, 75), (-2, 69)], shade, ink)
    s.poly([(8, 62), (11, 65), (8, 68), (10, 70), (2, 75), (4, 69)], shade, ink)
    s.line([(-1, 63), (2, 63), (3, 68), (0, 70), (-2, 68)], signal, 2)
    s.line([(-11, 64), (-9, 63), (-7, 63)], gold, 2)
    s.line([(8, 63), (11, 64)], gold, 2)
    for y in (74, 78, 82):
        s.box(-5, y, 2, 2, gold)
        s.box(4, y, 2, 2, gold)
    s.line([(-12, 85), (12, 85)], shade)
    s.line([(8, 72), (11, 72)], gold)
    hat = cream if s.bunny else "#fff5df"
    s.poly([(-9, 30), (-6, 26), (6, 26), (10, 30), (8, 33), (-8, 33)], hat, ink)
    s.poly([(-10, 31), (10, 31), (12, 33), (10, 35), (-6, 35), (-10, 33)], navy, ink)
    s.box(-1, 28, 3, 3, gold)
    s.box(0, 27, 1, 5, gold)
    return s.image


THEMES = [
    ("late_jazz", "晚场爵士礼服", jazz),
    ("midnight_rock", "午夜摇滚乐队", rock),
    ("lantern_hanbok", "花灯韩服", hanbok),
    ("moon_crew", "月球小队宇航服", astronaut),
    ("sea_captain", "海风船长制服", captain),
]
