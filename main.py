"""Draw a proud golden retriever denying an exploded sofa cushion.

Pure standard library: shapes are rasterised into an RGB buffer and the
buffer is encoded as a PNG with zlib/struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
PX = bytearray(W * H * 3)


def put(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PX[i:i + 3] = bytes(colour)


def rect(x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(H, y1)):
        row = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = row + x * 3
            PX[i:i + 3] = bytes(colour)


def ellipse(cx, cy, rx, ry, colour):
    for y in range(cy - ry, cy + ry + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        span = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
        rect(cx - span, y, cx + span + 1, y + 1, colour)


def ring_ellipse(cx, cy, rx, ry, colour, inner):
    ellipse(cx, cy, rx, ry, colour)
    ellipse(cx, cy, max(1, rx - 7), max(1, ry - 7), inner)


def polygon(points, colour):
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        hits = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                hits.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        hits.sort()
        for a, b in zip(hits[::2], hits[1::2]):
            rect(int(a), y, int(b) + 1, y + 1, colour)


def line(x0, y0, x1, y1, colour, width=7):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = width // 2
    for s in range(steps + 1):
        x = round(x0 + (x1 - x0) * s / steps)
        y = round(y0 + (y1 - y0) * s / steps)
        ellipse(x, y, r, r, colour)


def cloud(cx, cy, scale, seed):
    """A puff of cushion stuffing: overlapping white lobes, grey rim."""
    lobes = [(-42, 8, 34), (-14, -16, 40), (20, -10, 36), (46, 12, 30),
             (0, 16, 38)]
    for dx, dy, r in lobes:
        rr = int(r * scale)
        ellipse(cx + int(dx * scale), cy + int(dy * scale), rr, int(rr * 0.78),
                (196, 205, 214))
    for dx, dy, r in lobes:
        rr = int(r * scale) - 4
        ellipse(cx + int(dx * scale), cy + int(dy * scale) - 3, rr,
                int(rr * 0.78), (252, 252, 250))
    if seed % 3 == 0:
        line(cx - 24, cy + 8, cx + 18, cy - 6, (222, 229, 236), 5)


def scene():
    ink = (58, 44, 38)
    wall = (246, 231, 205)
    floor = (176, 124, 84)
    rect(0, 0, W, 716, wall)
    rect(0, 716, W, H, floor)
    for y in range(748, H, 56):
        rect(0, y, W, y + 5, (150, 102, 66))
    ellipse(512, 918, 430, 82, (154, 62, 66))
    ellipse(512, 918, 392, 66, (190, 92, 92))
    # Picture frame, knocked crooked by the incident.
    polygon([(96, 96), (300, 72), (316, 226), (112, 252)], (122, 82, 52))
    polygon([(118, 114), (282, 94), (294, 208), (130, 230)], (188, 216, 224))
    ellipse(205, 162, 44, 30, (250, 205, 92))
    # The sofa: teal, with a burst seat cushion on each side of the dog.
    teal, dark_teal = (43, 118, 122), (30, 88, 94)
    rect(104, 330, 920, 660, dark_teal)
    rect(126, 348, 898, 560, teal)
    rect(78, 470, 196, 742, dark_teal)
    rect(828, 470, 946, 742, dark_teal)
    rect(96, 452, 204, 520, teal)
    rect(820, 452, 928, 520, teal)
    rect(180, 596, 470, 706, (56, 138, 140))
    rect(554, 596, 844, 706, (56, 138, 140))
    line(512, 360, 512, 596, dark_teal, 8)
    for cx in (300, 724):
        polygon([(cx - 118, 622), (cx - 40, 588), (cx + 26, 626),
                 (cx + 112, 596), (cx + 92, 672), (cx - 8, 646),
                 (cx - 96, 680)], (24, 52, 56))
        line(cx - 90, 690, cx - 58, 626, (210, 210, 205), 6)
        line(cx + 84, 688, cx + 52, 622, (210, 210, 205), 6)
    # Stuffing everywhere: air, sofa, floor.
    puffs = [(150, 300, 1.0), (300, 220, 0.8), (720, 210, 0.9),
             (880, 320, 1.0), (210, 560, 1.1), (820, 560, 1.1),
             (300, 650, 1.2), (724, 650, 1.2), (130, 800, 1.3),
             (330, 880, 1.1), (700, 890, 1.2), (900, 810, 1.3),
             (512, 150, 0.7), (90, 640, 0.9), (940, 650, 0.9)]
    for i, (cx, cy, sc) in enumerate(puffs):
        cloud(cx, cy, sc, i)
    # Tail wagging out to the right, mid-denial.
    for t in range(26):
        a = t / 25
        x = int(660 + 190 * a)
        y = int(800 - 150 * math.sin(a * 2.4))
        ellipse(x, y, 42 - t // 2, 34 - t // 2, (196, 132, 56))
    # Body, sitting very upright and very proud.
    gold, deep, cream = (222, 164, 76), (186, 120, 48), (250, 230, 190)
    ring_ellipse(512, 706, 202, 218, ink, gold)
    ellipse(512, 736, 126, 168, cream)
    ellipse(372, 850, 92, 58, deep)
    ellipse(652, 850, 92, 58, deep)
    ellipse(400, 902, 84, 40, gold)
    ellipse(624, 902, 84, 40, gold)
    for x in (372, 400, 428, 596, 624, 652):
        line(x, 884, x, 916, ink, 6)
    # One paw pressed to the chest: who, me?
    line(618, 636, 552, 724, deep, 62)
    ellipse(544, 732, 54, 44, cream)
    for dx in (-26, 0, 26):
        line(544 + dx, 706, 544 + dx, 736, ink, 5)
    # Red collar with a round tag, worn like a medal.
    for t in range(31):
        a = math.pi * (0.08 + 0.84 * t / 30)
        ellipse(int(512 + 128 * math.cos(a)), int(540 + 62 * math.sin(a)),
                13, 13, (190, 48, 54))
    ellipse(512, 616, 24, 24, (250, 205, 92))
    ellipse(512, 616, 15, 15, (232, 176, 60))
    line(412, 660, 428, 862, deep, 58)
    ellipse(432, 876, 52, 38, cream)
    # Ears, then head.
    ellipse(382, 470, 62, 142, deep)
    ellipse(642, 470, 62, 142, deep)
    ring_ellipse(512, 420, 158, 148, ink, gold)
    ellipse(512, 486, 96, 70, cream)
    ellipse(512, 452, 40, 28, ink)
    ellipse(498, 442, 13, 8, (255, 255, 255))
    line(512, 478, 512, 506, ink, 7)
    # Smug closed-mouth smile, tongue just peeking out.
    for t in range(41):
        a = math.pi * (0.12 + 0.76 * t / 40)
        ellipse(int(512 + 74 * math.cos(a)), int(492 + 46 * math.sin(a)),
                6, 6, ink)
    ellipse(560, 540, 26, 34, (238, 128, 142))
    line(560, 518, 560, 562, (205, 92, 108), 5)
    # Eyes sliding sideways, eyebrows up in innocence.
    for cx in (448, 576):
        ellipse(cx, 404, 34, 30, (255, 255, 255))
        ellipse(cx - 14, 400, 15, 17, ink)
        ellipse(cx - 19, 393, 5, 5, (255, 255, 255))
    line(408, 352, 478, 336, ink, 10)
    line(546, 336, 616, 352, ink, 10)
    # A fluff wig and a halo of smaller puffs.
    cloud(512, 268, 1.15, 1)
    cloud(408, 300, 0.75, 2)
    cloud(622, 296, 0.75, 4)
    cloud(512, 612, 0.65, 5)
    # Torn fabric flaps, exposed springs and stray fibres sell the crime.
    for cx, flip in ((238, 1), (786, -1)):
        polygon([(cx, 600), (cx + flip * 92, 648), (cx + flip * 18, 700)],
                (56, 138, 140))
        for k in range(4):
            line(cx + flip * (10 + k * 18), 706,
                 cx + flip * (28 + k * 18), 664, (205, 212, 216), 6)
    state = 1234567
    for _ in range(90):
        state = (state * 1103515245 + 12345) % 2147483648
        fx = 60 + state % 904
        state = (state * 1103515245 + 12345) % 2147483648
        fy = 240 + state % 640
        if abs(fx - 512) > 210 or fy < 300:
            ellipse(fx, fy, 9, 6, (255, 255, 255))
    # Sign in the foreground, lettered with plain strokes.
    rect(352, 936, 672, 1010, (252, 248, 238))
    rect(352, 936, 672, 946, ink)
    rect(352, 1000, 672, 1010, ink)
    letters = {
        "N": [((0, 1), (0, 0)), ((0, 0), (1, 1)), ((1, 1), (1, 0))],
        "O": [((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)),
              ((0, 1), (0, 0))],
        "T": [((0, 0), (1, 0)), ((0.5, 0), (0.5, 1))],
        "M": [((0, 1), (0, 0)), ((0, 0), (0.5, 0.6)), ((0.5, 0.6), (1, 0)),
              ((1, 0), (1, 1))],
        "E": [((1, 0), (0, 0)), ((0, 0), (0, 1)), ((0, 1), (1, 1)),
              ((0, 0.5), (0.8, 0.5))],
    }
    word = "NOT ME"
    x = 386
    for ch in word:
        if ch != " ":
            for (ax, ay), (bx, by) in letters[ch]:
                line(int(x + ax * 34), int(954 + ay * 38),
                     int(x + bx * 34), int(954 + by * 38), ink, 7)
        x += 48


def chunk(tag, data):
    body = tag + data
    return struct.pack(">I", len(data)) + body + struct.pack(
        ">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(PX[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    assert len(png) <= 1024 * 1024, len(png)
    with open(path, "wb") as handle:
        handle.write(png)
    return len(png)


def main():
    scene()
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.png"
    except OSError:
        target = "entry.png"
    size = write_png(target)
    print(f"wrote {target}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
