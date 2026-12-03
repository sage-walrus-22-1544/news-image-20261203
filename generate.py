#!/usr/bin/env python3
"""Draw Thursday 3 December 2026's world news as one 1024x1024 PNG.

A newspaper front page: a navy masthead naming the day, a full-width
lead on the Russian strikes on Ukraine, four flashpoint figures, the
rest of the day in six region sections arranged in two columns, a "Day
in numbers" strip and a sources footer.

Deterministic: no network, no clock, no randomness, and Pillow writes
no timestamps into PNG files, so every run writes byte-identical
output. Every story below was checked against public reporting dated
3 December 2026 (One Turn day summary, BBC, The Guardian, Al Jazeera,
Reuters, AFP, France 24, CNN, Japan Times, Qatar Tribune, Dawn,
10things.news). Two deaths widely reported on 3 December -- Warren
Buffett and Michael Caine -- are deliberately left out: both men died
on 1 December, so neither death is 3 December news.
"""

import os

from PIL import Image, ImageDraw, ImageFont

SIDE = 1024
MARGIN = 28
FONT_DIR = "/usr/share/fonts/truetype/dejavu"

# Newsprint palette.
PAPER = (247, 243, 234)
CARD = (255, 253, 247)
INK = (24, 24, 22)
SOFT = (96, 96, 90)
RULE = (186, 178, 164)
NAVY = (16, 30, 54)
NAVY_LIGHT = (38, 58, 92)
RED = (168, 28, 28)
GOLD = (176, 132, 30)
CREAM = (250, 246, 236)
PALE = (190, 200, 220)
PALE_GOLD = (214, 196, 140)

MASTHEAD_H = 86

LEAD_KICKER = "LEAD  ·  KYIV UNDER FIRE"
LEAD_HEAD = "RUSSIAN STRIKES KILL 25 ACROSS UKRAINE"
LEAD_DEK = (
    "Drone and missile attacks kill at least 25 people across Ukraine "
    "and damage the German embassy in Kyiv. At NATO talks in Brussels, "
    "the US warns the war risks spreading as Poland urges allies to "
    "shoot down Russian missiles."
)
LEAD_NOTE = ("Six die at a Kharkiv bus station and eight in Kyiv; "
             "a shopping centre in the capital is hit.")

FLASHPOINTS = [
    ("25", "killed in Russian\nstrikes on Ukraine"),
    ("17", "killed in Papua\nunrest in Indonesia"),
    ("5,366", "Nepal flood dead\nas missing declared"),
    ("112", "bodies found in Cape\nTown warehouse"),
]

# Region sections: left column, then right column, three rows.
# (title, accent colour, headlines)
LEFT_SECTIONS = [
    ("EUROPE & UKRAINE", (28, 68, 128), [
        "Rubio warns Ukraine war could spread",
        "39 Ukrainian drones enter Estonian airspace",
        "France expels 2 Russians in drone incident",
        "MEP Rima Hassan guilty over 1972 post",
        "Spain's Vox demands deportations in talks",
        "Puigdemont plans return to Catalonia",
    ]),
    ("ASIA-PACIFIC", (20, 96, 84), [
        "Kim meets Xi in Beijing on first state visit",
        "China air patrols as Japan tensions rise",
        "Putin hosts Pakistan's Sharif in Moscow",
        "17 killed in Papua unrest",
        "Nepal flood toll nearly doubles to 5,366",
        "PNG rejects Bougainville independence bid",
    ]),
    ("AFRICA", (148, 92, 16), [
        "UAE quits Sudan peace group",
        "UN warns of famine in three African nations",
        "Cape Town finds 112 bodies in cremation probe",
        "Congo tests Ebola vaccine as toll passes 6,000",
    ]),
]
RIGHT_SECTIONS = [
    ("MIDDLE EAST", (146, 32, 28), [
        "Houthi missile debris injures 4 in Riyadh",
        "LNG carrier hit in Hormuz; Trump drops Iran deal",
        "Pope condemns settler attacks on churches",
        "Israel dismantles 6 settler outposts",
        "Eisenkot seals deals, nears ousting Netanyahu",
        "Trump clears Syria for US military aid",
    ]),
    ("AMERICAS", (102, 58, 128), [
        "Senate passes Epstein files bill unanimously",
        "Nvidia's Huang grilled over chips reaching China",
        "Supreme Court weighs AR-15 bans",
        "Record storm floods Southern California",
        "El Salvador mass trial of 500+ gang suspects",
    ]),
    ("WORLD & MORE", (70, 70, 70), [
        "Norway party ousts Nobel Peace Prize chair",
        "Ford to end Cologne car output in 2028",
        "India expands legislatures in Modi overhaul",
    ]),
]

