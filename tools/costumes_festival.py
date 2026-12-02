"""Original formal, school and holiday outfits for the two wardrobe sizes."""

from PIL import Image, ImageDraw


class Attire:
    def __init__(self, pet):
        self.rabbit = pet == "tonyangduck"
        self.cx = 46 if self.rabbit else 48
        self.image = Image.new("RGBA", (96, 96))
        self.pen = ImageDraw.Draw(self.image)

    def points(self, coordinates):
        return [(self.cx + x, y) for x, y in coordinates]

    def poly(self, coordinates, fill, border=None):
        self.pen.polygon(self.points(coordinates), fill=fill, outline=border)

    def line(self, coordinates, fill, width=1):
        self.pen.line(self.points(coordinates), fill=fill, width=width)

    def box(self, x, y, width, height, fill):
        self.pen.rectangle((self.cx + x, y, self.cx + x + width - 1, y + height - 1), fill=fill)

    def dots(self, coordinates, fill):
        self.pen.point(self.points(coordinates), fill=fill)

    def shade(self, x, y, fill, pale):
        self.line([(x - 1, y), (x + 1, y)], fill)
        self.line([(x, y - 1), (x, y + 1)], fill)
        self.dots([(x, y - 1)], pale)

    def sleeves(self, fill, edge, seam, cuff=None):
        for sign in (-1, 1):
            reach = 17 if self.rabbit else 22
            self.poly([(sign * 9, 63), (sign * 13, 62), (sign * (reach - 2), 65),
                       (sign * reach, 70), (sign * (reach - 1), 74),
                       (sign * 13, 76), (sign * 9, 72)], fill, edge)
            self.line([(sign * (reach - 2), 68), (sign * (reach - 2), 72),
                       (sign * 13, 74)], seam)
            if cuff:
                self.line([(sign * 11, 72), (sign * 14, 74),
                           (sign * (reach - 1), 72)], cuff, 2)

    def pants(self, fill, edge, seam, shoes=None):
        reach = 14 if self.rabbit else 15
        for side in (-1, 1):
            outer, inner = side * reach, side
            self.poly([(inner, 77), (outer - side, 77), (outer, 83), (outer, 88),
                       (outer - 3 * side, 90), (4 * side, 90), (2 * side, 88)],
                      fill, edge)
            self.line([(outer - 2 * side, 80), (outer - 2 * side, 86)], seam)
            if shoes:
                self.poly([(inner + side, 86), (outer - side, 85), (outer, 87),
                           (outer - side, 90), (4 * side, 91), (2 * side, 90)],
                          shoes, edge)
                self.line([(5 * side, 88), (outer - 3 * side, 88)], seam)

    def coat(self, fill, edge, seam, y=83):
        self.poly([(-13, 64), (-9, 61), (9, 61), (13, 64), (13, 72), (14, y - 4), (12, y),
                   (-11, y), (-14, y - 3), (-13, 70)], fill, edge)
        self.line([(-12, 76), (-10, y - 2), (11, y - 2), (13, y - 4)], seam)

    def collar(self, fill, edge, tip=(0, 72)):
        self.poly([(-9, 62), (-5, 63), (0, 65), (5, 63), (9, 62), (8, 67), tip,
                   (-8, 67)], fill, edge)

    def button(self, x, y, color):
        self.box(x, y, 2, 2, color)

    def skirt(self, outline, fill, shade, pale, edge, hems):
        self.poly(outline, fill, edge)
        for shape in shade:
            self.poly(shape, pale[0])
        for shape in hems:
            self.line(shape, pale[1])

    def crown(self, gold, gem, edge, y=26):
        self.poly([(-9, y + 3), (-8, y - 1), (-4, y + 1), (-2, y - 3), (0, y - 5),
                   (2, y - 3), (4, y + 1), (8, y - 1), (9, y + 3), (7, y + 6),
                   (-7, y + 6)], gold, edge)
        self.line([(-6, y + 5), (6, y + 5)], "#ffedc3")
        self.dots([(0, y + 1), (0, y + 2), (-5, y + 3), (5, y + 3)], gem)


