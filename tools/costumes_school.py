"""Hand-drawn pixel outfits fitted to the original idle sprites."""

from PIL import Image, ImageDraw


class Canvas:
    def __init__(self, pet):
        self.deer = pet == "urakbam"
        self.dx = 2 if self.deer else 0
        self.image = Image.new("RGBA", (96, 96))
        self.draw = ImageDraw.Draw(self.image)

    def xy(self, point):
        return point[0] + self.dx, point[1]

    def poly(self, points, fill, edge=None):
        self.draw.polygon([self.xy(point) for point in points], fill=fill, outline=edge)

    def line(self, points, fill):
        self.draw.line([self.xy(point) for point in points], fill)

    def box(self, x1, y1, x2, y2, fill):
        self.draw.rectangle([self.xy((x1, y1)), self.xy((x2, y2))], fill=fill)

    def dots(self, points, fill):
        self.draw.point([self.xy(point) for point in points], fill=fill)

    def shirt(self, fill, edge, shade):
        if self.deer:
            self.poly([(32, 64), (36, 65), (33, 72), (27, 74), (25, 72), (27, 68)], shade, edge)
            self.poly([(58, 64), (62, 65), (66, 69), (67, 72), (63, 74), (59, 71)], shade, edge)
        self.poly([(36, 62), (41, 63), (50, 63), (55, 62), (59, 66), (57, 71), (58, 78),
                   (55, 81), (37, 81), (34, 78), (35, 71), (33, 67)], fill, edge)
        self.line([(35, 76), (37, 79), (54, 79), (57, 77)], shade)

    def hem(self, fill, edge, shade, flare=2, hem_y=85):
        self.poly([(36, 74), (55, 74), (58 + flare, hem_y - 3), (58 + flare, hem_y - 1),
                   (54, hem_y), (38, hem_y), (33 - flare, hem_y - 1), (33 - flare, hem_y - 3)],
                  fill, edge)
        self.line([(36, hem_y - 2), (55, hem_y - 2)], shade)

    def shoes(self, fill, edge, shine, boots=False):
        top = 82 if boots else 85
        for x in (34, 48):
            self.poly([(x + 1, top), (x + 9, top), (x + 10, 85), (x + 11, 88),
                       (x + 9, 90), (x + 1, 90), (x - 1, 88)], fill, edge)
            self.line([(x + 2, 87), (x + 5, 86)], shine)

    def bow(self, x, y, fill, edge, shine):
        self.poly([(x, y), (x - 5, y - 3), (x - 7, y - 2), (x - 7, y + 3), (x - 5, y + 4),
                   (x, y + 2), (x + 5, y + 4), (x + 7, y + 3), (x + 7, y - 2),
                   (x + 5, y - 3), (x, y)], fill, edge)
        self.box(x - 1, y, x + 1, y + 2, edge)
        self.dots([(x - 5, y), (x + 4, y)], shine)

    def duck(self, x, y, fill, edge):
        self.poly([(x, y), (x + 4, y), (x + 6, y + 2), (x + 6, y + 4), (x + 8, y + 4),
                   (x + 8, y + 6), (x + 6, y + 7), (x + 4, y + 9), (x - 2, y + 9),
                   (x - 4, y + 7), (x - 4, y + 5), (x - 2, y + 5), (x - 1, y + 2)],
                  fill, edge)
        self.box(x + 6, y + 5, x + 8, y + 6, "#e58b4a")
        self.dots([(x + 3, y + 3)], "#57372f")
        self.line([(x - 2, y + 7), (x + 1, y + 7)], "#fff4ab")


def sailor(pet):
    c = Canvas(pet)
    navy, shadow, border = "#435b7f", "#6383a4", "#293a55"
    white, shade = "#fff0da", "#c4d1dd"
    c.hem(navy, border, shadow, 2, 86)
    for x in (37, 42, 49, 54):
        c.line([(x, 78), (x - 1 if x < 46 else x + 1, 83)], border)
    c.line([(34, 84), (58, 84)], "#bdd7df")
    c.shirt(white, border, shade)
    c.poly([(35, 63), (40, 62), (46, 69), (51, 62), (56, 63), (58, 67), (47, 73), (43, 72),
            (34, 67)], navy, border)
    c.line([(36, 64), (45, 71), (46, 71), (56, 64)], "#d4e8e9")
    c.poly([(44, 72), (47, 72), (50, 77), (47, 79), (45, 76), (42, 79), (41, 76)], "#cb6670", "#8d4656")
    c.dots([(45, 74), (47, 74)], "#f6a49a")
    c.shoes("#3c4159", "#282b42", "#8493b3")
    c.poly([(35, 30), (38, 26), (42, 25), (51, 24), (55, 26), (57, 30), (53, 33),
            (39, 34), (35, 33)], white, border)
    c.poly([(36, 31), (53, 29), (58, 30), (55, 33), (39, 35), (36, 34)], navy, border)
    c.line([(39, 32), (54, 30)], shade)
    c.dots([(47, 28), (48, 28), (48, 27), (48, 29), (49, 28)], "#d6a563")
    return c.image


