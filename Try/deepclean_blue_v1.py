"""
deepclean_blue_prototype_v3.py
==============================
Working, more realistic Pygame prototype of DeepClean Blue.

Put this file next to your ``Assets`` folder and ``poison_blooms.mp3`` and run:

    python deepclean_blue_prototype_v3.py

Everything is optional: if a sprite, the music file, or the whole Assets
folder is missing, the game draws its own underwater art instead of crashing.

Controls
    WASD / arrow keys ... swim            Hold left mouse ... swim toward cursor
    P ................... pause           R ... restart       Esc ... quit

Goal: swim east through Kingston Harbour -> Coral Reef -> Ship Channel.
Collect 5 bottles (mission), dodge pollution and sharks, eat kelp to heal,
then reach the portal at the far end of the map.
"""
import json
import math
import random
from pathlib import Path

import pygame

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
BASE = Path(__file__).resolve().parent
ASSETS = BASE / "Assets"
SONG = BASE / "poison_blooms.mp3"

WINDOW_W, WINDOW_H = 1280, 720
TOP_BAR_H = 90
WORLD_W, WORLD_H = 9600, 1800
SURFACE_Y = TOP_BAR_H + 10          # world y of the water surface
SEA_FLOOR_Y = WORLD_H - 60
FPS = 60
MAX_HEALTH = 3

PLAYER_MAX_SPEED = 270
PLAYER_ACCEL = 1100
PLAYER_DRAG = 3.0
HIT_IFRAMES = 1.6                   # seconds of safety after being hurt

ACTIVE_X, ACTIVE_Y = 2400, 1300     # pollution lives only inside this box
PORTAL_X, PORTAL_Y = WORLD_W - 230, 900
MISSION_COUNT = 5

DEEP_BLUE = (5, 39, 72)
MUTED_WHITE = (183, 213, 219)
CORAL = (233, 117, 103)
SAND = (176, 148, 100)
WHITE = (239, 249, 246)
PANEL_EDGE = (108, 188, 190)