def ice_princess(pet):
    a = Attire(pet)
    edge, blue, shadow, bright = (
        ("#4e638b", "#a7cde3", "#7395cc", "#ecf7f4") if a.rabbit else
        ("#5974a1", "#93d4e0", "#69a8c6", "#eff8f4")
    )
    a.sleeves(bright, edge, blue, "#bfdcec")
    a.skirt([(-8, 71), (8, 71), (12, 74), (15, 78), (20, 82), (24, 88),
             (23, 91), (16, 92), (8, 91), (3, 93), (-4, 93), (-10, 91),
             (-18, 92), (-25, 89), (-23, 85), (-17, 79), (-14, 75)],
            blue, [
                [(-11, 77), (-14, 83), (-19, 90), (-26, 89), (-22, 85), (-17, 79)],
                [(11, 76), (16, 80), (22, 86), (23, 90), (16, 91), (12, 85)],
                [(-5, 84), (-7, 91), (3, 92), (5, 91), (3, 83)],
            ], (shadow, bright), edge,
            [[(-23, 88), (-17, 90), (-10, 89), (-4, 91), (3, 91), (9, 89), (16, 90), (22, 89)]])
    a.poly([(-10, 70), (0, 73), (10, 70), (15, 76), (12, 80), (4, 82),
            (0, 79), (-4, 82), (-12, 80), (-16, 77)], "#c7dcf0", shadow)
    a.poly([(-10, 63), (-6, 62), (0, 65), (6, 62), (10, 63), (8, 73), (0, 77), (-8, 73)],
           blue, edge)
    a.line([(-6, 65), (0, 68), (6, 65)], bright)
    a.shade(0, 70, "#f6e7b3", "#fffae4")
    for x, y in ((-12, 84), (10, 86), (-2, 85)):
        a.shade(x, y, bright, "#ffffff")
    a.crown("#9fc9e6", "#687dae", edge)
    return a.image


def rose_princess(pet):
    a = Attire(pet)
    edge, rose, wine, light = (
        ("#733b55", "#dc8495", "#aa516e", "#ffcab4") if a.rabbit else
        ("#81485f", "#e6979d", "#bf657f", "#ffdac0")
    )
    gold = "#f4cb81"
    a.sleeves(rose, edge, wine, light)
    a.skirt([(-8, 71), (8, 71), (13, 74), (17, 77), (18, 81), (25, 86),
             (29, 90), (25, 92), (16, 91), (10, 93), (-9, 93), (-16, 92), (-25, 93),
             (-29, 90), (-24, 86), (-20, 81), (-15, 75)],
            wine, [
                [(-14, 77), (-19, 87), (-26, 91), (-20, 92), (-12, 90), (-9, 82)],
                [(14, 77), (18, 87), (26, 90), (19, 91), (12, 90), (9, 83)],
                [(-5, 80), (5, 80), (11, 90), (8, 92), (-7, 92), (-10, 91)],
            ], (rose, gold), edge,
            [[(-26, 90), (-20, 91), (-13, 89), (-8, 91), (8, 91), (14, 89),
              (19, 90), (25, 90)]])
    a.poly([(-13, 74), (-8, 72), (1, 76), (9, 72), (15, 74), (19, 79),
            (15, 83), (9, 84), (0, 80), (-9, 84), (-15, 83), (-19, 80)],
           rose, edge)
    a.line([(-17, 79), (-13, 81), (-9, 82), (0, 78), (9, 82), (14, 81), (17, 79)], gold)
    a.poly([(-10, 63), (-6, 62), (0, 64), (6, 62), (10, 63), (8, 73), (0, 76), (-8, 74)],
           wine, edge)
    a.line([(-6, 66), (-2, 68), (2, 68), (6, 66)], light)
    a.line([(-4, 70), (0, 74), (4, 70)], gold)
    a.shade(0, 73, "#fff0af", light)
    a.crown(gold, "#c95877", edge)
    return a.image


