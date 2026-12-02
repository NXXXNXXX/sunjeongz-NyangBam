"""Two tailored wardrobe looks translated from the supplied outfit references."""

from costumes_festival import Attire


def pink_photo_knit(pet):
    a = Attire(pet)
    edge, pink, rose, pale = (
        ("#a47787", "#e8bac6", "#ce9fb0", "#ffdee0") if a.rabbit else
        ("#aa7988", "#edbcc9", "#dba4b2", "#ffdde0")
    )
    chocolate, cocoa, light_knit, tie = "#554047", "#71545a", "#8e6769", "#593b43"
    a.pants("#5c5262", "#453849", "#927982", "#4e4354")
    a.sleeves(pink, edge, rose, pale)
    a.coat(pink, edge, rose, y=86)
    a.line([(-10, 76), (-7, 79), (-7, 83)], rose)
    a.line([(8, 78), (10, 81), (11, 84)], pale)
    a.line([(0, 71), (0, 84)], rose)
    a.dots([(1, 74), (1, 79), (1, 83)], pale)
    a.poly([(-10, 62), (-7, 61), (0, 65), (7, 61), (10, 62), (7, 68), (0, 67), (-7, 68)],
           pale, edge)
    if a.rabbit:
        # The sweater is draped across the shoulders. Its fronts hang separately.
        a.poly([(-14, 66), (-12, 64), (-8, 63), (-6, 65), (-7, 69), (-6, 73),
                (-5, 81), (-9, 82), (-12, 78), (-10, 73), (-12, 69)],
               chocolate, tie)
        a.poly([(14, 65), (11, 63), (8, 63), (6, 65), (7, 69), (8, 73),
                (7, 79), (10, 82), (13, 79), (12, 73), (13, 69)],
               chocolate, tie)
        a.line([(-12, 65), (-9, 64), (-8, 66)], light_knit)
        a.line([(11, 64), (9, 64), (8, 67)], light_knit)
        a.poly([(-13, 67), (-9, 67), (-8, 69), (-11, 70)], "#bd795d")
        a.poly([(-12, 70), (-8, 69), (-8, 71), (-11, 73)], "#849bbd")
        a.poly([(13, 67), (9, 66), (8, 68), (12, 70)], "#8199bd")
        a.poly([(12, 70), (8, 69), (8, 71), (11, 72)], "#bc785e")
        a.line([(-10, 74), (-9, 77), (-7, 80)], cocoa)
        a.line([(10, 74), (10, 77), (9, 79)], cocoa)
        a.poly([(-2, 65), (2, 65), (2, 68), (1, 70), (2, 79),
                (0, 81), (-2, 79), (-1, 70), (-2, 68)], tie, "#49333b")
        a.line([(0, 71), (0, 77)], cocoa)
        # Soft beret rather than a brim, below the two original ear tips.
        a.poly([(-14, 31), (-12, 27), (-8, 24), (-3, 23), (3, 23), (7, 25),
                (11, 26), (13, 29), (12, 33), (10, 34), (3, 33), (-8, 34), (-12, 33)],
               "#a8adbf", "#676e86")
        a.line([(-11, 28), (-6, 25), (2, 25), (7, 27)], "#c5c8d6")
        a.line([(-12, 32), (-7, 31), (2, 31), (10, 32)], "#737a93")
        a.line([(-7, 32), (3, 32), (9, 33)], "#8e96aa")
    else:
        a.poly([(-3, 65), (2, 65), (3, 68), (1, 69), (2, 74), (4, 81),
                (1, 84), (-3, 81), (-2, 74), (-1, 69), (-3, 68)], tie, "#4c303b")
        a.line([(0, 70), (0, 75), (2, 81)], cocoa)
        # Turned-over sleeves have a fold line and two small highlights.
        a.poly([(-21, 70), (-18, 69), (-15, 70), (-13, 73), (-16, 75), (-20, 74)],
               pale, edge)
        a.poly([(21, 70), (18, 69), (15, 70), (13, 73), (16, 75), (20, 74)], pale, edge)
        a.line([(-19, 71), (-16, 72)], rose)
        a.line([(19, 71), (16, 72)], rose)
        a.dots([(-19, 72), (19, 72)], "#fff0eb")
    return a.image


ACADEMY_MITTENS = {
    "tonyangduck": ("#9ab9ce", "#627b99"),
    "urakbam": ("#9e94bf", "#736389"),
}

SHIRT_CUFFS = {
    "pink_photo_knit": {
        "tonyangduck": ("#e8bac6", "#a47787"),
        "urakbam": ("#edbcc9", "#aa7988"),
    },
    "white_blue_shirts": {
        "tonyangduck": ("#eeeef5", "#aaa9bd"),
        "urakbam": ("#bccbeb", "#8194bd"),
    },
}