# Every figure here also appears in a story above.
DAY_NUMBERS = [
    ("25", "killed in Russian strikes"),
    ("17", "killed in Papua unrest"),
    ("5,366", "Nepal flood dead"),
    ("112", "bodies in Cape Town"),
    ("500+", "gang suspects on trial"),
    ("6,000+", "Ebola dead in Congo"),
]

SOURCES_LINE = ("Sources: One Turn, BBC, The Guardian, Al Jazeera, Reuters, "
                "AFP, France 24, CNN, Japan Times, Qatar Tribune, Dawn, "
                "10things.news")
DATE_LINE = ("All stories happened or were first reported on Thursday "
             "3 December 2026; Buffett and Caine died on 1 December and "
             "are not shown as this day's news.")


class Fonts:
    """Lazily loaded DejaVu faces, cached by (face, size)."""

    def __init__(self):
        self._cache = {}

    def get(self, face, size):
        key = (face, size)
        if key not in self._cache:
            self._cache[key] = ImageFont.truetype(
                os.path.join(FONT_DIR, face), size)
        return self._cache[key]

    def serif_b(self, size):
        return self.get("DejaVuSerif-Bold.ttf", size)

    def sans(self, size):
        return self.get("DejaVuSans.ttf", size)

    def sans_b(self, size):
        return self.get("DejaVuSans-Bold.ttf", size)


def wrap_text(draw, text, font, width):
    """Greedy word wrap of `text` to a pixel width."""
    lines = []
    current = ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_lines(draw, text, font, width, max_lines):
    """Wrap `text`; shrink the font until it fits in `max_lines`."""
    size = font.size
    face = font.path
    while size > 10:
        f = ImageFont.truetype(face, size)
        lines = wrap_text(draw, text, f, width)
        if len(lines) <= max_lines:
            return f, lines
        size -= 1
    return ImageFont.truetype(face, 10), wrap_text(
        draw, text, ImageFont.truetype(face, 10), width)


def centre(draw, cx, y, text, font, fill):
    draw.text((cx - draw.textlength(text, font=font) / 2, y),
              text, font=font, fill=fill)


def paint_masthead(d, fonts):
    d.rectangle([0, 0, SIDE, MASTHEAD_H], fill=NAVY)
    d.text((MARGIN, 8), "THE WORLD IN ONE PAGE",
           font=fonts.serif_b(44), fill=CREAM)
    d.text((MARGIN, 60), "THURSDAY 3 DECEMBER 2026  ·  ONE DAY, ONE PAGE",
           font=fonts.sans_b(16), fill=PALE_GOLD)
    tag = "make.fun · news-image-20261203"
    d.text((SIDE - MARGIN - d.textlength(tag, font=fonts.sans(14)), 62),
           tag, font=fonts.sans(14), fill=PALE)
    d.rectangle([0, MASTHEAD_H, SIDE, MASTHEAD_H + 4], fill=GOLD)


def paint_lead(d, fonts):
    """Full-width lead story; returns the y below it."""
    x0 = MARGIN
    x1 = SIDE - MARGIN
    y = MASTHEAD_H + 14
    d.text((x0, y), LEAD_KICKER, font=fonts.sans_b(15), fill=RED)
    head_font, head_lines = fit_lines(
        d, LEAD_HEAD, fonts.sans_b(38), x1 - x0, 2)
    hy = y + 22
    for line in head_lines:
        d.text((x0, hy), line, font=head_font, fill=INK)
        hy += head_font.size + 6
    ty = hy + 6
    for line in wrap_text(d, LEAD_DEK, fonts.sans(19), x1 - x0):
        d.text((x0, ty), line, font=fonts.sans(19), fill=INK)
        ty += 24
    d.text((x0, ty + 4), LEAD_NOTE, font=fonts.sans(15), fill=SOFT)
    d.line([x0, ty + 34, x1, ty + 34], fill=RULE, width=2)
    return ty + 46