def bridal_gown(pet):
    a = Attire(pet)
    edge, silk, shade, lace = (
        ("#8f777e", "#fff5ec", "#d5c8d4", "#fffef5") if a.rabbit else
        ("#a68a82", "#fff3dc", "#e5cabd", "#fffbec")
    )
    a.sleeves(lace, edge, shade, silk)
    a.skirt([(-8, 71), (8, 71), (13, 77), (17, 81), (26, 85), (33, 88), (35, 91),
             (31, 94), (19, 94), (9, 92), (1, 94), (-11, 94), (-18, 93),
             (-26, 92), (-28, 89), (-24, 85), (-17, 81), (-12, 74)],
            silk, [
                [(-11, 77), (-14, 85), (-20, 92), (-26, 90), (-18, 83)],
                [(11, 76), (15, 81), (30, 89), (31, 92), (20, 92), (15, 88)],
                [(-2, 81), (4, 84), (8, 91), (0, 92), (-6, 92), (-4, 88)],
            ], (shade, lace), edge,
            [[(-25, 89), (-20, 91), (-15, 91), (-8, 92), (1, 92), (8, 90), (15, 91),
              (21, 92), (30, 92), (32, 90)]])
    a.poly([(-10, 62), (-6, 62), (0, 66), (6, 62), (10, 62), (8, 72), (5, 76),
            (-5, 76), (-8, 72)], silk, edge)
    a.line([(-6, 66), (-2, 68), (2, 68), (6, 66)], lace)
    a.line([(-7, 73), (7, 73)], shade, 2)
    for x, y in ((-15, 86), (-9, 89), (9, 85), (17, 89), (25, 90)):
        a.dots([(x, y), (x + 2, y + 1), (x + 4, y)], "#fffdfa")
    # A small folded veil is tucked into the front comb, above the eyes and ears.
    a.poly([(-12, 33), (-8, 28), (7, 27), (11, 29), (14, 34), (13, 38), (10, 37),
            (8, 33), (-8, 33)], (255, 245, 234, 225), edge)
    a.line([(-9, 31), (-5, 29), (6, 29), (10, 31)], lace)
    a.shade(-5, 30, "#edb8be", "#ffebd9")
    a.shade(1, 29, "#e5b1ae", "#fff2d8")
    return a.image


def wedding_tux(pet):
    a = Attire(pet)
    edge, black, dark, satin = (
        ("#302c3a", "#514b62", "#3e3a50", "#837b94") if a.rabbit else
        ("#442f36", "#695459", "#4d404a", "#a48683")
    )
    white, gold = "#fff1e0", "#e4be8b"
    a.pants(dark, edge, satin, "#332f42")
    a.sleeves(black, edge, dark, white)
    a.coat(black, edge, dark, y=86)
    a.poly([(-6, 62), (6, 62), (4, 71), (0, 80), (-4, 71)], white, satin)
    a.poly([(-8, 62), (-12, 66), (-8, 70), (-10, 73), (-2, 80), (-4, 71)], dark, edge)
    a.poly([(8, 62), (12, 66), (8, 70), (10, 73), (2, 80), (4, 71)], dark, edge)
    a.line([(-10, 68), (-7, 71), (-7, 73), (-3, 77)], satin)
    a.line([(10, 68), (7, 71), (7, 73), (3, 77)], satin)
    a.poly([(-6, 65), (0, 67), (6, 65), (6, 69), (0, 68), (-6, 69)],
           "#aa7680" if a.rabbit else "#544d68", edge)
    a.button(0, 72, gold)
    a.button(0, 76, gold)
    a.line([(0, 81), (0, 84), (-2, 86)], edge)
    a.line([(7, 74), (11, 73)], white)
    a.shade(9, 70, "#e7a5ad", "#ffdbcb")
    a.dots([(8, 71), (7, 72)], "#89a58a")
    return a.image