def classic_photo_academy(pet):
    a = Attire(pet)
    edge, ink, shadow, seam = (
        ("#242433", "#373747", "#292a3a", "#535265") if a.rabbit else
        ("#2c2836", "#423c4d", "#322e40", "#63596d")
    )
    mitten, mitten_edge = ACADEMY_MITTENS[pet]
    ivory, pale, brass, gold = "#e9dfd6", "#fff4df", "#a78561", "#e1bc80"
    a.pants(shadow, edge, seam, "#353042")
    a.sleeves(ink, edge, seam, None)
    a.coat(ink, edge, shadow, y=87)
    if a.rabbit:
        a.poly([(-7, 63), (7, 63), (5, 73), (3, 80), (2, 85), (-6, 84), (-5, 76)],
               "#282738", edge)
        a.line([(-4, 76), (0, 73), (3, 72)], ivory)
        a.line([(-4, 82), (-1, 80), (3, 77)], ivory)
        a.dots([(-2, 74), (0, 79)], "#9b91a4")
    else:
        a.poly([(-7, 63), (7, 63), (5, 70), (5, 75), (4, 84), (0, 86),
                (-5, 84), (-6, 76)], ivory, seam)
        a.poly([(-4, 62), (4, 62), (5, 66), (3, 69), (1, 70), (-2, 68), (-5, 66)],
               pale, "#aaa1a6")
        a.line([(1, 72), (1, 81), (0, 84)], "#c9bfbf")
    a.poly([(-10, 62), (-6, 62), (-4, 65), (-7, 69), (-5, 73), (-7, 83), (-10, 86), (-13, 85),
            (-12, 75)], ink, edge)
    a.poly([(10, 62), (6, 62), (4, 65), (8, 69), (6, 73), (6, 81), (9, 86), (13, 85),
            (12, 75)], ink, edge)
    a.line([(-9, 64), (-10, 68), (-8, 71), (-8, 77)], seam)
    a.line([(9, 64), (10, 68), (8, 71), (8, 77)], seam)
    a.line([(7, 73), (10, 73)], seam)
    for y in (68, 73, 78, 83):
        a.box(-8, y, 2, 2, brass)
        a.dots([(-8, y)], gold)
    for side in (-1, 1):
        reach = 17 if a.rabbit else 21
        a.poly([(side * (reach - 4), 70), (side * (reach - 1), 69), (side * (reach + 1), 71),
                (side * reach, 74), (side * (reach - 3), 76), (side * (reach - 5), 74)],
               mitten, mitten_edge)
        a.line([(side * (reach - 1), 71), (side * (reach - 2), 73)], pale)
        a.dots([(side * (reach - 5), 72), (side * (reach - 5), 74)], gold)
    return a.image


def white_blue_shirts(pet):
    a = Attire(pet)
    if a.rabbit:
        white, edge, fold, highlight = "#eeeef5", "#aaa9bd", "#d5d6e7", "#fffafa"
        a.pants("#45404e", "#332e40", "#645f75", "#383544")
        a.sleeves(white, edge, fold, highlight)
        a.coat(white, edge, fold, y=87)
        a.poly([(-12, 62), (-8, 61), (-5, 64), (0, 67), (5, 64), (8, 61),
                (12, 62), (9, 69), (2, 75), (0, 77), (-3, 74), (-9, 69)],
               highlight, edge)
        a.line([(-11, 63), (-8, 68), (-4, 72), (0, 75), (5, 71), (9, 66), (11, 63)],
               "#444054", 2)
        a.line([(-4, 62), (-2, 65), (1, 66), (4, 64)], "#d7c29d")
        a.shade(0, 67, "#be9b66", "#fff5cc")
        a.poly([(-2, 74), (1, 74), (3, 78), (5, 83), (7, 87),
                (4, 87), (2, 83), (-1, 79)], highlight, fold)
        a.poly([(-2, 75), (1, 76), (0, 80), (-2, 84), (-5, 88),
                (-7, 87), (-4, 82)], "#e4e6f2", fold)
        a.poly([(-2, 74), (1, 73), (3, 74), (2, 77), (-1, 77)], "#fafaff", edge)
        a.line([(-12, 77), (-9, 81), (-9, 84)], fold)
    else:
        blue, edge, fold, highlight = "#bccbeb", "#8194bd", "#9eb2da", "#e0e8fa"
        a.pants("#566383", "#44536e", "#7485a2", "#485977")
        a.sleeves(blue, edge, fold, highlight)
        a.coat(blue, edge, fold, y=87)
        a.poly([(-7, 61), (7, 61), (5, 69), (1, 74), (-2, 72), (-6, 67)],
               "#a8bae0", fold)
        a.poly([(-8, 61), (-3, 62), (0, 68), (-4, 70), (-8, 66)], highlight, edge)
        a.poly([(8, 61), (3, 62), (0, 68), (4, 71), (8, 66)], "#d0dcf6", edge)
        a.line([(1, 72), (1, 81), (0, 86)], edge)
        a.dots([(0, 73), (0, 77), (0, 81), (-1, 85)], "#f1f2fb")
        a.poly([(6, 72), (12, 72), (12, 77), (9, 79), (6, 77)], "#b5c5e8", fold)
        a.line([(7, 73), (11, 73)], highlight)
        a.line([(-11, 76), (-8, 81), (-7, 84)], fold)
        a.dots([(-16, 73), (16, 73)], "#f4f6fc")
    return a.image


THEMES = [
    ("pink_photo_knit", "合照同款 · 粉衬衫", pink_photo_knit),
    ("classic_photo_academy", "合照同款 · 黑金学院服", classic_photo_academy),
    ("white_blue_shirts", "合照同款 · 白领结与浅蓝衬衫", white_blue_shirts),
]