def duck_school(pet):
    c = Canvas(pet)
    edge, yellow, amber = "#9c6a4d", "#ffdf7d", "#dcaa53"
    c.shirt("#fff3cb", edge, "#edd599")
    c.hem("#8ab3c9" if c.deer else "#9cbfd0", "#567b95", "#7199b0", 0, 86)
    c.poly([(36, 64), (40, 64), (41, 70), (51, 70), (52, 64), (56, 64), (57, 76),
            (59, 81), (57, 85), (35, 85), (33, 82), (35, 77)], yellow, edge)
    c.line([(37, 65), (39, 71), (51, 71), (54, 65)], "#faedb1")
    c.dots([(39, 72), (53, 72)], "#a67d52")
    c.poly([(41, 76), (51, 76), (51, 82), (49, 84), (43, 84), (41, 82)], "#f5bc62", amber)
    c.poly([(45, 77), (48, 77), (49, 78), (49, 80), (47, 82), (43, 81), (43, 79)], "#fbea91")
    c.dots([(48, 79)], "#785141")
    c.line([(49, 80), (51, 80)], "#d9894c")
    c.shoes("#edb650", edge, "#ffe692")
    c.poly([(32, 34), (34, 30), (39, 26), (49, 25), (56, 27), (59, 31), (59, 34),
            (55, 36), (36, 37)], yellow, edge)
    c.line([(36, 32), (39, 29), (47, 28)], "#fff0ad")
    c.line([(35, 35), (56, 34)], amber)
    c.duck(48, 24, "#ffe598", edge)
    return c.image


def maid(pet):
    c = Canvas(pet)
    edge, dress, shine = "#302737", ("#604650" if c.deer else "#45435d"), "#8a748a"
    lace, shade = "#fff0e0", "#e2c6c7"
    c.shirt(dress, edge, shine)
    c.hem(dress, edge, shine, 4, 87)
    for x in (34, 38, 42, 46, 50, 54, 58):
        c.box(x, 85, x + 2, 86, lace)
    c.poly([(39, 64), (44, 66), (48, 66), (52, 64), (49, 72), (50, 75), (56, 80),
            (54, 84), (39, 84), (36, 81), (41, 75), (42, 72)], lace, shade)
    c.line([(39, 81), (41, 83), (52, 83), (54, 81)], "#dab6ba")
    c.dots([(40, 80), (43, 82), (46, 82), (49, 82), (52, 81)], "#c192a9")
    c.bow(46, 68, "#ba7286", "#733e59", "#eda8ab")
    c.shoes("#393347", edge, "#a797a9")
    c.poly([(29, 37), (31, 33), (35, 31), (39, 31), (42, 28), (50, 28), (53, 29),
            (57, 28), (61, 29), (63, 33), (59, 35), (52, 33), (45, 34), (38, 35), (32, 39)],
           lace, edge)
    c.line([(32, 35), (37, 34), (42, 32), (52, 31), (60, 32)], shade)
    c.dots([(35, 33), (40, 32), (45, 30), (50, 30), (56, 30), (60, 31)], "#c895ab")
    return c.image


def collegiate(pet):
    c = Canvas(pet)
    edge = "#493a48" if c.deer else "#344551"
    wool = "#8c665c" if c.deer else "#526c7f"
    light = "#d2adb0" if c.deer else "#9eb8c6"
    skirt = "#69515f" if c.deer else "#405966"
    plaid = "#af8993" if c.deer else "#789aa4"
    shirt = "#fff1df" if c.deer else "#bae0ed"
    c.hem(skirt, edge, plaid, 0, 87)
    for x in (38, 43, 48, 53):
        c.line([(x, 77), (x, 85)], plaid)
    c.line([(35, 81), (57, 81)], plaid)
    c.line([(35, 84), (57, 84)], "#d0c4b7")
    c.shirt(wool, edge, light)
    c.poly([(40, 63), (51, 63), (54, 67), (47, 77), (41, 72), (37, 67)], shirt, edge)
    c.poly([(41, 63), (46, 65), (42, 69), (38, 66)], "#edf6f3" if not c.deer else "#fff7eb", light)
    c.poly([(50, 63), (46, 65), (50, 69), (54, 66)], "#edf6f3" if not c.deer else "#fff7eb", light)
    c.poly([(45, 66), (48, 66), (48, 69), (50, 76), (46, 78), (44, 75), (46, 69)],
           "#4b3c58" if c.deer else "#355572", edge)
    c.line([(46, 71), (48, 70)], "#f0c7a1")
    c.line([(45, 75), (48, 74)], "#f0c7a1")
    c.line([(38, 69), (41, 73), (41, 79)], light)
    c.line([(54, 69), (51, 73), (51, 79)], light)
    c.box(52, 72, 55, 75, "#dfad66")
    c.dots([(53, 73), (54, 73)], "#fff1bf")
    c.shoes("#59434f" if c.deer else "#34475b", edge, light)
    return c.image


