"""Tailored 96-pixel wardrobe overlays drawn for the two approved idle sprites."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter


RABBIT = "tonyangduck"


def canvas(pet):
    image = Image.new("RGBA", (96, 96))
    return image, ImageDraw.Draw(image), pet == RABBIT


def star(pen, x, y, color):
    pen.line((x - 2, y, x + 2, y), fill=color)
    pen.line((x, y - 2, x, y + 2), fill=color)


def berry(pen, x, y, berry_color, edge):
    pen.polygon([(x - 3, y), (x - 1, y - 1), (x + 2, y - 1), (x + 4, y + 1),
                 (x + 3, y + 4), (x + 1, y + 6), (x, y + 6), (x - 2, y + 4)],
                fill=berry_color, outline=edge)
    pen.line((x - 1, y, x + 2, y), fill="#79a16c")
    pen.point((x + 1, y - 2), fill="#79a16c")
    pen.point([(x - 1, y + 2), (x + 2, y + 2), (x + 1, y + 4)], fill="#ffe5b7")


def boot_trim(pen, bunny, edge, top, light):
    for x in ((34, 48) if bunny else (35, 49)):
        pen.polygon([(x, 85), (x + 1, 84), (x + 9, 84), (x + 10, 85),
                     (x + 10, 88), (x + 9, 89), (x + 1, 89), (x, 88)],
                    fill=top, outline=edge)
        pen.line((x + 2, 86, x + 8, 86), fill=light)


def forest_post(pet):
    image, p, bunny = canvas(pet)
    edge, dark, coat, light, trim = (
        ("#2b3f43", "#38616a", "#5f8e82", "#8fafa0", "#f2ce8b") if bunny else
        ("#445235", "#5a7135", "#849551", "#abb774", "#efb867")
    )
    if bunny:
        body = [(36, 64), (43, 65), (54, 65), (58, 63), (61, 68), (62, 75),
                (59, 81), (35, 81), (31, 77), (31, 69)]
        cape = [(34, 64), (40, 63), (45, 66), (52, 65), (57, 63), (61, 67),
                (63, 73), (59, 75), (52, 72), (47, 73), (42, 72), (35, 75), (29, 73), (30, 68)]
    else:
        body = [(35, 63), (41, 63), (49, 65), (60, 62), (64, 70), (63, 83),
                (34, 83), (32, 74), (32, 68)]
        cape = [(33, 63), (39, 62), (47, 65), (54, 65), (61, 62), (66, 65),
                (69, 70), (67, 73), (63, 74), (58, 72), (49, 73), (40, 72),
                (34, 75), (28, 73), (27, 70), (29, 66)]
    p.polygon(body, fill=dark, outline=edge)
    p.line((36, 79, 59, 79), fill=light)
    boot_trim(p, bunny, "#53402e", "#8d6e4c", "#bf9567")
    p.polygon(cape, fill=coat, outline=edge)
    p.line((32, 71, 36, 72, 41, 69, 46, 71), fill=light)
    p.line((51, 70, 57, 69, 61 if bunny else 66, 71), fill=light)
    p.polygon([(43, 65), (50, 65), (48, 68), (46, 69)], fill=trim)
    p.point((47, 67), fill="#fff3c9")
    p.line((40, 69, 53, 77), fill="#684c37", width=2)
    p.polygon([(49, 76), (57, 76), (59, 78), (59, 83), (57, 85), (50, 85), (48, 83), (48, 78)],
              fill="#ae774c", outline="#53362f")
    p.line((49, 79, 51, 82, 56, 82, 58, 79), fill="#e3ab73")
    p.point((54, 82), fill="#ffe5a1")
    leaf_x, leaf_y = (43, 27) if bunny else (48, 24)
    p.polygon([(leaf_x - 4, leaf_y - 3), (leaf_x, leaf_y - 2), (leaf_x + 1, leaf_y + 1),
               (leaf_x + 2, leaf_y - 3), (leaf_x + 6, leaf_y - 5), (leaf_x + 6, leaf_y - 1),
               (leaf_x + 4, leaf_y + 2), (leaf_x + 1, leaf_y + 4), (leaf_x - 2, leaf_y + 2)],
              fill=coat, outline=edge)
    p.line((leaf_x, leaf_y + 2, leaf_x + 4, leaf_y - 2), fill=light)
    return image


def strawberry_picnic(pet):
    image, p, bunny = canvas(pet)
    edge, dark, main, mid, pale = (
        ("#753c4b", "#ad4f65", "#df8192", "#ed9caa", "#ffdfd8") if bunny else
        ("#4b5c51", "#65836c", "#92ae86", "#acbe96", "#f3e4b9")
    )
    cream = "#fff0d3"
    if bunny:
        top = (33, 63, 61, 72)
        skirt = [(37, 72), (56, 72), (62, 82), (62, 85), (59, 87),
                 (55, 85), (52, 87), (47, 85), (43, 87), (39, 85), (34, 86), (31, 84), (33, 79)]
    else:
        top = (30, 62, 66, 73)
        skirt = [(36, 72), (59, 72), (65, 82), (65, 85), (61, 87), (57, 85), (53, 87),
                 (48, 86), (44, 87), (40, 85), (35, 86), (31, 85), (32, 80)]
    p.rounded_rectangle(top, radius=4, fill=cream, outline=edge)
    if bunny:
        p.rounded_rectangle((32, 65, 38, 72), radius=2, fill="#ffe5c9", outline=edge)
        p.rounded_rectangle((55, 65, 61, 72), radius=2, fill="#ffe5c9", outline=edge)
    else:
        p.polygon([(35, 62), (39, 64), (36, 72), (32, 74), (28, 73), (27, 70), (30, 65)],
                  fill=cream, outline=edge)
        p.polygon([(58, 62), (63, 63), (66, 65), (69, 70), (69, 72), (65, 74), (61, 74), (58, 68)],
                  fill=cream, outline=edge)
    p.polygon(skirt, fill=main, outline=edge)
    pattern = Image.new("1", image.size)
    ImageDraw.Draw(pattern).polygon(skirt, fill=1, outline=0)
    for y in range(74, 86):
        for x in range(32, 64):
            if pattern.getpixel((x, y)):
                color = pale if x % 6 < 2 and y % 5 < 2 else mid if x % 6 < 2 or y % 5 < 2 else main
                p.point((x, y), fill=color)
    p.polygon([(38, 64), (43, 65), (46, 68), (52, 68), (56, 64), (58, 65),
               (57, 74), (39, 74)], fill=dark, outline=edge)
    p.line((40, 72, 56, 72), fill=pale, width=2)
    p.polygon([(43, 73), (53, 73), (55, 78), (54, 82), (51, 83), (45, 83), (42, 81)],
              fill=cream, outline=edge)
    berry(p, 48, 75, "#df6772", "#a84e5d")
    berry(p, 42 if bunny else 31, 29 if bunny else 35, "#ec7984", "#954552")
    return image


def gummy_sleep(pet):
    image, p, bunny = canvas(pet)
    edge, deep, shadow, fabric, glow, light, sparkle = (
        ("#493954", "#77628d", "#a287ba", "#bba2d2", "#cbb3df", "#ded0ed", "#ffe1a1") if bunny else
        ("#47675c", "#5c897a", "#7bab97", "#95bdab", "#a8ceb8", "#c5dec7", "#fae1a0")
    )
    # Tailor the outline to the approved sprite rather than approximating its paws.
    sprite_path = Path(__file__).resolve().parents[1] / "assets" / "characters" / pet / "idle" / "00.png"
    with Image.open(sprite_path) as source:
        sprite = source.convert("RGBA")
    mask = sprite.getchannel("A")
    mask.paste(0, (0, 0, 96, 62))
    if bunny:
        for y in range(62, 80):
            for x in range(58, 80):
                r, g, b, a = sprite.getpixel((x, y))
                if a and r > b + 20 and g > b + 10:
                    mask.paste(0, (x, y, 96, y + 1))
                    break
        # The duck's dark bottom edge follows its last yellow row.
        mask.paste(0, (61, 80, 96, 81))
    rim = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(3)))
    for y in range(62, 91):
        for x in range(25, 72):
            if not mask.getpixel((x, y)):
                continue
            side = abs(x - (45 if bunny else 47))
            if y >= 87 or (side >= 13 and y >= 73):
                tone = shadow
            elif side < 9 and 67 <= y <= 83:
                tone = glow if x < 48 and y <= 78 else fabric
            else:
                tone = fabric
            p.point((x, y), fill=tone)

    # Rounded sleeves sit in front of the belly. The ribbed cuffs follow the two
    # original arm silhouettes, including the deer's arms angled outwards.
    if bunny:
        sleeves = [
            ([(33, 64), (38, 64), (41, 67), (41, 72), (38, 76), (32, 76),
              (28, 73), (27, 69), (29, 66)], (30, 66, 38, 72)),
            ([(55, 64), (59, 65), (62, 68), (62, 73), (59, 76), (53, 76),
              (50, 73), (50, 69), (52, 66)], (52, 66, 59, 72)),
        ]
        cuffs = [(29, 72, 33, 74, 37, 74, 39, 73), (51, 73, 54, 74, 59, 74, 61, 72)]
    else:
        sleeves = [
            ([(34, 63), (39, 65), (39, 69), (35, 75), (31, 77), (27, 74),
              (26, 71), (27, 67), (30, 64)], (28, 65, 36, 71)),
            ([(60, 63), (64, 64), (68, 67), (71, 71), (69, 75), (66, 77),
              (62, 75), (58, 69), (57, 66)], (60, 65, 68, 72)),
        ]
        cuffs = [(27, 71, 29, 73, 33, 74, 35, 72), (62, 72, 65, 74, 68, 74, 70, 72)]
    for silhouette, upper in sleeves:
        p.polygon(silhouette, fill=shadow, outline=deep)
        p.ellipse(upper, fill=fabric)
        x0, y0, x1, _ = upper
        p.line((x0 + 2, y0 + 2, x0 + 4, y0 + 1, x1 - 1, y0 + 2), fill=glow)
    for cuff in cuffs:
        p.line(cuff, fill=deep, width=2)
        p.line(cuff, fill=glow)

    p.line((40, 64, 44, 66, 50, 66, 55, 64), fill=shadow, width=2)
    p.line((41, 64, 44, 65, 50, 65, 54, 64), fill=light)
    p.line((46, 68, 46, 82, 45, 85), fill=shadow)
    p.point([(47, 69), (47, 74), (47, 79)], fill=light)
    p.line((41, 82, 38, 84, 36, 86), fill=glow)
    p.line((54, 81, 56, 83, 57, 85), fill=glow)
    for x in ((35, 49) if bunny else (36, 50)):
        p.line((x, 87, x + 3, 86, x + 7, 86, x + 10, 87), fill=deep)
        p.line((x + 2, 88, x + 8, 88), fill=fabric)
    p.rounded_rectangle((51, 75, 57, 80), radius=2, fill=shadow, outline=deep)
    p.line((52, 76, 56, 76), fill=glow)
    star(p, 42, 74, sparkle)
    star(p, 53, 85, sparkle)
    p.point([(42, 70), (56, 70), (42, 80), (39, 85), (57, 83)], fill=light)
    image.paste(edge, (0, 0, 96, 96), rim)
    image.putalpha(mask)

    # The soft crown shading and brim tuck between the ears or antlers.
    cap = [
        (37, 28), (38, 24), (43, 22), (47, 22), (48, 18), (50, 17), (53, 18),
        (52, 21), (50, 24), (51, 28), (49, 30), (39, 30),
    ] if bunny else [
        (38, 26), (39, 22), (43, 20), (48, 21), (51, 18), (52, 15), (55, 15),
        (57, 18), (54, 21), (55, 25), (57, 29), (55, 31), (40, 30),
    ]
    p.polygon(cap, fill=fabric, outline=edge)
    p.line((40, 25 if bunny else 23, 45, 23, 48, 24), fill=glow)
    p.line((40, 28 if bunny else 29, 49 if bunny else 55, 28 if bunny else 29), fill=deep, width=2)
    p.line((40, 27 if bunny else 28, 49 if bunny else 54, 27 if bunny else 28), fill=light)
    star(p, 45 if bunny else 47, 25, sparkle)
    return image


def varsity(pet):
    image, p, bunny = canvas(pet)
    edge, dark, fabric, light, sleeves, cream = (
        ("#292b44", "#394763", "#4d6386", "#8095b3", "#f8e7ce", "#fff0d7") if bunny else
        ("#514755", "#76616b", "#f1ddbc", "#fff0d3", "#4a5e7c", "#405473")
    )
    shoulder_x, end_x = (33, 60) if bunny else (33, 64)
    p.polygon([(shoulder_x, 64), (39, 63), (48, 65), (55, 63), (end_x, 64),
               (end_x + 1, 78), (end_x - 1, 83), (36, 83), (33, 81), (32, 70)],
              fill=fabric, outline=edge)
    if bunny:
        left = [(35, 64), (38, 67), (38, 74), (36, 76), (31, 74), (30, 70), (31, 66)]
        right = [(57, 64), (60, 65), (61, 67), (61, 73), (59, 76), (55, 74), (55, 67)]
        cuff_left, cuff_right = (32, 73, 36, 73), (57, 73, 60, 73)
    else:
        left = [(34, 62), (37, 63), (38, 67), (34, 74), (31, 76), (28, 74), (26, 72), (27, 68)]
        right = [(60, 62), (64, 64), (68, 68), (69, 72), (67, 75), (63, 75), (61, 71), (59, 66)]
        cuff_left, cuff_right = (29, 73, 33, 74), (63, 74, 67, 73)
    for sleeve in (left, right):
        p.polygon(sleeve, fill=sleeves, outline=edge)
    for cuff in (cuff_left, cuff_right):
        p.line(cuff, fill=dark, width=2)
    p.line((40, 64, 45, 67, 51, 67, 56, 64), fill=cream, width=2)
    p.line((48, 67, 48, 81), fill=dark, width=2)
    p.point([(49, 70), (49, 73), (49, 76), (49, 79)], fill=cream)
    p.line((36, 81, end_x - 2, 81), fill=dark, width=2)
    p.line((38, 80, end_x - 3, 80), fill=light)
    p.line((53, 74, 56, 77), fill=dark)
    p.line((42, 75, 39, 78), fill=dark)
    p.ellipse((40, 69, 45, 74), fill=cream, outline=light)
    p.line((41, 72, 42, 71, 44, 72), fill=dark)
    cap = [(33, 30), (37, 26), (45, 25), (50, 26), (53, 29), (59, 29),
           (59, 31), (52, 32), (38, 31)] if bunny else [
               (36, 26), (39, 22), (43, 20), (52, 20), (55, 24), (65, 25),
               (65, 27), (58, 29), (41, 29),
           ]
    p.polygon(cap, fill=fabric, outline=edge)
    p.line((37 if bunny else 40, 29 if bunny else 26, 50 if bunny else 62, 30 if bunny else 26),
           fill=cream)
    p.line((40 if bunny else 43, 27 if bunny else 22, 46 if bunny else 51, 27 if bunny else 22),
           fill=light)
    return image


def chestnut_knit(pet):
    image, p, bunny = canvas(pet)
    edge, dark, fabric, light, cream, scarf = (
        ("#4d3e56", "#73677e", "#9a86a1", "#c5a7bd", "#ffeadb", "#545874") if bunny else
        ("#695b60", "#a29192", "#d8caca", "#efdfdc", "#ffefd6", "#7b858e")
    )
    if bunny:
        sweater = [(35, 62), (40, 64), (53, 64), (58, 62), (62, 66), (63, 72),
                   (61, 76), (61, 83), (58, 86), (35, 86), (32, 84), (32, 77),
                   (28, 74), (28, 69), (30, 65)]
        cuffs = [(30, 72, 34, 75), (58, 73, 61, 75)]
    else:
        sweater = [(34, 62), (41, 62), (49, 64), (58, 62), (64, 63), (69, 67),
                   (71, 72), (68, 76), (62, 76), (62, 84), (60, 86), (34, 86),
                   (32, 84), (32, 77), (28, 76), (25, 73), (26, 69), (29, 65)]
        cuffs = [(27, 72, 33, 75), (63, 73, 69, 75)]
    p.polygon(sweater, fill=fabric, outline=edge)
    p.line((35, 79, 59, 79), fill=dark)
    if bunny:
        p.line((35, 73, 59, 73), fill=dark)
        p.line((35, 77, 59, 77), fill=dark)
    p.line((34, 84, 60, 84), fill=dark, width=2)
    p.line((36, 82, 58, 82), fill=light)
    for x in range(36, 60, 3):
        p.line((x, 82, x, 85), fill=dark)
    p.line((45, 69, 45, 79), fill=dark)
    for x in (38, 51, 55):
        for y in (71, 75):
            p.line((x, y, x + 1, y + 2, x + 2, y), fill=cream)
            p.point((x + 1, y + 3), fill=dark)
    p.point([(46, 71), (46, 74), (46, 77)], fill=cream)
    for cuff in cuffs:
        p.rectangle(cuff, fill=dark)
        p.line((cuff[0] + 1, cuff[1] + 1, cuff[2] - 1, cuff[1] + 1), fill=light)
    p.polygon([(36, 63), (40, 63), (46, 66), (52, 66), (57, 63), (60, 64),
               (58, 68), (53, 70), (49, 70), (52, 74), (52, 78), (49, 79),
               (46, 76), (43, 70), (37, 68), (35, 66)], fill=scarf, outline=edge)
    p.line((38, 65, 44, 68, 51, 68, 57, 65), fill=cream)
    p.line((49, 76, 51, 76), fill=cream)
    p.point((50, 78), fill=light)
    return image


THEMES = [
    ("forest_post", "森林邮差", forest_post),
    ("strawberry_picnic", "草莓野餐", strawberry_picnic),
    ("gummy_sleep", "软糖星星睡衣", gummy_sleep),
    ("retro_varsity", "复古棒球搭档", varsity),
    ("chestnut_knit", "雾紫针织搭档", chestnut_knit),
]