def paint_flashpoints(d, fonts, top):
    """Four figure boxes in a row; returns the y below them."""
    x0 = MARGIN
    x1 = SIDE - MARGIN
    gap = 14
    bw = (x1 - x0 - 3 * gap) // 4
    bh = 88
    for i, (num, label) in enumerate(FLASHPOINTS):
        bx = x0 + i * (bw + gap)
        d.rectangle([bx, top, bx + bw, top + bh], fill=CARD)
        d.rectangle([bx, top, bx + bw, top + 4], fill=RED)
        centre(d, bx + bw // 2, top + 13, num, fonts.sans_b(26), INK)
        ly = top + 48
        for line in label.split("\n"):
            centre(d, bx + bw // 2, ly, line, fonts.sans(13), INK)
            ly += 17
    d.line([x0, top + bh + 12, x1, top + bh + 12], fill=RULE, width=2)
    return top + bh + 26


def paint_section(d, fonts, x, y, width, title, colour, items):
    """One region card; returns the y below it."""
    wrapped = [fit_lines(d, head, fonts.sans_b(14), width - 40, 2)
               for head in items]
    # One pitch per item, plus a second line's height where a headline
    # wraps; the card height is computed from the wrapped lines.
    body = sum(17 * len(lines) + 4 for _f, lines in wrapped)
    height = 36 + body + 8
    d.rectangle([x, y, x + width, y + height], fill=CARD)
    d.rectangle([x, y, x + width, y + 4], fill=colour)
    d.text((x + 12, y + 11), title, font=fonts.sans_b(14), fill=colour)
    sy = y + 36
    for (font, lines) in wrapped:
        for j, line in enumerate(lines):
            if j == 0:
                d.rectangle([x + 12, sy + 5, x + 17, sy + 10], fill=colour)
            d.text((x + 24, sy), line, font=font, fill=INK)
            sy += 17
        sy += 4
    return y + height


def paint_sections(d, fonts, top):
    """Six region cards in two columns, three rows; returns y below."""
    x0 = MARGIN
    x1 = SIDE - MARGIN
    gap = 16
    cw = (x1 - x0 - gap) // 2
    y = top
    for row in range(3):
        left = LEFT_SECTIONS[row]
        right = RIGHT_SECTIONS[row]
        end_l = paint_section(d, fonts, x0, y, cw, *left)
        end_r = paint_section(d, fonts, x0 + cw + gap, y, cw, *right)
        y = max(end_l, end_r) + 10
    return y - 12


def paint_numbers(d, fonts, top):
    """Navy 'Day in numbers' strip; returns the y below it."""
    x0 = MARGIN
    x1 = SIDE - MARGIN
    h = 80
    d.rectangle([x0, top, x1, top + h], fill=NAVY)
    d.text((x0 + 12, top + 8), "THE DAY IN NUMBERS",
           font=fonts.sans_b(14), fill=PALE_GOLD)
    cell = (x1 - x0) // len(DAY_NUMBERS)
    for i, (num, label) in enumerate(DAY_NUMBERS):
        ccx = x0 + i * cell + cell // 2
        if i:
            d.line([x0 + i * cell, top + 34, x0 + i * cell, top + 76],
                   fill=(70, 90, 120), width=1)
        centre(d, ccx, top + 30, num, fonts.sans_b(20), CREAM)
        ly = top + 56
        for line in label.split("\n"):
            centre(d, ccx, ly, line, fonts.sans(10), PALE)
            ly += 12
    return top + h


def paint_footer(d, fonts, top):
    fy = top + 8
    d.text((MARGIN, fy), SOURCES_LINE, font=fonts.sans(12), fill=SOFT)
    d.text((MARGIN, fy + 16), DATE_LINE, font=fonts.sans(12), fill=SOFT)
    end = fy + 28
    assert end <= SIDE, f"layout overflow: footer ends at {end}"
    return end


def render():
    img = Image.new("RGB", (SIDE, SIDE), PAPER)
    d = ImageDraw.Draw(img)
    fonts = Fonts()
    paint_masthead(d, fonts)
    after_lead = paint_lead(d, fonts)
    after_flash = paint_flashpoints(d, fonts, after_lead)
    after_grid = paint_sections(d, fonts, after_flash)
    after_numbers = paint_numbers(d, fonts, after_grid + 12)
    end = paint_footer(d, fonts, after_numbers)
    print(f"layout: lead ends {after_lead}, flashpoints end {after_flash}, "
          f"grid ends {after_grid}, numbers end {after_numbers}, "
          f"footer ends {end}")
    return img


def main():
    img = render()
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "entry.png")
    img.save(out, format="PNG", optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