MISSING_ASSETS = []                 # filled in while loading, printed once

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_tuple(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def rgb(c):
    return tuple(int(clamp(v, 0, 255)) for v in c[:3])


def wrap_text(font, text, max_w):
    lines, line = [], ""
    for word in text.split():
        trial = word if not line else line + " " + word
        if font.size(trial)[0] <= max_w:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def draw_text(surface, font, text, color, pos, shadow=True, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
    if shadow:
        surface.blit(font.render(text, True, DEEP_BLUE), rect.move(2, 2))
    surface.blit(img, rect)
    return rect


def draw_heart(surface, cx, cy, size, color):
    r = size // 4 + 1
    pygame.draw.circle(surface, color, (cx - r, cy - r // 2), r)
    pygame.draw.circle(surface, color, (cx + r, cy - r // 2), r)
    pygame.draw.polygon(surface, color,
                        [(cx - 2 * r, cy - r // 2 + 1), (cx + 2 * r, cy - r // 2 + 1), (cx, cy + 2 * r + 1)])


# ---------------------------------------------------------------------------
# World: water colour with depth, seabed shape, zones
# ---------------------------------------------------------------------------
DEPTH_KEYS = [
    (SURFACE_Y, (55, 175, 205)),
    (SURFACE_Y + 220, (28, 135, 175)),
    (SURFACE_Y + 750, (12, 85, 125)),
    (SURFACE_Y + 1400, (6, 45, 80)),
    (WORLD_H, (4, 30, 60)),
]


def water_color_at(y):
    for (y0, c0), (y1, c1) in zip(DEPTH_KEYS, DEPTH_KEYS[1:]):
        if y <= y1:
            return lerp_tuple(c0, c1, clamp((y - y0) / (y1 - y0), 0, 1))
    return DEPTH_KEYS[-1][1]


def fog(color, y, k=0.4):
    """Blend a colour toward the water colour at depth y (things fade into the blue)."""
    return rgb(lerp_tuple(color, water_color_at(y), k))


def floor_y(x):
    n = math.sin(x / 340) + 0.55 * math.sin(x / 131 + 1.7) + 0.25 * math.sin(x / 53 + 0.4)
    return SEA_FLOOR_Y - 70 - n * 38


ZONES = [
    {"name": "Kingston Harbour", "x0": 0, "tint": (52, 66, 34, 95), "health": 0.15, "density": 80,
     "weights": {"bag": 3, "bottle": 3, "junk": 2, "drain": 3, "oil": 1},
     "text": "The city empties into the sea here."},
    {"name": "Coral Reef", "x0": 3200, "tint": (10, 110, 120, 28), "health": 1.0, "density": 40,
     "weights": {"bag": 2, "bottle": 3, "junk": 1, "drain": 0, "oil": 1},
     "text": "The reef protects the harbour - keep it clean."},
    {"name": "Ship Channel", "x0": 6400, "tint": (18, 22, 32, 90), "health": 0.35, "density": 65,
     "weights": {"oil": 4, "bag": 2, "bottle": 2, "junk": 2, "drain": 1},
     "text": "Oil and trash from the ships."},
]


def zone_at(x):
    zone = ZONES[0]
    for z in ZONES:
        if x >= z["x0"]:
            zone = z
    return zone


def zone_values(x):
    """Smoothly blended (tint, coral health, zone) so zone borders fade instead of snapping."""
    z = zone_at(x)
    i = ZONES.index(z)
    tint, health = z["tint"], z["health"]
    for j in (i - 1, i + 1):
        if 0 <= j < len(ZONES):
            boundary = z["x0"] if j < i else ZONES[j]["x0"]
            d = abs(x - boundary)
            if d < 300:
                k = 0.5 * (1 - d / 300)
                tint = lerp_tuple(tint, ZONES[j]["tint"], k)
                health = lerp(health, ZONES[j]["health"], k)
    return tuple(int(v) for v in tint), health, z


# ---------------------------------------------------------------------------
# Pollution definitions (text kept from your v2 file)
# ---------------------------------------------------------------------------
POLLUTION = {
    "bag": {"sheet": "bag_flight.png", "size": (90, 63), "label": "PLASTIC BAG", "collect": False,
            "hit": "You hit a plastic bag!",
            "fact": "Plastic bags drift like jellyfish - turtles and fish swallow them and die. In Kingston Harbour they choke the reef and the mangroves where baby fish grow."},
    "bottle": {"sheet": "bottle_bob.png", "size": (72, 81), "label": "PLASTIC BOTTLE", "collect": True,
               "hit": "Bottle collected! Nice cleaning.",
               "fact": "Bottles crumble into microplastic that reefs and fish mistake for food - they cut coral and choke seabirds. Kingston Harbour beaches still hold bottles decades after they were thrown away."},
    "oil": {"sheet": "oil_shimmer.png", "size": (99, 63), "label": "OIL SLICK", "collect": False,
            "hit": "You touched an oil slick!",
            "fact": "Oil coats fish gills and birds' feathers, and blocks sunlight from the coral in Kingston Harbour. Even a tiny slick can kill the fish people here eat."},
    "junk": {"sheet": "junk_flight.png", "size": (90, 63), "label": "PLASTIC JUNK", "collect": False,
             "hit": "You bumped into a piece of junk!",
             "fact": "Lost nets and foam smother the seabed and the plants fish hide in. Dumps at the mouth of the Hope River feed junk right into the harbour."},
    "drain": {"sheet": "drain_slime.png", "size": (99, 63), "label": "DRAIN RUNOFF", "collect": False,
              "hit": "You touched a drain overflow!",
              "fact": "After heavy rain, drains overflow with rubbish and blackwater, poisoning the water and the fish. Streets of Kingston empty straight into the sea."},
}
SHARK_FACT = ("Sharks keep the reef healthy, but a hungry one will chase anything that moves. "
              "Out-swim it - it gives up after a bite.")

# ---------------------------------------------------------------------------
# Asset loading (every loader returns None instead of crashing)
# ---------------------------------------------------------------------------
def load_image(name, alpha=True):
    try:
        img = pygame.image.load(str(ASSETS / name))
        return img.convert_alpha() if alpha else img.convert()
    except (pygame.error, FileNotFoundError, OSError):
        MISSING_ASSETS.append(name)
        return None


def union_box(frames):
    """Smallest rectangle containing the visible pixels of every frame (keeps animation aligned)."""
    box = None
    for f in frames:
        r = f.get_bounding_rect(min_alpha=20)
        if r.width and r.height:
            box = r if box is None else box.union(r)
    return box or frames[0].get_rect()


def load_sheet(name, count, size=None, scale=1.0):
    """Equal-width sprite sheet -> frames cropped to the visible art.
    ``size`` fits the art inside (w, h) keeping its proportions; otherwise ``scale`` is used."""
    img = load_image(name)
    if img is None:
        return None
    fw, fh = img.get_width() // count, img.get_height()
    if fw <= 0:
        return None
    raw = [img.subsurface((i * fw, 0, fw, fh)).copy() for i in range(count)]
    box = union_box(raw)
    k = min(size[0] / box.width, size[1] / box.height) if size else scale
    out = (max(1, round(box.width * k)), max(1, round(box.height * k)))
    return [pygame.transform.smoothscale(f.subsurface(box).copy(), out) for f in raw]


def load_vinish(name, target_w):
    """TexturePacker sheet (name.png + name.json) -> frames cropped to the creature and
    scaled so it is ``target_w`` pixels wide. Without the .json, assumes 352x208 cells."""
    sheet = load_image(name + ".png")
    if sheet is None:
        return None
    rects = []
    try:
        with (ASSETS / (name + ".json")).open(encoding="utf-8") as f:
            data = json.load(f)
        items = data["frames"].values() if isinstance(data["frames"], dict) else data["frames"]
        for item in items:
            fr = item["frame"]
            rects.append(pygame.Rect(fr["x"], fr["y"], fr["w"], fr["h"]))
        rects.sort(key=lambda r: (r.y, r.x))
    except (OSError, KeyError, ValueError):
        MISSING_ASSETS.append(name + ".json")
        cell_w = round(sheet.get_height() * 352 / 208)
        if cell_w > 0 and sheet.get_width() % cell_w == 0:
            rects = [pygame.Rect(i * cell_w, 0, cell_w, sheet.get_height())
                     for i in range(sheet.get_width() // cell_w)]
    if not rects:
        rects = [sheet.get_rect()]
    raw = [sheet.subsurface(r).copy() for r in rects]
    box = union_box(raw)
    k = target_w / box.width
    out = (max(1, round(box.width * k)), max(1, round(box.height * k)))
    return [pygame.transform.smoothscale(f.subsurface(box).copy(), out) for f in raw]


# ---------------------------------------------------------------------------
# Built-in artwork used whenever a sprite file is missing
# ---------------------------------------------------------------------------
def make_clownfish_frames(w=80, h=48, n=8):
    frames = []
    for i in range(n):
        wag = math.sin(i / n * math.tau)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        tail = [(int(w * 0.26), h // 2), (2, int(h * 0.16 + wag * h * 0.12)),
                (int(w * 0.05), int(h * 0.5 + wag * h * 0.1)), (2, int(h * 0.84 + wag * h * 0.12))]
        pygame.draw.polygon(s, (228, 92, 22), tail)
        pygame.draw.polygon(s, (24, 12, 8), tail, 2)
        fin = [(int(w * 0.36), int(h * 0.2)), (int(w * 0.52), 0), (int(w * 0.72), int(h * 0.18))]
        pygame.draw.polygon(s, (238, 102, 26), fin)
        pygame.draw.polygon(s, (24, 12, 8), fin, 2)
        body_rect = pygame.Rect(int(w * 0.22), int(h * 0.14), int(w * 0.68), int(h * 0.74))
        body = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(body, (246, 112, 28), body_rect)
        stripes = pygame.Surface((w, h), pygame.SRCALPHA)
        for fx, fw in ((0.40, 0.09), (0.62, 0.07), (0.80, 0.045)):
            x0 = int(w * fx)
            pygame.draw.rect(stripes, (24, 12, 8), (x0 - 2, 0, int(w * fw) + 4, h))
            pygame.draw.rect(stripes, (250, 250, 245), (x0, 0, int(w * fw), h))
        clipped = pygame.mask.from_surface(body).to_surface(setsurface=stripes, unsetcolor=(0, 0, 0, 0))
        s.blit(body, (0, 0))
        s.blit(clipped, (0, 0))
        pygame.draw.ellipse(s, (24, 12, 8), body_rect, 2)
        pygame.draw.polygon(s, (238, 102, 26), [(int(w * 0.6), int(h * 0.6)), (int(w * 0.5), int(h * 0.88)),
                                                 (int(w * 0.7), int(h * 0.72))])
        pygame.draw.circle(s, (250, 250, 245), (int(w * 0.82), int(h * 0.40)), max(3, h // 9))
        pygame.draw.circle(s, (10, 10, 14), (int(w * 0.835), int(h * 0.40)), max(2, h // 15))
        frames.append(s)
    return frames


def make_shark_frames(w=230, h=80, n=8):
    frames = []
    for i in range(n):
        wag = math.sin(i / n * math.tau)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        tail = [(w * 0.22, h * 0.52), (w * 0.02, h * 0.08 + wag * 9), (w * 0.08, h * 0.50 + wag * 6),
                (w * 0.04, h * 0.90 + wag * 9)]
        pygame.draw.polygon(s, (86, 100, 114), tail)
        dorsal = [(w * 0.52, h * 0.34), (w * 0.43, 2), (w * 0.64, h * 0.32)]
        pygame.draw.polygon(s, (78, 92, 106), dorsal)
        body = [(w - 4, h * 0.58), (w * 0.88, h * 0.40), (w * 0.64, h * 0.30), (w * 0.36, h * 0.35),
                (w * 0.20, h * 0.47), (w * 0.20, h * 0.60), (w * 0.40, h * 0.74), (w * 0.68, h * 0.72),
                (w * 0.90, h * 0.68)]
        pygame.draw.polygon(s, (98, 114, 128), body)
        belly = [(w - 4, h * 0.58), (w * 0.90, h * 0.68), (w * 0.68, h * 0.72), (w * 0.40, h * 0.74),
                 (w * 0.20, h * 0.60), (w * 0.22, h * 0.56), (w * 0.50, h * 0.58), (w * 0.82, h * 0.57)]
        pygame.draw.polygon(s, (205, 214, 218), belly)
        pec = [(w * 0.66, h * 0.62), (w * 0.52, h * 0.98), (w * 0.60, h * 0.64)]
        pygame.draw.polygon(s, (74, 88, 102), pec)
        for gx in (0.72, 0.75, 0.78):
            pygame.draw.line(s, (60, 72, 84), (w * gx, h * 0.45), (w * (gx - 0.01), h * 0.58), 2)
        pygame.draw.circle(s, (12, 14, 18), (int(w * 0.86), int(h * 0.48)), 3)
        frames.append(s)
    return frames


def make_small_fish_frames(color, w=34, h=16, n=4):
    frames = []
    for i in range(n):
        wag = math.sin(i / n * math.tau)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(s, color, [(w * 0.3, h * 0.5), (1, h * 0.1 + wag * 3), (1, h * 0.9 + wag * 3)])
        pygame.draw.ellipse(s, color, (int(w * 0.2), 1, int(w * 0.76), h - 2))
        pygame.draw.circle(s, (10, 20, 30), (int(w * 0.84), int(h * 0.38)), 2)
        frames.append(s)
    return frames


def make_dead_fish():
    s = pygame.Surface((44, 20), pygame.SRCALPHA)
    pygame.draw.polygon(s, (150, 156, 150), [(12, 10), (1, 2), (1, 18)])
    pygame.draw.ellipse(s, (170, 176, 168), (8, 3, 34, 14))
    pygame.draw.line(s, (120, 126, 120), (14, 10), (36, 10), 1)
    pygame.draw.circle(s, (215, 215, 200), (35, 8), 2)
    return s


def make_pollution_frames(name, size, n=4):
    w, h = size
    frames = []
    for i in range(n):
        ph = i / n * math.tau
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        if name == "bag":
            pts = [(w * .12, h * .25), (w * .30, h * (.08 + .06 * math.sin(ph))), (w * .5, h * .22),
                   (w * .70, h * (.06 + .06 * math.sin(ph + 1))), (w * .90, h * .28), (w * .80, h * .88),
                   (w * .22, h * .92)]
            pygame.draw.polygon(s, (224, 238, 236, 175), pts)
            pygame.draw.polygon(s, (170, 205, 205, 235), pts, 2)
            pygame.draw.line(s, (170, 205, 205, 235), (w * .30, h * .12), (w * .36, h * .40), 2)
            pygame.draw.line(s, (170, 205, 205, 235), (w * .70, h * .10), (w * .64, h * .40), 2)
        elif name == "bottle":
            tmp = pygame.Surface((w, h), pygame.SRCALPHA)
            cx = w // 2
            pygame.draw.rect(tmp, (170, 215, 205, 205), (cx - 11, int(h * .30), 22, int(h * .55)), border_radius=7)
            pygame.draw.rect(tmp, (170, 215, 205, 205), (cx - 5, int(h * .12), 10, int(h * .22)), border_radius=3)
            pygame.draw.rect(tmp, (50, 105, 170, 240), (cx - 6, int(h * .08), 12, 7), border_radius=2)
            pygame.draw.rect(tmp, (235, 245, 240, 220), (cx - 11, int(h * .50), 22, 12))
            pygame.draw.rect(tmp, (110, 170, 165, 240), (cx - 11, int(h * .30), 22, int(h * .55)), 2, border_radius=7)
            rot = pygame.transform.rotate(tmp, 35 + 6 * math.sin(ph))
            s.blit(rot, rot.get_rect(center=(w // 2, h // 2)))
        elif name == "oil":
            pygame.draw.ellipse(s, (22, 26, 34, 235), (2, 6, w - 4, h - 12))
            pygame.draw.ellipse(s, (90, 60, 140, 140), (10 + 3 * math.sin(ph), 12, w - 30, h - 26), 3)
            pygame.draw.ellipse(s, (40, 130, 115, 140), (18, 16 + 2 * math.cos(ph), w - 46, h - 34), 3)
            pygame.draw.circle(s, (120, 135, 150, 170), (int(w * .3), int(h * .38)), 3 + int(1 + math.sin(ph)))
        elif name == "junk":
            pygame.draw.polygon(s, (92, 84, 70, 215),
                                [(w * .1, h * .5), (w * .25, h * .12), (w * .62, h * .08), (w * .92, h * .4),
                                 (w * .80, h * .88), (w * .3, h * .92)])
            for k in range(1, 5):
                pygame.draw.line(s, (60, 54, 44, 230), (w * .1 + k * w * .15, h * .1), (w * .05 + k * w * .16, h * .9), 1)
                pygame.draw.line(s, (60, 54, 44, 230), (w * .08, h * .15 + k * h * .15), (w * .9, h * .1 + k * h * .16), 1)
            pygame.draw.ellipse(s, (235, 235, 225, 235), (int(w * .55), int(h * .52), 24, 14))
        else:  # drain
            for ex, ey, ew, eh, c in ((.05, .25, .6, .55, (70, 85, 40, 205)), (.30, .15, .62, .6, (58, 72, 34, 215)),
                                      (.15, .45, .70, .45, (48, 58, 28, 225))):
                pygame.draw.ellipse(s, c, (int(w * ex), int(h * ey), int(w * ew), int(h * eh)))
            for k in range(4):
                bx = int(w * (.2 + .18 * k)); by = int(h * (.3 + .1 * math.sin(ph + k)))
                pygame.draw.circle(s, (120, 140, 80, 200), (bx, by), 3)
        frames.append(s)
    return frames


def make_food_frames(n=4):
    frames = []
    for i in range(n):
        s = pygame.Surface((40, 52), pygame.SRCALPHA)
        pygame.draw.circle(s, (120, 255, 170, 45), (20, 26), 20)
        pygame.draw.circle(s, (120, 255, 170, 35), (20, 26), 14)
        for k, (bx, hh) in enumerate(((12, 40), (20, 46), (28, 38))):
            pts = [(bx + math.sin(i / n * math.tau + k + j * 0.6) * (j * 1.4), 50 - j * hh / 5) for j in range(6)]
            pygame.draw.lines(s, (70, 190, 120), False, pts, 4)
        frames.append(s)
    return frames


# ---------------------------------------------------------------------------
# Game objects
# ---------------------------------------------------------------------------
class Player:
    def __init__(self, frames):
        self.frames = frames
        fw, fh = frames[0].get_size()
        self.hit_w, self.hit_h = int(fw * 0.62), int(fh * 0.5)
        self.reset()

    def reset(self):
        self.x, self.y = 320.0, 640.0
        self.vx = self.vy = 0.0
        self.facing = 1
        self.frame_t = 0.0
        self.invuln = 0.0

    def rect(self):
        r = pygame.Rect(0, 0, self.hit_w, self.hit_h)
        r.center = (round(self.x), round(self.y))
        return r

    def update(self, ix, iy, dt):
        self.vx += ix * PLAYER_ACCEL * dt
        self.vy += iy * PLAYER_ACCEL * dt
        drag = math.exp(-(PLAYER_DRAG if not (ix or iy) else 0.6) * dt)
        self.vx *= drag
        self.vy *= drag
        speed = math.hypot(self.vx, self.vy)
        if speed > PLAYER_MAX_SPEED:
            self.vx *= PLAYER_MAX_SPEED / speed
            self.vy *= PLAYER_MAX_SPEED / speed
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 30 or self.x > WORLD_W - 30:
            self.x = clamp(self.x, 30, WORLD_W - 30)
            self.vx = 0
        top, bottom = TOP_BAR_H + 30, floor_y(self.x) - self.hit_h / 2 - 4
        if self.y < top or self.y > bottom:
            self.y = clamp(self.y, top, bottom)
            self.vy = 0
        if abs(self.vx) > 12:
            self.facing = 1 if self.vx > 0 else -1
        self.frame_t += dt * (5 + speed / 25)
        self.invuln = max(0.0, self.invuln - dt)

    def draw(self, screen, cam_x, cam_y):
        if self.invuln > 0 and int(self.invuln * 12) % 2 == 0:
            return  # blink while invulnerable
        img = self.frames[int(self.frame_t) % len(self.frames)]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        tilt = -clamp(self.vy / PLAYER_MAX_SPEED, -1, 1) * 18 * self.facing
        if abs(tilt) > 1:
            img = pygame.transform.rotate(img, tilt)
        screen.blit(img, img.get_rect(center=(round(self.x - cam_x), round(self.y - cam_y))))


class Pollution:
    def __init__(self, x, y, name, frames):
        self.name, self.info, self.frames = name, POLLUTION[name], frames
        self.x, self.y = x, y
        w, h = frames[0].get_size()
        self.hit_w, self.hit_h = int(w * 0.6), int(h * 0.6)
        self.vx = random.uniform(-18, 18)
        self.sink = 0.0 if name == "oil" else random.uniform(6, 22)
        self.phase = random.uniform(0, math.tau)
        self.settled = False

    def rect(self):
        r = pygame.Rect(0, 0, self.hit_w, self.hit_h)
        r.center = (round(self.x), round(self.y))
        return r

    def update(self, dt, t):
        if not self.settled:
            self.x += (self.vx + math.sin(t * 0.3 + self.x * 0.002) * 14) * dt
            self.y += self.sink * dt
        if self.x < 30 or self.x > WORLD_W - 30:
            self.vx = -self.vx
            self.x = clamp(self.x, 30, WORLD_W - 30)
        floor = floor_y(self.x) - self.hit_h / 2
        if self.y >= floor:
            self.y, self.settled = floor, True

    def draw(self, screen, cam_x, cam_y, t):
        frame = self.frames[int(t * 4 + self.phase) % len(self.frames)]
        bob = 0 if self.settled else math.sin(t * 1.6 + self.phase) * 4
        screen.blit(frame, frame.get_rect(center=(round(self.x - cam_x), round(self.y + bob - cam_y))))


class Food:
    def __init__(self, x, y, frames):
        self.x, self.y, self.frames = x, y, frames
        self.phase = random.uniform(0, math.tau)

    def rect(self):
        return pygame.Rect(round(self.x) - 18, round(self.y) - 18, 36, 36)

    def draw(self, screen, cam_x, cam_y, t):
        frame = self.frames[int(t * 5 + self.phase) % len(self.frames)]
        bob = math.sin(t * 1.4 + self.phase) * 4
        screen.blit(frame, frame.get_rect(center=(round(self.x - cam_x), round(self.y + bob - cam_y))))


class Shark:
    SIGHT = 650

    def __init__(self, x, y, frames):
        self.x, self.y, self.frames = x, y, frames
        self.vx, self.vy = random.uniform(-40, 40), 0.0
        self.mode, self.timer = "patrol", 0.0
        self.heading = random.uniform(0, math.tau)
        self.facing = 1
        self.frame_t = random.uniform(0, 8)
        w, h = frames[0].get_size()
        self.hit_w, self.hit_h = int(w * 0.5), int(h * 0.42)

    def rect(self):
        r = pygame.Rect(0, 0, self.hit_w, self.hit_h)
        r.center = (round(self.x + self.facing * 18), round(self.y))
        return r

    def update(self, player, dt):
        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy) or 1.0
        if self.mode == "retreat":
            self.timer -= dt
            desired = (-dx / dist * 95, -dy / dist * 95)
            if self.timer <= 0:
                self.mode = "patrol"
        elif dist < self.SIGHT:
            self.mode = "hunt"
            speed = min(190, 110 + (self.SIGHT - dist) * 0.2)
            desired = (dx / dist * speed, dy / dist * speed)
        else:
            self.mode = "patrol"
            self.heading += random.uniform(-1, 1) * dt * 1.2
            desired = (math.cos(self.heading) * 55, math.sin(self.heading) * 30)
        k = min(1.0, dt * 1.8)
        self.vx += (desired[0] - self.vx) * k
        self.vy += (desired[1] - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 60 or self.x > WORLD_W - 60:
            self.x = clamp(self.x, 60, WORLD_W - 60)
            self.vx, self.heading = -self.vx, math.pi - self.heading
        top, bottom = SURFACE_Y + 80, floor_y(self.x) - 60
        if self.y < top or self.y > bottom:
            self.y = clamp(self.y, top, bottom)
            self.vy, self.heading = -self.vy, -self.heading
        if abs(self.vx) > 8:
            self.facing = 1 if self.vx > 0 else -1
        self.frame_t += dt * (4 + math.hypot(self.vx, self.vy) / 30)

    def bite(self):
        self.mode, self.timer = "retreat", 5.0

    def draw(self, screen, cam_x, cam_y):
        img = self.frames[int(self.frame_t) % len(self.frames)]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        tilt = -clamp(self.vy / 190, -1, 1) * 14 * self.facing
        if abs(tilt) > 1:
            img = pygame.transform.rotate(img, tilt)
        screen.blit(img, img.get_rect(center=(round(self.x - cam_x), round(self.y - cam_y))))


class Wanderer:
    """Harmless big sea life (whale, dolphin, manta, turtle, jellyfish). Sprites only."""
    def __init__(self, frames, x, y, speed):
        self.frames, self.x, self.y = frames, x, y
        self.vx = speed * random.choice((-1, 1))
        self.phase = random.uniform(0, math.tau)
        self.t0 = random.uniform(0, 5)

    def update(self, dt):
        self.x += self.vx * dt
        if self.x < 100 or self.x > WORLD_W - 100:
            self.vx = -self.vx

    def draw(self, screen, cam_x, cam_y, t):
        img = self.frames[int(t * 6 + self.t0) % len(self.frames)]
        if self.vx < 0:
            img = pygame.transform.flip(img, True, False)
        y = self.y + math.sin(t * 0.5 + self.phase) * 14
        sx, sy = round(self.x - cam_x), round(y - cam_y)
        if -300 < sx < WINDOW_W + 300 and -200 < sy < WINDOW_H + 200:
            screen.blit(img, img.get_rect(center=(sx, sy)))


class School:
    """A loose group of small fish that drifts together and scatters from the player."""
    def __init__(self, x, y, frames):
        self.x, self.y, self.frames = x, y, frames
        self.vx = random.choice((-1, 1)) * random.uniform(40, 80)
        self.vy = 0.0
        self.fish = [(random.uniform(-70, 70), random.uniform(-40, 40), random.uniform(0, math.tau))
                     for _ in range(14)]

    def update(self, player, dt, t):
        dx, dy = self.x - player.x, self.y - player.y
        d = math.hypot(dx, dy) or 1.0
        if d < 260:
            self.vx += dx / d * 260 * dt
            self.vy += dy / d * 260 * dt
        self.vy += math.sin(t * 0.3 + self.x * 0.001) * 6 * dt
        self.vx = clamp(self.vx, -150, 150)
        self.vy = clamp(self.vy * math.exp(-0.8 * dt), -90, 90)
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < 150 or self.x > WORLD_W - 150:
            self.vx = -self.vx
        self.y = clamp(self.y, SURFACE_Y + 120, floor_y(self.x) - 120)

    def draw(self, screen, cam_x, cam_y, t):
        sx0, sy0 = self.x - cam_x, self.y - cam_y
        if not (-200 < sx0 < WINDOW_W + 200 and -150 < sy0 < WINDOW_H + 150):
            return
        flip = self.vx < 0
        for ox, oy, ph in self.fish:
            fx = sx0 + ox + math.sin(t * 1.3 + ph) * 12
            fy = sy0 + oy + math.cos(t * 1.1 + ph) * 8
            img = self.frames[int(t * 7 + ph * 3) % len(self.frames)]
            if flip:
                img = pygame.transform.flip(img, True, False)
            screen.blit(img, (round(fx), round(fy)))


# ---------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("DeepClean Blue - Prototype v3")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 44)
        self.body_font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 22)

        self.load_art()
        self.build_decor()
        self.gradient = self.build_gradient()
        self.ray_surf = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        self.tint_surf = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        self.audio_ok = False
        try:
            pygame.mixer.init()
            pygame.mixer.music.load(str(SONG))
            pygame.mixer.music.set_volume(0.25)
            self.audio_ok = True
        except (pygame.error, FileNotFoundError, OSError):
            MISSING_ASSETS.append(SONG.name)
        if MISSING_ASSETS:
            print("Using built-in art/silence for missing files:", ", ".join(sorted(set(MISSING_ASSETS))))

        self.anim_t = 0.0
        self.state = "start"
        self.new_game()

    # -- setup -------------------------------------------------------------
    def load_art(self):
        self.player_frames = load_vinish("clownfish", 78) or make_clownfish_frames()
        self.shark_frames = load_vinish("shark", 230) or make_shark_frames()
        self.pollution_frames = {}
        for name, info in POLLUTION.items():
            self.pollution_frames[name] = (load_sheet(info["sheet"], 4, info["size"])
                                           or make_pollution_frames(name, info["size"]))
        self.food_frames = make_food_frames()
        self.weed_strips = load_sheet("seaweed.png", 4, scale=1.0)   # swaying seabed strips
        dead = load_sheet("dead_fish.png", 4, (52, 30))
        self.dead_fish_imgs = dead or [make_dead_fish()]
        self.small_fish = [make_small_fish_frames(c) for c in
                           ((240, 200, 70), (120, 190, 230), (230, 120, 150))]
        self.wander_frames = {}
        for key, width in (("whale", 460), ("dolphin", 200), ("manta-ray", 220),
                           ("sea-turtle", 130), ("jellyfish", 70), ("octopus", 90)):
            frames = load_vinish(key, width)
            if frames:
                self.wander_frames[key] = frames
        self.postcard = load_image("clean_beach.jpg", alpha=False)
        self.reality = load_image("polluted_jamaica.jpg", alpha=False)
        if self.postcard and self.reality:
            self.postcard = pygame.transform.smoothscale(self.postcard, (170, 104))
            self.reality = pygame.transform.smoothscale(self.reality, (170, 104))
        else:
            self.postcard = self.reality = None

    def build_decor(self):
        rng = random.Random(7)  # fixed seed: the seabed looks the same every run
        self.weeds = []
        for _ in range(520):
            x = rng.uniform(0, WORLD_W)
            if rng.random() < 0.35 + 0.65 * zone_values(x)[1]:
                self.weeds.append((x, rng.uniform(40, 120), rng.uniform(0, math.tau)))
        palette = [(230, 90, 120), (240, 150, 60), (150, 90, 200), (250, 200, 80)]
        self.corals = []
        for _ in range(170):
            x = rng.uniform(0, WORLD_W)
            branches = [(rng.uniform(-0.9, 0.9), rng.uniform(22, 60)) for _ in range(rng.randint(3, 6))]
            self.corals.append((x, rng.choice(palette), branches))
        self.strips = [(x, rng.uniform(0, 4)) for x in range(150, WORLD_W, 420)
                       if rng.random() < 0.25 + 0.75 * zone_values(x)[1]]
        self.pebbles = [(rng.uniform(0, WORLD_W), rng.uniform(8, 60), rng.randint(2, 5), rng.uniform(0.7, 1.15))
                        for _ in range(600)]
        self.rays = [{"x": rng.uniform(0, WINDOW_W + 600), "w": rng.uniform(30, 80), "len": rng.uniform(700, 1100),
                      "slant": rng.uniform(60, 160), "ph": rng.uniform(0, math.tau), "a": rng.uniform(0.5, 1.0)}
                     for _ in range(9)]
        self.snow = [[rng.uniform(0, WINDOW_W), rng.uniform(0, WINDOW_H), rng.uniform(6, 20),
                      rng.choice((1, 1, 2)), rng.uniform(-6, 6)] for _ in range(110)]

    def build_gradient(self):
        col = pygame.Surface((1, WORLD_H))
        for y in range(WORLD_H):
            col.set_at((0, y), rgb(water_color_at(y)))
        return pygame.transform.scale(col, (WINDOW_W, WORLD_H)).convert()

    def new_game(self):
        self.player = Player(self.player_frames)
        self.health, self.score, self.score_timer = MAX_HEALTH, 0, 0.0
        self.t = 0.0                 # gameplay clock (stops while paused)
        self.progress = 0
        self.mission_code, self.pin = "", []
        self.mission_verified = False
        self.portal_done = False
        self.msg, self.msg_until = "", 0.0
        self.card, self.card_until = None, 0.0
        self.flash = self.shake = 0.0
        self.region = zone_at(self.player.x)["name"]
        dead = [(random.uniform(0, WORLD_W), random.uniform(-0.4, 0.4), random.randrange(4)) for _ in range(80)]
        self.dead_fish = [d for d in dead if random.random() > zone_values(d[0])[1]]  # more in polluted zones
        self.pollution, self.food = [], []
        self.stream(initial=True)
        self.sharks = [Shark(random.uniform(1600, WORLD_W - 600), random.uniform(SURFACE_Y + 250, 1100),
                             self.shark_frames) for _ in range(4)]
        self.wanderers = []
        for key, frames in self.wander_frames.items():
            y_range = {"whale": (300, 600), "dolphin": (200, 500), "manta-ray": (500, 1000),
                       "sea-turtle": (300, 900), "jellyfish": (400, 1100),
                       "octopus": (800, 1300)}[key]
            speed = {"whale": 25, "dolphin": 90, "manta-ray": 35, "sea-turtle": 28, "jellyfish": 10, "octopus": 18}[key]
            for _ in range(2 if key != "whale" else 1):
                self.wanderers.append(Wanderer(frames, random.uniform(600, WORLD_W - 600),
                                               random.uniform(*y_range), speed))
        self.schools = [School(random.uniform(500, WORLD_W - 500), random.uniform(300, 1300),
                               random.choice(self.small_fish)) for _ in range(8)]
        self.bubbles = []
        self.bubble_timer = 0.0
        self.cam_x, self.cam_y = self.camera_target()

    # -- helpers -----------------------------------------------------------
    def camera_target(self):
        cx = clamp(self.player.x - WINDOW_W / 2, 0, WORLD_W - WINDOW_W)
        cy = clamp(self.player.y - (TOP_BAR_H + WINDOW_H) / 2, 0, WORLD_H - WINDOW_H)
        return cx, cy

    def on_screen(self, x, y, margin=0):
        return (self.cam_x - margin <= x <= self.cam_x + WINDOW_W + margin and
                self.cam_y - margin <= y <= self.cam_y + WINDOW_H + margin)

    def say(self, text, seconds=2.5):
        self.msg, self.msg_until = text, self.t + seconds

    def show_card(self, label, fact, good=False, seconds=8.0):
        self.card, self.card_until = {"label": label, "fact": fact, "good": good}, self.t + seconds

    def stream(self, initial=False):
        """Keep a believable amount of pollution and food around the player."""
        p = self.player
        self.pollution = [q for q in self.pollution if abs(q.x - p.x) <= ACTIVE_X and abs(q.y - p.y) <= ACTIVE_Y]
        self.food = [f for f in self.food if abs(f.x - p.x) <= ACTIVE_X and abs(f.y - p.y) <= ACTIVE_Y]
        target = zone_at(p.x)["density"]
        spawned, tries = 0, 0
        limit, max_tries = (target, 4000) if initial else (3, 40)
        while len(self.pollution) < target and spawned < limit and tries < max_tries:
            tries += 1
            x = random.uniform(max(40, p.x - ACTIVE_X * 0.9), min(WORLD_W - 40, p.x + ACTIVE_X * 0.9))
            z = zone_at(x)
            names = [n for n, w in z["weights"].items() if w > 0]
            name = random.choices(names, [z["weights"][n] for n in names])[0]
            y = (random.uniform(SURFACE_Y + 30, SURFACE_Y + 90) if name == "oil"
                 else random.uniform(SURFACE_Y + 90, floor_y(x) - 30))
            if math.hypot(x - p.x, y - p.y) < 420 or (not initial and self.on_screen(x, y, 140)):
                continue
            self.pollution.append(Pollution(x, y, name, self.pollution_frames[name]))
            spawned += 1
        tries = spawned = 0
        while len(self.food) < 16 and spawned < (16 if initial else 1) and tries < 400:
            tries += 1
            x = random.uniform(max(40, p.x - ACTIVE_X * 0.9), min(WORLD_W - 40, p.x + ACTIVE_X * 0.9))
            y = random.uniform(SURFACE_Y + 150, floor_y(x) - 24)
            if math.hypot(x - p.x, y - p.y) < 300 or (not initial and self.on_screen(x, y, 140)):
                continue
            self.food.append(Food(x, y, self.food_frames))
            spawned += 1

    def hurt(self, label, hit_text, fact, source_x):
        self.health -= 1
        self.player.invuln = HIT_IFRAMES
        self.flash, self.shake = 0.45, 0.35
        self.say(hit_text, 2.5)
        self.show_card(label, fact)
        self.dead_fish.append((source_x + random.uniform(-80, 80), random.uniform(-0.4, 0.4), random.randrange(4)))
        if self.health <= 0:
            self.health = 0
            self.state = "game_over"

    # -- input -------------------------------------------------------------
    def handle_event(self, e):
        """Returns True when the game should quit."""
        if e.type == pygame.QUIT:
            return True
        if e.type != pygame.KEYDOWN:
            return False
        k, s = e.key, self.state
        if k == pygame.K_ESCAPE:
            return True
        if s == "start" and k in (pygame.K_SPACE, pygame.K_RETURN):
            if self.audio_ok:
                try:
                    pygame.mixer.music.play(loops=-1, start=11.0)
                except pygame.error:
                    pass
            self.state = "playing"
        elif s == "playing":
            if k == pygame.K_p:
                self.state = "paused"
                if self.audio_ok:
                    pygame.mixer.music.pause()
            elif k == pygame.K_r:
                self.new_game()
                self.state = "playing"
        elif s == "paused" and k in (pygame.K_p, pygame.K_SPACE):
            self.state = "playing"
            if self.audio_ok:
                pygame.mixer.music.unpause()
        elif s == "game_over" and k in (pygame.K_SPACE, pygame.K_RETURN):
            self.new_game()
            self.state = "playing"
        elif s == "mission_complete":
            if k == pygame.K_BACKSPACE and self.pin:
                self.pin.pop()
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if "".join(self.pin) == self.mission_code:
                    self.mission_verified = True
                    self.state = "playing"
                    self.say("Mission verified - the portal at the end of the Ship Channel is open!", 4.0)
                else:
                    self.pin = []
                    self.say("Wrong code - try again.", 1.5)
            elif e.unicode.isdigit() and len(self.pin) < 6:
                self.pin.append(e.unicode)
        elif s == "portal_complete" and k == pygame.K_RETURN:
            self.state = "playing"
            self.portal_done = True
            self.player.x -= 250
            self.say("TRUE END reached - the real world needs this!", 4.0)
        return False

    def read_input(self, keys):
        ix = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        iy = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(keys[pygame.K_UP] or keys[pygame.K_w])
        if ix or iy:
            n = math.hypot(ix, iy)
            return ix / n, iy / n
        if pygame.mouse.get_pressed()[0]:
            mx, my = pygame.mouse.get_pos()
            dx, dy = mx + self.cam_x - self.player.x, my + self.cam_y - self.player.y
            d = math.hypot(dx, dy)
            if d > 14:
                strength = min(1.0, d / 160)
                return dx / d * strength, dy / d * strength
        return 0.0, 0.0

    # -- update ------------------------------------------------------------
    def update(self, dt, ix=0.0, iy=0.0):
        self.anim_t += dt
        for sn in self.snow:
            sn[1] += sn[2] * dt
            sn[0] += sn[4] * dt
        if self.state == "playing":
            self.update_playing(dt, ix, iy)
        tx, ty = self.camera_target()
        k = 1 - math.exp(-6 * dt)
        self.cam_x += (tx - self.cam_x) * k
        self.cam_y += (ty - self.cam_y) * k

    def update_playing(self, dt, ix, iy):
        self.t += dt
        p = self.player
        p.update(ix, iy, dt)
        self.score_timer += dt
        while self.score_timer >= 1:
            self.score_timer -= 1
            self.score += 1
        self.flash = max(0.0, self.flash - dt)
        self.shake = max(0.0, self.shake - dt)

        for q in self.pollution:
            q.update(dt, self.t)
        for s in self.sharks:
            s.update(p, dt)
        for w in self.wanderers:
            w.update(dt)
        for sc in self.schools:
            sc.update(p, dt, self.t)

        prect = p.rect()
        for q in list(self.pollution):
            if prect.colliderect(q.rect()):
                if q.info["collect"]:
                    self.pollution.remove(q)
                    self.score += 5
                    self.progress += 1
                    self.say(f"{q.info['hit']}  ({self.progress}/{MISSION_COUNT})", 2.0)
                    self.show_card(q.info["label"], q.info["fact"], good=True, seconds=6.0)
                    if self.progress >= MISSION_COUNT:
                        self.progress = 0
                        self.mission_code = f"{random.randint(100000, 999999)}"
                        self.pin = []
                        self.state = "mission_complete"
                elif p.invuln <= 0:
                    self.pollution.remove(q)
                    self.hurt(q.info["label"], q.info["hit"], q.info["fact"], q.x)
                    if self.state == "game_over":
                        return
        for f in list(self.food):
            if prect.colliderect(f.rect()):
                self.food.remove(f)
                self.score += 2
                if self.health < MAX_HEALTH:
                    self.health += 1
                    self.say("You ate the kelp - healed!", 1.8)
                else:
                    self.say("Tasty kelp! (+2)", 1.2)
        for s in self.sharks:
            if s.mode != "retreat" and p.invuln <= 0 and prect.colliderect(s.rect()):
                s.bite()
                self.hurt("SHARK BITE", "A shark bit you!", SHARK_FACT, p.x)
                if self.state == "game_over":
                    return

        # zone announcement
        zone = zone_at(p.x)
        if zone["name"] != self.region:
            self.region = zone["name"]
            self.say(f"Now in {zone['name']}. {zone['text']}", 3.0)

        # portal at the end of the map
        if math.hypot(p.x - PORTAL_X, p.y - PORTAL_Y) < 130 and not self.portal_done:
            if self.mission_verified:
                self.state = "portal_complete"
            else:
                p.vx = -220
                self.say("The portal is sealed. Collect 5 bottles first!", 2.5)

        # bubbles: from the fish and from the seabed
        self.bubble_timer -= dt
        if self.bubble_timer <= 0:
            self.bubble_timer = random.uniform(0.5, 1.1)
            self.bubbles.append([p.x + p.facing * 30, p.y - 6, random.uniform(2, 4.5), random.uniform(0, math.tau)])
            bx = p.x + random.uniform(-700, 700)
            self.bubbles.append([bx, floor_y(bx) - 4, random.uniform(2, 5), random.uniform(0, math.tau)])
        for b in self.bubbles:
            b[1] -= (40 + b[2] * 9) * dt
            b[0] += math.sin(self.t * 3 + b[3]) * 10 * dt
        self.bubbles = [b for b in self.bubbles if b[1] > SURFACE_Y]
        self.stream()

    # -- drawing -----------------------------------------------------------
    def draw(self):
        scr = self.screen
        ox = oy = 0
        if self.shake > 0:
            amp = 8 * self.shake / 0.35
            ox, oy = random.uniform(-amp, amp), random.uniform(-amp, amp)
        cam_x, cam_y = self.cam_x + ox, self.cam_y + oy
        t = self.anim_t

        scr.blit(self.gradient, (0, 0), (0, int(cam_y), WINDOW_W, WINDOW_H))
        self.draw_rays(cam_x, cam_y)
        self.draw_ridges(cam_x, cam_y)
        for w in self.wanderers:
            w.draw(scr, cam_x, cam_y, t)
        self.draw_corals(cam_x, cam_y)
        self.draw_seabed(cam_x, cam_y)
        self.draw_weeds(cam_x, cam_y, t)
        self.draw_dead_fish(cam_x, cam_y)
        for sc in self.schools:
            sc.draw(scr, cam_x, cam_y, t)
        for f in self.food:
            if self.on_screen(f.x, f.y, 60):
                f.draw(scr, cam_x, cam_y, t)
        for q in self.pollution:
            if self.on_screen(q.x, q.y, 80):
                q.draw(scr, cam_x, cam_y, t)
        for s in self.sharks:
            if self.on_screen(s.x, s.y, 200):
                s.draw(scr, cam_x, cam_y)
        self.draw_portal(cam_x, cam_y, t)
        self.player.draw(scr, cam_x, cam_y)
        self.draw_bubbles(cam_x, cam_y)
        self.draw_snow(cam_x, cam_y)

        tint, _, _ = zone_values(cam_x + WINDOW_W / 2)
        self.tint_surf.fill(tint)
        scr.blit(self.tint_surf, (0, 0))
        if self.flash > 0:
            self.tint_surf.fill((210, 30, 30, int(110 * self.flash / 0.45)))
            scr.blit(self.tint_surf, (0, 0))

        self.draw_surface(cam_x, cam_y)
        self.draw_hud()
        self.draw_message()
        self.draw_card()
        self.draw_state_overlay()

    def draw_rays(self, cam_x, cam_y):
        strength = clamp(1.0 - (cam_y + 250) / 1100, 0, 1)
        if strength < 0.03:
            return
        surf = self.ray_surf
        surf.fill((0, 0, 0, 0))
        top = SURFACE_Y - cam_y
        for r in self.rays:
            x0 = (r["x"] - cam_x * 0.45) % (WINDOW_W + 600) - 300 + math.sin(self.anim_t * 0.35 + r["ph"]) * 40
            w0, length, slant = r["w"], r["len"], r["slant"]
            left = lambda f: x0 + f * (-w0 * 1.2 - slant)
            right = lambda f: x0 + w0 + f * (w0 * 1.6 - slant)
            for f0, f1, a in ((0, 0.33, 34), (0.33, 0.66, 20), (0.66, 1.0, 9)):
                pts = [(left(f0), top + length * f0), (right(f0), top + length * f0),
                       (right(f1), top + length * f1), (left(f1), top + length * f1)]
                pygame.draw.polygon(surf, (200, 245, 255, int(a * strength * r["a"])), pts)
        self.screen.blit(surf, (0, 0))

    def draw_ridges(self, cam_x, cam_y):
        floor_col = water_color_at(SEA_FLOOR_Y)
        for factor, base_off, amp, k, target, mix in ((0.30, -230, 110, 0, (30, 85, 110), 0.35),
                                                       (0.55, -130, 80, 1, (10, 40, 55), 0.55)):
            color = rgb(lerp_tuple(floor_col, target, mix))
            pts = []
            for sx in range(-40, WINDOW_W + 80, 40):
                u = sx + cam_x * factor
                h = amp * (0.5 + 0.35 * math.sin(u / 260 + k) + 0.15 * math.sin(u / 97 + 2 * k))
                pts.append((sx, SEA_FLOOR_Y + base_off + (amp - h) - cam_y))
            if min(y for _, y in pts) < WINDOW_H:
                pygame.draw.polygon(self.screen, color, pts + [(pts[-1][0], WINDOW_H + 10), (pts[0][0], WINDOW_H + 10)])

    def draw_seabed(self, cam_x, cam_y):
        x0 = int(cam_x // 20) * 20 - 20
        pts = [(wx - cam_x, floor_y(wx) - cam_y) for wx in range(x0, int(cam_x) + WINDOW_W + 60, 20)]
        if min(y for _, y in pts) > WINDOW_H:
            return
        _, health, _ = zone_values(cam_x + WINDOW_W / 2)
        base = fog(lerp_tuple((120, 108, 82), SAND, health), SEA_FLOOR_Y, 0.35)
        pygame.draw.polygon(self.screen, base, pts + [(pts[-1][0], WINDOW_H + 10), (pts[0][0], WINDOW_H + 10)])
        pygame.draw.lines(self.screen, rgb(lerp_tuple(base, (255, 255, 235), 0.18)), False, pts, 3)
        pygame.draw.lines(self.screen, rgb(lerp_tuple(base, (0, 0, 0), 0.25)), False, [(x, y + 26) for x, y in pts], 8)
        for px, dy, r, shade in self.pebbles:
            sx = px - cam_x
            if -10 < sx < WINDOW_W + 10:
                sy = floor_y(px) + dy - cam_y
                if sy < WINDOW_H + 10:
                    pygame.draw.ellipse(self.screen, rgb(lerp_tuple(base, (0, 0, 0), 0.2 * shade)),
                                        (round(sx), round(sy), r * 2, r))

    def draw_weeds(self, cam_x, cam_y, t):
        if self.weed_strips:
            for x, ph in self.strips:
                sx = x - cam_x
                if -260 < sx < WINDOW_W + 260:
                    img = self.weed_strips[int(t * 3 + ph) % len(self.weed_strips)]
                    self.screen.blit(img, img.get_rect(midbottom=(round(sx), round(floor_y(x) - cam_y + 10))))
        for x, h, ph in self.weeds:
            sx = x - cam_x
            if not -40 < sx < WINDOW_W + 40:
                continue
            base_y = floor_y(x) - cam_y + 4
            if base_y < -150 or base_y - h > WINDOW_H:
                continue
            _, health, _ = zone_values(x)
            color = fog(lerp_tuple((96, 100, 50), (40, 135, 95), health), floor_y(x), 0.3)
            for blade in (-6, 0, 7):
                pts = [(sx + blade + math.sin(t * 1.3 + ph + j * 0.55) * (j * 2.2) + blade * j * 0.3,
                        base_y - j * h / 5) for j in range(6)]
                pygame.draw.lines(self.screen, color, False, pts, 4)

    def draw_corals(self, cam_x, cam_y):
        for x, vivid, branches in self.corals:
            sx = x - cam_x
            if not -80 < sx < WINDOW_W + 80:
                continue
            fy = floor_y(x)
            base_y = fy - cam_y + 6
            if base_y < -100 or base_y > WINDOW_H + 100:
                continue
            _, health, _ = zone_values(x)
            color = fog(lerp_tuple((205, 200, 185), vivid, health), fy, 0.3)
            for lean, length in branches:
                ex, ey = sx + math.sin(lean) * length, base_y - math.cos(lean) * length
                pygame.draw.line(self.screen, color, (sx, base_y), (ex, ey), 6)
                pygame.draw.circle(self.screen, color, (round(ex), round(ey)), 5)

    def draw_dead_fish(self, cam_x, cam_y):
        for x, ang, idx in self.dead_fish:
            sx = x - cam_x
            if not -60 < sx < WINDOW_W + 60:
                continue
            img = self.dead_fish_imgs[idx % len(self.dead_fish_imgs)]
            img = pygame.transform.rotate(pygame.transform.flip(img, False, True), math.degrees(ang))
            self.screen.blit(img, img.get_rect(center=(round(sx), round(floor_y(x) - cam_y - 6))))

    def draw_bubbles(self, cam_x, cam_y):
        for x, y, r, _ in self.bubbles:
            sx, sy = round(x - cam_x), round(y - cam_y)
            if -10 < sx < WINDOW_W + 10 and -10 < sy < WINDOW_H + 10:
                pygame.draw.circle(self.screen, (205, 238, 246), (sx, sy), int(r), 1)
                pygame.draw.circle(self.screen, (240, 252, 255), (sx - 1, sy - 1), 1)

    def draw_snow(self, cam_x, cam_y):
        color = rgb(lerp_tuple(water_color_at(cam_y + 360), (200, 225, 235), 0.35))
        for x, y, _, size, _ in self.snow:
            sx = (x - cam_x * 0.25) % WINDOW_W
            sy = (y - cam_y * 0.25) % WINDOW_H
            if sy > TOP_BAR_H:
                pygame.draw.circle(self.screen, color, (int(sx), int(sy)), size)

    def draw_surface(self, cam_x, cam_y):
        sy = SURFACE_Y - cam_y
        if sy < -20:
            return
        pygame.draw.rect(self.screen, (170, 225, 240), (0, 0, WINDOW_W, max(0, int(sy))))
        pts = [(x, sy + math.sin(x * 0.02 + self.anim_t * 1.6) * 3 + math.sin(x * 0.007 - self.anim_t * 0.9) * 4)
               for x in range(0, WINDOW_W + 20, 20)]
        pygame.draw.polygon(self.screen, (150, 225, 235), pts + [(WINDOW_W, sy + 14), (0, sy + 14)])
        pygame.draw.lines(self.screen, (235, 252, 255), False, pts, 2)

    def draw_portal(self, cam_x, cam_y, t):
        cx, cy = PORTAL_X - cam_x, PORTAL_Y - cam_y
        if not -260 < cx < WINDOW_W + 260:
            return
        open_ = self.mission_verified
        base = (120, 230, 255) if open_ else (230, 110, 100)
        size = 400
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        r = 150 + 10 * math.sin(t * 2.2)
        for rad, a in ((r + 30, 28), (r + 10, 55), (r - 10, 90)):
            pygame.draw.circle(surf, (*base, a), (size // 2, size // 2), int(rad), 10)
        pygame.draw.circle(surf, (*base, 70 if open_ else 35), (size // 2, size // 2), int(r - 30))
        for k in range(6):
            ang = t * (1.6 if open_ else 0.5) + k * math.tau / 6
            pygame.draw.circle(surf, (255, 255, 255, 170),
                               (int(size // 2 + math.cos(ang) * (r - 20)), int(size // 2 + math.sin(ang) * (r - 20))), 5)
        self.screen.blit(surf, surf.get_rect(center=(round(cx), round(cy))))

    # -- HUD / overlays ----------------------------------------------------
    def draw_hud(self):
        scr = self.screen
        pygame.draw.rect(scr, DEEP_BLUE, (0, 0, WINDOW_W, TOP_BAR_H))
        draw_text(scr, self.small_font, "DEEP CLEAN BLUE", WHITE, (20, 14), shadow=False)
        depth = max(0, (self.player.y - SURFACE_Y) / 20)
        draw_text(scr, self.small_font, f"Caribbean Sea  |  {self.region}  |  Depth {depth:0.0f} m",
                  MUTED_WHITE, (20, 46), shadow=False)
        draw_text(scr, self.small_font, f"Clean swim: {self.score}", WHITE, (620, 16), shadow=False)
        draw_text(scr, self.small_font, "Health", MUTED_WHITE, (620, 47), shadow=False)
        for i in range(MAX_HEALTH):
            draw_heart(scr, 712 + i * 30, 56, 20, CORAL if i < self.health else (72, 93, 107))
        bar_w = 280
        px = WINDOW_W - bar_w - 20
        pygame.draw.rect(scr, (28, 40, 46), (px, 16, bar_w, 34), border_radius=8)
        fill = self.progress / MISSION_COUNT * (bar_w - 8)
        if fill > 0:
            pygame.draw.rect(scr, CORAL, (px + 4, 20, fill, 26), border_radius=6)
        pygame.draw.rect(scr, (117, 187, 176), (px, 16, bar_w, 34), 2, border_radius=8)
        label = ("Mission done - find the portal!" if self.mission_verified
                 else f"Collect bottles: {self.progress}/{MISSION_COUNT}")
        draw_text(scr, self.small_font, label, WHITE, (px + 10, 25), shadow=False)
        draw_text(scr, self.small_font, "P pause  |  R restart  |  Esc quit", MUTED_WHITE, (px, 58), shadow=False)

    def draw_message(self):
        if self.msg and self.t < self.msg_until:
            lines = wrap_text(self.body_font, self.msg, 900)
            for i, line in enumerate(lines):
                draw_text(self.screen, self.body_font, line, WHITE, (WINDOW_W // 2, TOP_BAR_H + 28 + i * 26), center=True)

    def draw_card(self):
        if not self.card or self.t >= self.card_until or self.state not in ("playing", "paused"):
            return
        card = self.card
        has_img = self.postcard is not None
        text_w = 380 if has_img else 640
        lines = wrap_text(self.small_font, card["fact"], text_w)
        h = max(30 + 24 + len(lines) * 22 + 20, 150 if has_img else 0)
        w = text_w + (370 if has_img else 40)
        rect = pygame.Rect(0, 0, w, h)
        rect.midbottom = (WINDOW_W // 2, WINDOW_H - 16)
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((3, 25, 48, 232))
        self.screen.blit(panel, rect)
        pygame.draw.rect(self.screen, PANEL_EDGE if not card["good"] else (120, 220, 150), rect, 2, border_radius=12)
        tx = rect.x + 20 + (350 if has_img else 0)
        draw_text(self.screen, self.body_font, card["label"], (255, 214, 120), (tx, rect.y + 14), shadow=False)
        for i, line in enumerate(lines):
            draw_text(self.screen, self.small_font, line, WHITE, (tx, rect.y + 44 + i * 22), shadow=False)
        if has_img:
            self.screen.blit(self.postcard, (rect.x + 12, rect.y + 10))
            self.screen.blit(self.reality, (rect.x + 190, rect.y + 10))
            draw_text(self.screen, self.small_font, "Tourist postcard", MUTED_WHITE, (rect.x + 14, rect.y + 118), shadow=False)
            draw_text(self.screen, self.small_font, "Polluted reality", MUTED_WHITE, (rect.x + 192, rect.y + 118), shadow=False)

    def draw_panel(self, title, lines, width=720, footer=None):
        wrapped = []
        for line in lines:
            wrapped.extend(wrap_text(self.body_font, line, width - 60) or [""])
        height = 110 + len(wrapped) * 30 + (40 if footer else 0)
        rect = pygame.Rect(0, 0, width, height)
        rect.center = (WINDOW_W // 2, WINDOW_H // 2 + 30)
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((3, 25, 48, 235))
        self.screen.blit(panel, rect)
        pygame.draw.rect(self.screen, PANEL_EDGE, rect, 2, border_radius=14)
        draw_text(self.screen, self.title_font, title, WHITE, (rect.centerx, rect.y + 44), center=True)
        for i, line in enumerate(wrapped):
            draw_text(self.screen, self.body_font, line, MUTED_WHITE, (rect.centerx, rect.y + 96 + i * 30),
                      shadow=False, center=True)
        if footer:
            draw_text(self.screen, self.title_font, footer, (255, 214, 120), (rect.centerx, rect.bottom - 40),
                      center=True)

    def draw_state_overlay(self):
        s = self.state
        if s == "start":
            self.draw_panel("Welcome to the Caribbean Sea",
                            ["Swim with WASD / arrow keys, or hold the left mouse button.",
                             "Collect 5 bottles to clean the harbour. Avoid bags, oil, junk, drain runoff and sharks.",
                             "Eat kelp to heal. Swim east to the portal at the end of the map.",
                             "Press Space or Enter to start  |  P pauses  |  Esc quits"])
        elif s == "paused":
            self.draw_panel("Paused", ["Press P or Space to continue.", "Press Esc to quit."])
        elif s == "game_over":
            self.draw_panel("The water got too polluted",
                            [f"Clean swim score: {self.score}",
                             (self.card or {}).get("fact", "Avoid the pollution to protect your fish."),
                             "Press Space or Enter to try again  |  Esc quits"])
        elif s == "mission_complete":
            typed = " ".join(self.pin + ["_"] * (6 - len(self.pin)))
            self.draw_panel("MISSION COMPLETE!",
                            [f"You collected {MISSION_COUNT} bottles. Your mission code is {self.mission_code}.",
                             "Type the code with your number keys and press Enter to verify."],
                            footer=typed)
        elif s == "portal_complete":
            self.draw_panel("TRUE END REACHED",
                            ["You made it to the far end of the map. The real world needs your help too.",
                             "Press Enter to keep swimming."])


def main():
    game = Game()
    while True:
        dt = min(game.clock.tick(FPS) / 1000, 0.05)
        for event in pygame.event.get():
            if game.handle_event(event):
                pygame.quit()
                return
        ix, iy = game.read_input(pygame.key.get_pressed())
        game.update(dt, ix, iy)
        game.draw()
        pygame.display.flip()


if __name__ == "__main__":
    main()