def mushroom_rain(pet):
    c = Canvas(pet)
    edge = "#43695d" if c.deer else "#875c67"
    coat = "#91c2a5" if c.deer else "#e2a2ab"
    shade = "#69a087" if c.deer else "#b9788d"
    light = "#dcead3" if c.deer else "#ffdbd4"
    c.shoes(shade, edge, light, True)
    c.shirt(coat, edge, shade)
    c.poly([(36, 65), (54, 65), (58, 68), (60, 79), (61, 83), (58, 86), (34, 86),
            (31, 83), (33, 70)], coat, edge)
    c.line([(35, 82), (57, 82)], light)
    c.poly([(34, 65), (39, 62), (45, 67), (50, 66), (54, 62), (59, 65), (55, 69),
            (47, 71), (39, 68)], light, edge)
    c.line([(46, 72), (46, 84)], shade)
    c.dots([(47, 72), (47, 76), (47, 80), (47, 84)], "#fff0bd")
    c.poly([(36, 74), (42, 76), (42, 80), (38, 81), (36, 79)], shade, edge)
    c.poly([(51, 76), (57, 74), (57, 79), (55, 81), (51, 80)], shade, edge)
    c.line([(36, 75), (41, 76)], light)
    c.line([(52, 76), (56, 75)], light)
    hat = "#c38658" if c.deer else "#d58e76"
    c.poly([(29, 36), (31, 34), (33, 29), (37, 25), (43, 23), (50, 24),
            (55, 27), (58, 32), (62, 34), (61, 37), (56, 39), (34, 39), (30, 37)],
           hat, edge)
    c.poly([(31, 35), (40, 34), (54, 34), (59, 35), (60, 36), (55, 38),
            (37, 38), (32, 37)], "#eab88c", edge)
    c.box(41, 27, 43, 29, "#ffe1ba")
    c.box(48, 29, 50, 31, "#ffe1ba")
    c.dots([(36, 31), (42, 33), (53, 28), (55, 32)], "#fff3ce")
    return c.image


def bakery(pet):
    c = Canvas(pet)
    edge = "#76524d"
    shirt = "#eab6a4" if c.deer else "#cbb0d3"
    shade = "#bc8294" if c.deer else "#a486ae"
    apron = "#deb283" if c.deer else "#e4bf90"
    c.shirt(shirt, edge, shade)
    c.hem("#926456", edge, "#b4785b", 0, 86)
    for x in (34, 54):
        c.box(x, 68, x + 3, 72, "#fbe0d2")
        c.dots([(x + 1, 69), (x + 2, 71)], shade)
    c.line([(39, 63), (43, 69)], apron)
    c.line([(53, 63), (49, 69)], apron)
    c.poly([(41, 68), (51, 68), (52, 75), (57, 77), (56, 86), (36, 86), (35, 78), (39, 75)],
           apron, edge)
    c.line([(42, 70), (50, 70)], "#ffe8b8")
    c.line([(37, 84), (55, 84)], "#f5d9a5")
    c.poly([(39, 76), (52, 76), (53, 79), (51, 82), (42, 82), (39, 80)], "#f5d9a5", "#b07858")
    c.poly([(42, 79), (43, 77), (46, 77), (47, 78), (50, 78), (51, 80), (49, 81), (43, 81)],
           "#c78751", "#b07858")
    c.dots([(45, 78), (47, 79), (49, 79)], "#fff2c3")
    c.shoes("#875b57", edge, "#d3a18c")
    c.poly([(34, 31), (31, 27), (32, 23), (36, 21), (40, 22), (44, 18), (49, 19),
            (52, 22), (57, 22), (60, 25), (60, 28), (56, 31), (55, 36), (36, 36)],
           "#fff2e1", edge)
    c.line([(35, 26), (37, 24), (41, 25), (45, 21), (48, 21), (53, 25), (56, 25)], "#edcdbd")
    c.poly([(35, 31), (57, 31), (56, 35), (54, 37), (37, 37)], shirt, edge)
    c.line([(37, 33), (54, 33)], "#ffdfca")
    return c.image


THEMES = [
    ("sailor", "放学铃 · 蓝白水手服", sailor),
    ("duck_kindergarten", "嘎嘎幼儿园 · 小黄鸭套装", duck_school),
    ("maid_cafe", "下午茶值日 · 蕾丝女仆装", maid),
    ("collegiate", "同桌日记 · 衬衫领带与学院外套", collegiate),
    ("mushroom_rain", "雨后蘑菇 · 彩色雨衣和雨靴", mushroom_rain),
    ("bakery", "兔鹿面包房 · 面包师围裙", bakery),
]
