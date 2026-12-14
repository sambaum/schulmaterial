#!/usr/bin/env python3
"""Generates letter-writing practice sheets (A4, PDF) for first graders.

Usage:
    python3 generate.py                 # all letters A-Z: one PDF per letter + Buchstaben-Alle.pdf
    python3 generate.py A B C           # only these letters
    python3 generate.py -o folder A     # other output folder (default: out)

Requires: reportlab (use ./generate.sh, it sets up the venv)
"""
import argparse
import math
import os

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from glyphs import GLYPHS, LETTERS

PX = 0.75                      # 1 px = 0.75 pt (96 dpi)
W, H = 794, 1123               # page size in px
S = 24                         # letter unit in px
ROW_H = 84
TOP, MID, BASE, DESC = 9, 33, 57, 75
CELL_W = 92
CELLS = 6
BOW, BOLD = 'Helvetica', 'Helvetica-Bold'

INK = '#1f2430'
GREEN = '#137a6b'
GREY = '#6b7280'
DOT = '#2b303b'


class Page:
    def __init__(self, c):
        self.c = c

    # --- helpers: coordinates in px, origin top left ---
    def X(self, x):
        return x * PX

    def Y(self, y):
        return A4[1] - y * PX

    def color(self, hexcol, fill=False):
        (self.c.setFillColor if fill else self.c.setStrokeColor)(hexcol)

    def text(self, x, y, s, size, font=BOW, col=INK, align='l'):
        c = self.c
        c.setFont(font, size * PX)
        c.setFillColor(col)
        w = stringWidth(s, font, size * PX)
        if align == 'c':
            x_pt = self.X(x) - w / 2
        elif align == 'r':
            x_pt = self.X(x) - w
        else:
            x_pt = self.X(x)
        c.drawString(x_pt, self.Y(y), s)

    def width(self, s, size, font=BOW):
        return stringWidth(s, font, size * PX) / PX

    def line(self, x1, y1, x2, y2, col, w, dash=None):
        c = self.c
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(w * PX)
        if dash:
            c.setDash([d * PX for d in dash])
        c.line(self.X(x1), self.Y(y1), self.X(x2), self.Y(y2))
        c.restoreState()

    def polyline(self, pts, col, w, dash=None, round_caps=True, fill=None, close=False):
        c = self.c
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(w * PX)
        c.setLineCap(1 if round_caps else 0)
        c.setLineJoin(1)
        if dash:
            c.setDash([d * PX for d in dash])
        p = c.beginPath()
        p.moveTo(self.X(pts[0][0]), self.Y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(self.X(x), self.Y(y))
        if close:
            p.close()
        if fill:
            c.setFillColor(fill)
        c.drawPath(p, stroke=1, fill=1 if fill else 0)
        c.restoreState()

    def bezier(self, p0, c1, c2, p1, col, w, dash=None):
        c = self.c
        c.saveState()
        c.setStrokeColor(col)
        c.setLineWidth(w * PX)
        c.setLineCap(1)
        if dash:
            c.setDash([d * PX for d in dash])
        p = c.beginPath()
        p.moveTo(self.X(p0[0]), self.Y(p0[1]))
        p.curveTo(self.X(c1[0]), self.Y(c1[1]), self.X(c2[0]), self.Y(c2[1]),
                  self.X(p1[0]), self.Y(p1[1]))
        c.drawPath(p, stroke=1, fill=0)
        c.restoreState()

    def dot(self, x, y, r, col):
        c = self.c
        c.saveState()
        c.setFillColor(col)
        c.circle(self.X(x), self.Y(y), r * PX, stroke=0, fill=1)
        c.restoreState()

    def rrect(self, x, y, w, h, r, stroke=None, sw=1, fill=None):
        c = self.c
        c.saveState()
        if stroke:
            c.setStrokeColor(stroke)
            c.setLineWidth(sw * PX)
        if fill:
            c.setFillColor(fill)
        c.roundRect(self.X(x), self.Y(y + h), w * PX, h * PX, r * PX,
                    stroke=1 if stroke else 0, fill=1 if fill else 0)
        c.restoreState()


def quad(p0, q, p1):
    """Quadratic curve -> cubic control points."""
    c1 = (p0[0] + 2 / 3 * (q[0] - p0[0]), p0[1] + 2 / 3 * (q[1] - p0[1]))
    c2 = (p1[0] + 2 / 3 * (q[0] - p1[0]), p1[1] + 2 / 3 * (q[1] - p1[1]))
    return p0, c1, c2, p1


# ---------------- icons ----------------
def icon_trace(pg, x, y):
    t = lambda px, py: (x + px, y + py)
    pg.bezier(t(5, 27), t(9, 6), t(22, 5), t(30, 22), GREY, 3.5, dash=[0.1, 7])
    pg.polyline([t(23, 24), t(31, 24), t(30, 15)], INK, 3)


def eye(pg, x, y, col, lw, scale=1.0, pupil=True):
    t = lambda px, py: (x + px * scale, y + py * scale)
    for a, q, b in (((0, 8), (11, -3), (22, 8)), ((22, 8), (11, 19), (0, 8))):
        p0, c1, c2, p1 = quad(t(*a), t(*q), t(*b))
        pg.bezier(p0, c1, c2, p1, col, lw)
    if pupil:
        pg.dot(*t(11, 8), 3.2 * scale, col)


def icon_copy(pg, x, y):
    eye(pg, x + 2, y + 9, INK, 3, scale=1.1)
    pg.polyline([(x + 29, y + 17), (x + 38, y + 17)], INK, 3)
    pg.polyline([(x + 33, y + 12), (x + 38, y + 17), (x + 33, y + 22)], INK, 3)


def pencil(pg, x, y, col, lw, fill=None, scale=1.0):
    t = lambda px, py: (x + px * scale, y + py * scale)
    pg.polyline([t(6, 29), t(9, 20), t(27, 4), t(33, 10), t(15, 26)], col, lw,
                fill=fill, close=True)
    pg.polyline([t(24, 7), t(30, 13)], col, lw)


def star(pg, cx, cy, size, fill, col=INK):
    pts = [(12, 2), (15, 9), (22, 9.5), (16.5, 14), (18.5, 21.5), (12, 17.5),
           (5.5, 21.5), (7.5, 14), (2, 9.5), (9, 9)]
    k = size / 24.0
    pg.polyline([(cx + (px - 12) * k, cy + (py - 12) * k) for px, py in pts],
                col, 1.5, fill=fill, close=True)


# ---------------- letters ----------------
def glyph_px(strokes, cx, oy):
    """Convert strokes to row coordinates (px)."""
    return [[(cx + x * S, oy + BASE - y * S) for x, y in st] for st in strokes]


def dotted_points(strokes, spacing=7.0, min_gap=6.5, same_line=4.5, corner_deg=30):
    """Dot positions along all strokes.

    Each stroke is cut at sharp corners; every piece is resampled evenly with
    dots on both ends, so corners and stroke ends always get a dot. A dot that
    is closer than min_gap to a dot of an EARLIER stroke AND lies within
    same_line of that stroke is skipped, so lines traced twice get single dots
    (while a second leg that merely approaches, like at the tip of an A, keeps its dots)."""
    placed, earlier_strokes = [], []
    for st in strokes:
        if len(st) < 2:
            placed.append(st[0])               # i/j dot
            continue
        pieces, cur = [], [st[0]]
        for i in range(1, len(st)):
            cur.append(st[i])
            if i + 1 < len(st):
                a1 = math.atan2(st[i][1] - st[i - 1][1], st[i][0] - st[i - 1][0])
                a2 = math.atan2(st[i + 1][1] - st[i][1], st[i + 1][0] - st[i][0])
                if abs((math.degrees(a2 - a1) + 180) % 360 - 180) > corner_deg:
                    pieces.append(cur)
                    cur = [st[i]]
        pieces.append(cur)

        earlier = list(placed)
        mine = []
        for piece in pieces:
            cum = [0.0]
            for (x0, y0), (x1, y1) in zip(piece, piece[1:]):
                cum.append(cum[-1] + math.hypot(x1 - x0, y1 - y0))
            n = max(1, round(cum[-1] / spacing))
            j = 0
            for k in range(n + 1):
                d = cum[-1] * k / n
                while j < len(piece) - 2 and cum[j + 1] < d:
                    j += 1
                seg = cum[j + 1] - cum[j] or 1.0
                t = (d - cum[j]) / seg
                x = piece[j][0] + (piece[j + 1][0] - piece[j][0]) * t
                y = piece[j][1] + (piece[j + 1][1] - piece[j][1]) * t
                if mine and math.hypot(x - mine[-1][0], y - mine[-1][1]) < 0.5:
                    continue                   # shared corner of two pieces
                near_dot = any(math.hypot(x - q[0], y - q[1]) < min_gap for q in earlier)
                if not (near_dot and dist_to_strokes((x, y), earlier_strokes) <= same_line):
                    mine.append((x, y))
        placed.extend(mine)
        fill_gaps(st, placed, earlier_strokes, near=min_gap, max_run=1.5 * spacing)
        earlier_strokes.append(st)
    return placed


def dist_to_strokes(p, strokes):
    """Smallest distance from point p to any of the given polylines."""
    best = 1e9
    for st in strokes:
        for (x0, y0), (x1, y1) in zip(st, st[1:]):
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy or 1.0
            t = max(0.0, min(1.0, ((p[0] - x0) * dx + (p[1] - y0) * dy) / L2))
            best = min(best, math.hypot(p[0] - (x0 + t * dx), p[1] - (y0 + t * dy)))
    return best


def fill_gaps(st, placed, others, near, max_run):
    """Walk along a stroke and add a dot wherever the line would otherwise have
    a hole: after max_run without a dot nearby, and at the stroke ends. An end
    that sits on an earlier stroke (a junction) only needs a dot nearby; a free
    end needs one right on it."""
    def covered(x, y, r):
        return any(math.hypot(x - q[0], y - q[1]) <= r for q in placed)

    def end_ok(p):
        return covered(*p, near if dist_to_strokes(p, others) <= 2 else 3.5)

    if not end_ok(st[0]):
        placed.append(st[0])
    run = 0.0
    for (x0, y0), (x1, y1) in zip(st, st[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(seg))
        for k in range(1, steps + 1):
            x = x0 + (x1 - x0) * k / steps
            y = y0 + (y1 - y0) * k / steps
            run += seg / steps
            if covered(x, y, near):
                run = 0.0
            elif run >= max_run:
                placed.append((x, y))
                run = 0.0
    if not end_ok(st[-1]):
        placed.append(st[-1])


def draw_letter(pg, ch, cx, oy, mode):
    strokes = glyph_px(GLYPHS[ch], cx, oy)
    for st in strokes:
        if len(st) == 1:                      # i/j dot
            if mode == 'model':
                pg.dot(st[0][0], st[0][1], 3.6, INK)
            continue                          # trace mode: part of dotted_points
        if mode == 'model':
            pg.polyline(st, INK, 4.5)
    if mode == 'trace':
        pts = dotted_points(strokes)
        for x, y in pts:                       # white halo keeps dots visible on guide lines
            pg.dot(x, y, 3.8, '#ffffff')
        for x, y in pts:
            pg.dot(x, y, 2.0, DOT)


def draw_row(pg, x, y, n, ch, mode):
    """One row: number, writing box with 6 cells, checkbox."""
    cy = y + ROW_H / 2 + 2
    # number
    pg.dot(x + 15, cy, 15, INK)
    pg.text(x + 15, cy + 5.5, str(n), 16, BOLD, '#ffffff', 'c')
    bx = x + 42
    by = y
    bw, bh = CELLS * CELL_W + 4, ROW_H + 4
    c = pg.c
    c.saveState()
    p = c.beginPath()
    p.roundRect(pg.X(bx), pg.Y(by + bh), bw * PX, bh * PX, 10 * PX)
    c.clipPath(p, stroke=0, fill=0)
    ox, oy = bx + 2, by + 2
    if mode == 'copy':
        c.setFillColor('#eceff7')
        c.rect(pg.X(ox), pg.Y(oy + ROW_H), CELL_W * PX, ROW_H * PX, stroke=0, fill=1)
    pg.line(ox, oy + TOP, ox + 556, oy + TOP, '#8ea6dc', 1.5)
    pg.line(ox, oy + MID, ox + 556, oy + MID, '#8ea6dc', 1.5, dash=[6, 6])
    pg.line(ox, oy + BASE, ox + 556, oy + BASE, '#3f5fb4', 2)
    pg.line(ox, oy + DESC, ox + 556, oy + DESC, '#b9c3e6', 1, dash=[3, 4])
    for i in range(1, CELLS):
        pg.line(ox + i * CELL_W, oy + 5, ox + i * CELL_W, oy + ROW_H - 5, '#9aa3b5', 2)
    for i in range(CELLS):
        cx = ox + i * CELL_W + CELL_W / 2
        if mode == 'trace':
            draw_letter(pg, ch, cx, oy, 'trace')
        elif mode == 'copy' and i == 0:
            draw_letter(pg, ch, cx, oy, 'model')
    if mode == 'copy':
        eye(pg, ox + 4, oy + 4, '#6b7384', 2, scale=0.75)
    if mode == 'free':
        pencil(pg, ox + 2, oy + 3, '#6b7384', 2, scale=0.7)
    c.restoreState()
    pg.rrect(bx, by, bw, bh, 10, stroke='#d5dae4', sw=2)
    # checkbox + "Nice!"
    kx = bx + bw + 12
    pg.rrect(kx, cy - 15, 30, 30, 6, stroke=INK, sw=3, fill='#ffffff')
    pg.text(kx + 38, cy + 5, 'Schön!', 15, BOLD)


def draw_page(c, up):
    lo = up.lower()
    pg = Page(c)
    ml = 48
    # header
    pg.dot(ml + 38, 40 + 38, 36, '#ffffff')
    c.saveState()
    c.setStrokeColor(GREEN)
    c.setLineWidth(4 * PX)
    c.circle(pg.X(ml + 38), pg.Y(40 + 38), 36 * PX, stroke=1, fill=0)
    c.restoreState()
    pg.text(ml + 38, 40 + 38 + 14, up + lo, 40, BOLD, GREEN, 'c')
    pg.text(ml + 76 + 18, 40 + 40, f'Mein {up}-Test', 38, BOLD)
    pg.text(ml + 76 + 18, 40 + 60, f'Schreibe die Buchstaben {up} und {lo} schön.', 14, BOW, '#4a5160')
    pg.text(ml + 76 + 18, 40 + 77, 'Nimm dir Zeit!', 14, BOW, '#4a5160')
    fx = W - ml - 250
    pg.text(fx, 40 + 28, 'Name', 16, BOLD)
    pg.line(fx + pg.width('Name', 16) + 8, 40 + 30, fx + 250, 40 + 30, INK, 2)
    pg.text(fx, 40 + 68, 'Datum', 16, BOLD)
    pg.line(fx + pg.width('Datum', 16) + 8, 40 + 70, fx + 250, 40 + 70, INK, 2)
    # note for adults
    by = 40 + 76 + 14
    pg.rrect(ml, by, W - 2 * ml, 38, 12, stroke='#f2b632', sw=2, fill='#fff8e1')
    msg = 'Erwachsene: Kästchen ankreuzen, wenn alle Buchstaben der Zeile schön geschrieben sind.'
    size = 15
    while pg.width(msg, size) > W - 2 * ml - 32:
        size -= 0.5
    pg.text(ml + 16, by + 25, msg, size, BOLD)
    # rows
    y = by + 38 + 14
    sections = [
        (0, '1  Nachfahren', 'Fahre den Punkten nach.', icon_trace),
        (2, '2  Abschreiben', 'Schreibe in jedes leere Feld denselben Buchstaben (5 Stück).', icon_copy),
        (4, '3  Selbst schreiben', 'Ein Buchstabe pro Feld, 6 Stück.',
         lambda pg_, x_, y_: pencil(pg_, x_, y_, INK, 3, fill='#f2b632')),
    ]
    rows = [(up, 'trace'), (lo, 'trace'), (up, 'copy'), (lo, 'copy'), (up, 'free'), (lo, 'free')]
    for i, (ch, mode) in enumerate(rows):
        for idx, title, hint, icon in sections:
            if idx == i:
                y += 16
                icon(pg, ml, y)
                pg.text(ml + 52, y + 24, title, 19, BOLD, GREEN)
                pg.text(ml + 52 + pg.width(title, 19) + 20, y + 24, hint, 14, BOW, '#4a5160')
                y += 34 + 8
        draw_row(pg, ml, y, i + 1, ch, mode)
        y += ROW_H + 4 + 12
    # footer
    fh = 84
    fy = H - 40 - fh
    pg.rrect(ml, fy, W - 2 * ml, fh, 14, stroke=GREEN, sw=3)
    cy = fy + fh / 2
    x = ml + 20
    pg.text(x, cy + 8, 'Meine Punkte', 22, BOLD)
    x += pg.width('Meine Punkte', 22) + 16
    pg.line(x, cy + 14, x + 70, cy + 14, INK, 3)
    x += 70 + 16
    pg.text(x, cy + 8, 'von 6', 22, BOLD)
    sx_right = W - ml - 20
    for k in range(6):
        star(pg, sx_right - 17 - (5 - k) * 40, cy - 12, 34, '#ffffff')
    pg.text(sx_right, cy + 28, 'Für jede schöne Zeile einen Stern ausmalen', 13, BOW, '#4a5160', 'r')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('letters', nargs='*', help='uppercase letters (default: all)')
    ap.add_argument('-o', '--output', default='out')
    a = ap.parse_args()
    letters = [x.upper() for x in a.letters] or LETTERS
    for l in letters:
        if l not in GLYPHS or l.lower() not in GLYPHS:
            raise SystemExit(f'Letter {l} is not defined (yet)')
    os.makedirs(a.output, exist_ok=True)
    for l in letters:
        path = os.path.join(a.output, f'Buchstabe-{l}.pdf')
        c = canvas.Canvas(path, pagesize=A4)
        c.setTitle(f'Buchstaben-Test {l}, 1. Klasse')
        draw_page(c, l)
        c.showPage()
        c.save()
        print('done:', path)
    if len(letters) > 1:                       # one PDF with all pages, for review
        name = 'Buchstaben-Alle.pdf' if not a.letters else 'Buchstaben-Auswahl.pdf'
        path = os.path.join(a.output, name)
        c = canvas.Canvas(path, pagesize=A4)
        c.setTitle('Buchstaben-Tests 1. Klasse')
        for l in letters:
            draw_page(c, l)
            c.showPage()
        c.save()
        print('done:', path)


if __name__ == '__main__':
    main()