def prep_uniform(pet):
    a = Attire(pet)
    edge, navy, mist, plaid = ("#394355", "#556682", "#93a4b7", "#777f8c") if a.rabbit else (
        "#4b4050", "#766977", "#a596a8", "#8b7889"
    )
    a.pants(plaid, edge, mist, "#3a4358")
    a.sleeves(navy, edge, mist, "#e8dfd8")
    a.coat(navy, edge, mist, y=79)
    a.poly([(-11, 78), (11, 78), (14, 84), (12, 86), (-12, 86), (-14, 84)], plaid, edge)
    for x in (-10, -6, -2, 2, 6, 10):
        a.line([(x, 79), (x, 84)], mist)
    a.line([(-12, 83), (12, 83)], "#d8b1b1")
    a.poly([(-8, 63), (8, 63), (6, 67), (1, 75), (-6, 70)], "#f5e8d9", edge)
    a.poly([(-1, 65), (2, 65), (1, 68), (3, 72), (1, 75), (-2, 72), (0, 68)],
           "#b56168", "#744b61")
    a.dots([(1, 69), (1, 72)], "#eaaeb1")
    a.line([(7, 69), (9, 69), (10, 70), (8, 72)], "#ddc498")
    a.line([(-10, 74), (-7, 74)], mist)
    a.button(1, 76, "#e9bd82")
    return a.image


def track_uniform(pet):
    a = Attire(pet)
    edge, cloth, contrast, stripe = ("#435269", "#688cb1", "#d8e4ed", "#ecb8ad") if a.rabbit else (
        "#745953", "#b98478", "#f9e4ce", "#a8bcca"
    )
    a.pants(cloth, edge, contrast, "#f9e8d7")
    a.sleeves(cloth, edge, contrast, stripe)
    a.coat(cloth, edge, contrast, y=83)
    a.poly([(-12, 64), (-8, 62), (8, 62), (12, 64), (11, 68), (-11, 68)], contrast, edge)
    a.line([(-11, 70), (11, 70)], stripe, 2)
    a.line([(0, 64), (0, 81)], contrast, 2)
    for x in (-10, 7):
        a.line([(x, 73), (x + 3, 76)], edge)
    a.box(-7, 73, 3, 3, contrast)
    a.line([(-6, 74), (-5, 75)], cloth)
    a.line([(-11, 80), (11, 80)], stripe)
    return a.image


def safety_kindergarten(pet):
    a = Attire(pet)
    edge, navy, shade, bright = ("#405371", "#6284a2", "#456683", "#b6d2d9") if a.rabbit else (
        "#4b6669", "#729594", "#537979", "#d6ded0"
    )
    yellow, dark_gold, light_gold = "#f6c84e", "#ad7e40", "#fff1aa"
    a.pants(shade, edge, bright, "#765a59")
    a.sleeves(navy, edge, shade, bright)
    a.coat(navy, edge, shade, y=84)
    a.collar("#fff0d9", edge, (0, 69))
    a.line([(0, 69), (0, 82)], shade)
    a.dots([(-3, 72), (-3, 75), (-3, 78)], light_gold)
    a.line([(-9, 65), (7, 78)], dark_gold, 2)
    a.line([(-8, 65), (8, 78)], yellow)
    a.poly([(4, 77), (12, 76), (14, 78), (14, 84), (11, 86), (4, 84)],
           yellow, dark_gold)
    a.line([(5, 79), (12, 79)], light_gold)
    a.dots([(9, 82), (10, 82)], dark_gold)
    a.poly([(-16, 35), (-14, 32), (-11, 28), (-5, 25), (7, 25), (12, 27), (15, 31),
            (17, 33), (16, 36), (10, 38), (-11, 38), (-15, 37)],
           yellow, dark_gold)
    a.line([(-10, 31), (-6, 28), (6, 27), (11, 29)], light_gold, 2)
    a.line([(-13, 35), (-6, 34), (6, 34), (15, 35)], dark_gold)
    a.line([(-11, 36), (10, 36)], light_gold)
    a.dots([(0, 31), (1, 31)], "#fdeda8")
    return a.image


def santa(pet):
    a = Attire(pet)
    edge, red, shade, white = "#753f50", ("#cb5969" if a.rabbit else "#d56463"), "#a74d61", "#fff0dc"
    a.pants(red, edge, shade, "#6e4655")
    a.sleeves(red, edge, shade, white)
    a.coat(red, edge, shade, y=86)
    a.line([(-11, 84), (11, 84)], white, 3)
    a.line([(0, 65), (0, 83)], white, 3)
    a.line([(-11, 76), (11, 76)], "#60434d", 4)
    a.box(-2, 75, 5, 4, "#e8b56c")
    a.box(-1, 76, 3, 2, "#533b4f")
    a.collar(white, edge, (0, 67))
    a.poly([(-15, 33), (-12, 29), (-8, 23), (-3, 20), (6, 20), (12, 22),
            (16, 25), (16, 30), (12, 31), (9, 28), (6, 27), (3, 33)],
           red, edge)
    a.line([(-9, 29), (-4, 23), (4, 22), (8, 23)], "#e68f96")
    a.poly([(-16, 33), (-12, 31), (4, 31), (9, 32), (9, 35), (5, 37), (-13, 37), (-16, 36)],
           white, edge)
    a.poly([(13, 28), (16, 27), (19, 29), (19, 32), (16, 34), (13, 33), (12, 30)],
           white, edge)
    return a.image


def patrol_uniform(pet):
    a = Attire(pet)
    edge, navy, blue, reflective = "#364963", "#657fa0", "#a4cce3", "#dbeef0"
    a.pants(navy, edge, blue, "#40556c")
    a.sleeves(blue, edge, navy, reflective)
    a.coat(blue, edge, navy, y=83)
    a.poly([(-10, 65), (10, 65), (12, 68), (12, 81), (-12, 81), (-12, 68)], navy, edge)
    a.line([(-9, 70), (9, 70)], reflective)
    a.line([(0, 67), (0, 80)], edge)
    a.collar(blue, edge, (0, 68))
    a.poly([(-7, 73), (-3, 73), (-3, 76), (-5, 78), (-7, 76)], "#e7c88a", "#8c7d70")
    a.box(7, 74, 3, 5, edge)
    a.line([(8, 74), (8, 72)], reflective)
    a.poly([(-13, 33), (-8, 27), (7, 27), (13, 32), (12, 35), (7, 36), (-8, 36)],
           blue, edge)
    a.poly([(-12, 33), (10, 32), (14, 34), (10, 37), (-10, 37)],
           navy, edge)
    a.line([(-8, 34), (8, 33)], reflective)
    return a.image


def green_tie(pet):
    a = Attire(pet)
    edge, leaf, shade, pale = ("#4e624b", "#9fc376", "#769950", "#d5df9f") if a.rabbit else (
        "#576947", "#b0c582", "#809d63", "#ebdfaf"
    )
    a.pants("#b7a189", "#775d57", "#e4c9a8", "#795b5a")
    a.sleeves(leaf, edge, shade, pale)
    a.coat(leaf, edge, shade, y=82)
    a.collar(pale, edge, (0, 69))
    a.poly([(-2, 65), (2, 65), (1, 68), (3, 76), (0, 80), (-3, 76), (-1, 68)],
           "#a77196", "#6d5072")
    for y in (70, 73, 76):
        a.line([(-1, y + 1), (2, y)], "#edd2a7")
    a.line([(6, 70), (10, 70), (10, 73), (7, 74), (6, 73)], shade)
    a.line([(-10, 78), (-7, 79)], pale)
    return a.image


def white_denim(pet):
    a = Attire(pet)
    edge, denim, thread = ("#555669", "#788eb3", "#b6c7d6") if a.rabbit else (
        "#58717c", "#9db8c6", "#d3dfe0"
    )
    a.pants(denim, edge, thread, "#f3dfdb" if a.rabbit else "#e1ebd3")
    a.sleeves("#fdf4e5", "#b1a7a3", "#ddcfd0", "#fffdf0")
    a.coat("#fff9ec", "#b1a7a3", "#e2d7d4", y=78)
    a.line([(-6, 62), (-3, 64), (3, 64), (6, 62)], "#d8ccca", 2)
    a.line([(-10, 75), (10, 75)], "#e9dddb")
    a.line([(-10, 80), (-5, 79), (5, 79), (10, 80)], thread)
    a.line([(-7, 81), (-10, 83)], thread)
    a.line([(7, 81), (10, 83)], thread)
    a.button(0, 80, "#e2bd8e")
    return a.image


def cabin_crew(pet):
    a = Attire(pet)
    edge, coat, sheen, scarf = ("#3f3a59", "#686487", "#aea1bf", "#ec9b9b") if a.rabbit else (
        "#3e5265", "#668795", "#a4c6ca", "#eac385"
    )
    a.pants("#535977", edge, sheen, "#515166")
    a.sleeves(coat, edge, sheen, scarf)
    a.coat(coat, edge, sheen, y=86)
    a.poly([(-8, 62), (0, 65), (8, 62), (6, 69), (0, 75), (-6, 69)],
           "#f9e7db", edge)
    a.poly([(-7, 62), (6, 65), (4, 68), (-2, 67), (1, 72), (-2, 76), (-4, 69),
            (-9, 66)], scarf, edge)
    a.line([(-5, 64), (4, 67)], "#fff1d4")
    a.dots([(1, 77), (1, 80), (1, 83)], "#ead3a5")
    a.line([(7, 71), (10, 71)], "#e5b985")
    a.poly([(-15, 31), (-11, 27), (-2, 25), (7, 25), (12, 28), (12, 30), (7, 33), (-11, 34)],
           coat, edge)
    a.line([(-11, 31), (7, 29)], sheen)
    a.dots([(-4, 29), (-3, 28), (-2, 28)], scarf)
    return a.image


def road_trip(pet):
    a = Attire(pet)
    edge, vest, shade, light = ("#635446", "#bd9475", "#946f5f", "#ebc799") if a.rabbit else (
        "#535d59", "#8ca28b", "#687d73", "#cad6ab"
    )
    knit = "#a7bac5" if a.rabbit else "#dab7a0"
    a.pants("#9a9394", edge, "#d5b7a0", "#7b605d")
    a.sleeves(knit, edge, shade, light)
    a.coat(vest, edge, shade, y=85)
    a.poly([(-7, 62), (7, 62), (4, 67), (0, 71), (-4, 67)], knit, edge)
    for x in (-10, 4):
        a.poly([(x, 72), (x + 5, 72), (x + 6, 74), (x + 5, 77), (x, 77)],
               shade, edge)
        a.line([(x + 1, 73), (x + 5, 73)], light)
    a.line([(-9, 65), (8, 80)], edge, 2)
    a.line([(-8, 65), (8, 79)], light)
    a.poly([(4, 77), (12, 77), (13, 80), (13, 84), (4, 84), (3, 82)],
           "#666375", edge)
    a.box(6, 79, 4, 4, "#8c9dad")
    a.dots([(6, 80), (9, 80)], "#d5e1db")
    a.poly([(-15, 35), (-11, 31), (-10, 27), (-5, 24), (6, 24), (11, 27),
            (12, 31), (16, 34), (13, 37), (-12, 37)], vest, edge)
    a.line([(-10, 31), (11, 30)], shade, 2)
    a.line([(-12, 35), (12, 35)], light)
    return a.image


def island_linen(pet):
    a = Attire(pet)
    edge, linen, dark, accent = ("#755754", "#edc2a1", "#c58a78", "#8bb4ac") if a.rabbit else (
        "#536668", "#a4c9c6", "#73a4a6", "#eeb997"
    )
    a.pants(dark, edge, linen, "#eee0bf")
    a.sleeves(linen, edge, dark, accent)
    a.coat(linen, edge, dark, y=80)
    a.collar("#fcebd5", edge, (0, 70))
    a.line([(0, 70), (0, 78)], dark)
    a.dots([(1, 71), (1, 74), (1, 77)], "#fff0c4")
    for x, y in ((-9, 71), (-6, 76), (8, 69), (9, 75)):
        a.line([(x - 2, y + 1), (x, y), (x + 2, y - 1)], dark)
        a.dots([(x, y - 1), (x + 1, y + 1)], accent)
    a.poly([(-18, 35), (-12, 31), (-9, 27), (-3, 24), (6, 24), (12, 28),
            (12, 31), (18, 34), (16, 37), (10, 39), (-12, 38), (-17, 37)],
           "#e7be83", "#9f7555")
    a.line([(-10, 30), (-7, 27), (6, 26), (11, 29)], "#fff1c5")
    a.line([(-12, 32), (-5, 31), (8, 31), (13, 32)], accent, 2)
    a.line([(-14, 35), (14, 35)], "#eddaa1")
    return a.image


def lantern_festival(pet):
    a = Attire(pet)
    edge, silk, dark, trim = ("#703c52", "#bd626c", "#93506a", "#f4c784") if a.rabbit else (
        "#77463f", "#ce7763", "#aa584e", "#f4cf92"
    )
    a.pants(dark, edge, silk, "#624956")
    a.sleeves(silk, edge, dark, trim)
    a.coat(silk, edge, dark, y=86)
    a.poly([(-10, 62), (-5, 60), (5, 60), (10, 62), (8, 65), (-8, 65)], dark, edge)
    a.line([(-7, 63), (7, 63)], trim)
    a.line([(0, 64), (5, 68), (5, 83)], dark, 2)
    for y in (69, 73, 77):
        a.line([(2, y), (8, y)], trim)
        a.dots([(3, y + 1), (7, y + 1)], "#e99e73")
    a.line([(-10, 82), (-9, 79), (-7, 77), (-5, 78)], "#eaab90")
    a.line([(-9, 81), (-7, 81), (-6, 83)], "#f7cb98")
    a.shade(-7, 77, "#f5ae95", "#ffe5a8")
    a.dots([(-11, 83), (8, 83), (11, 82)], trim)
    return a.image


def alpine_ski(pet):
    a = Attire(pet)
    edge, puff, dark, stripe = ("#665268", "#c892ae", "#9f7394", "#f8d9c0") if a.rabbit else (
        "#41616a", "#79a9ad", "#55858b", "#f4c789"
    )
    a.pants(dark, edge, stripe, "#697487")
    a.sleeves(puff, edge, dark, stripe)
    a.coat(puff, edge, dark, y=86)
    a.collar(stripe, edge, (0, 68))
    a.line([(-11, 72), (11, 72)], dark)
    a.line([(-10, 77), (11, 77)], dark)
    a.line([(-10, 82), (11, 82)], dark)
    a.line([(0, 67), (0, 84)], "#f5e4d0", 2)
    a.dots([(1, 69), (1, 74), (1, 79)], edge)
    a.line([(-8, 74), (-6, 77)], stripe)
    a.line([(8, 74), (6, 77)], stripe)
    a.poly([(-15, 32), (-13, 29), (-7, 28), (7, 28), (13, 29), (15, 32), (12, 35),
            (2, 35), (0, 33), (-2, 35), (-12, 35)], "#66738a", edge)
    a.poly([(-12, 31), (-3, 30), (-2, 32), (-4, 34), (-11, 34)], "#b8d6d9", edge)
    a.poly([(12, 31), (3, 30), (2, 32), (4, 34), (11, 34)], "#b8d6d9", edge)
    a.line([(-10, 32), (-6, 31)], "#fff2d6")
    a.line([(5, 32), (9, 31)], "#fff2d6")
    return a.image


def photo_blue_patrol(pet):
    a = Attire(pet)
    shirt, fold, pale = "#a0b5df", "#7e94bf", "#d1ddf1"
    ink, vest, seam = "#292835", "#3b3c4a", "#626878"
    gold, light = "#d7ad63", "#ffdb8a"
    a.pants("#353644", ink, "#646875", "#2d303d")
    a.sleeves(shirt, "#677da6", fold, pale)
    a.coat(shirt, "#677da6", fold, y=85)
    a.line([(-11, 80), (-7, 82), (-3, 81)], pale)
    a.line([(9, 79), (10, 82), (7, 84)], fold)
    # Shirt opening stays visible between the straps and above the dipped vest.
    a.poly([(-6, 62), (6, 62), (4, 66), (0, 70), (-4, 67)], fold)
    a.poly([(-11, 62), (-6, 61), (-4, 65), (-1, 68), (-7, 67), (-10, 68)], pale, fold)
    a.poly([(11, 62), (6, 61), (4, 65), (1, 68), (7, 67), (10, 68)], pale, fold)
    a.poly([(-11, 63), (-8, 63), (-7, 68), (-5, 72), (-9, 73), (-11, 69)], vest, ink)
    a.poly([(11, 63), (8, 63), (7, 68), (5, 72), (9, 73), (11, 69)], vest, ink)
    for x in (-10, 8):
        a.box(x, 66, 3, 2, seam)
        a.line([(x, 67), (x + 2, 67)], ink)
    a.poly([(-11, 70), (-6, 69), (-2, 71), (3, 71), (7, 69), (11, 70), (12, 78),
            (10, 81), (-10, 81), (-12, 78)], vest, ink)
    a.line([(-9, 73), (-4, 72), (5, 72), (10, 73)], seam)
    a.line([(-9, 75), (8, 74), (10, 75)], ink)
    a.line([(-7, 77), (7, 76), (9, 77)], seam)
    a.line([(-6, 79), (8, 78)], ink)
    a.dots([(8, 74), (-7, 78)], "#a1a5ad")
    a.poly([(-8, 71), (-6, 70), (-4, 71), (-4, 73), (-6, 74), (-8, 73)], gold, "#aa835b")
    a.dots([(-6, 71), (-6, 72)], light)
    a.poly([(-10, 77), (-7, 76), (-7, 78), (-10, 80), (-11, 79)], "#db7e59", "#956145")
    a.dots([(-10, 76), (-9, 75)], "#83a27d")
    a.line([(-11, 84), (11, 84)], ink, 2)
    a.box(-2, 83, 4, 2, gold)
    a.line([(-1, 84), (0, 84)], vest)
    a.poly([(-9, 30), (-7, 27), (-5, 24), (-1, 22), (3, 22), (7, 25), (8, 29),
            (7, 32), (-7, 32)], "#527fba", "#354a70")
    a.line([(-6, 27), (-3, 24), (3, 24), (6, 27)], "#83a9d7")
    a.poly([(-9, 30), (8, 29), (10, 30), (7, 32), (-8, 33)], "#425e8b", "#354a70")
    a.line([(-6, 30), (6, 29)], "#93accb")
    a.poly([(-2, 26), (0, 25), (2, 26), (2, 28), (-2, 28)], light)
    return a.image


THEMES = [
    ("ice_palace", "冰晶宫廷 · 银蓝公主舞裙", ice_princess),
    ("rose_ball", "玫瑰舞会 · 暖粉公主裙", rose_princess),
    ("lily_bridal", "铃兰誓约 · 拖尾婚纱", bridal_gown),
    ("vow_tux", "礼堂誓约 · 婚礼礼服", wedding_tux),
    ("prep_plaid", "春日学院 · 格纹校服", prep_uniform),
    ("campus_track", "放学球场 · 校队运动校服", track_uniform),
    ("safety_cap", "小黄帽幼儿园 · 安全帽与校服", safety_kindergarten),
    ("santa_card", "冬夜邮筒 · 圣诞老人装", santa),
    ("blue_patrol", "晴空蓝 · 轻巡逻制服", patrol_uniform),
    ("forest_tie", "森林侦探 · 绿衬衫与条纹领带", green_tie),
    ("white_denim", "周末出门 · 白 T 恤和牛仔", white_denim),
    ("cabin_crew", "云上旅程 · 空乘制服", cabin_crew),
    ("road_trip", "公路相册 · 旅行背心", road_trip),
    ("island_linen", "海岛明信片 · 亚麻度假装", island_linen),
    ("lantern_silk", "街角红灯笼 · 盘扣节庆装", lantern_festival),
    ("alpine_ski", "雪山缆车 · 滑雪套装", alpine_ski),
]

PHOTO_OUTFIT = ("cosplay_blue_patrol", "合照同款 · 蓝巡逻员", photo_blue_patrol)
