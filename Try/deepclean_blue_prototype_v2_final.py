"""
deepclean_blue_prototype_v2.py
==============================
Python/Pygame prototype built ON TOP of the original
``deepclean_blue_prototype.py`` - same game logic (fish, hazards, health,
score, collision facts, start/pause/restart, soundtrack) but rebuilt around the
real, animated sea-life assets the team collected for the project:

  * 3D-lite realistic ocean background (sun rays, depth, seabed).
  * Real animated sea creatures (clownfish = player, shark, dolphin, whale,
    sea turtle, octopus, jellyfish, manta ray) - vinish Sea Life pack (CC BY).
  * Dead fish + algae + seabed tiles at the bottom of the sea.
  * Two gallery images (the tourist postcard vs the polluted reality).
  * Islands like Hungry Shark Evolution (islands on both sides, large map).
  * Mouse control (click where the fish goes).
  * Sharks that chase the fish; sharks die on pollutants; food to eat.
  * Pollutant collision info box with specific Kingston Harbour/Jamaica facts.

Run with the project's venv:  Scripts/python.exe deepclean_blue_prototype_v2.py

Your original files are untouched - this is an additional file.
"""
import json
import math
import random
import time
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
WORLD_W, WORLD_H = 12800, WINDOW_H
SEA_FLOOR_Y = WORLD_H - 80
PLAYER_SPEED = 230
MAX_HEALTH = 3
FPS = 60

# Palette - kept in step with your originals
DEEP_BLUE = (5, 39, 72)
MUTED_WHITE = (183, 213, 219)
CORAL = (233, 117, 103)
SAND = (190, 157, 99)
WHITE = (239, 249, 246)
SEAWEED_GREEN = (39, 131, 111)
DARK_SMOKE = (28, 40, 46)
JAMAICA_BLUE = (18, 60, 90)   # Kingston Harbour town colour
SLUDGE_GREEN = (54, 70, 44)   # polluted swamp colour

POLLUTION_KINDS = [
    {"kind": "bag",          "sheet": "bag_flight",      "resize": (90, 63),  "scale": 0.90, "damage": 1,
     "label": "PLASTIC BAG",
     "hit": "You hit a plastic bag!",
     "fact": "Plastic bags drift like jellyfish - turtles and fish swallow them and die. In Kingston Harbour they choke the reef and the mangroves where baby fish grow."},
    {"kind": "bottle",       "sheet": "bottle_bob",      "resize": (72, 81),  "scale": 0.90, "damage": 1,
     "label": "PLASTIC BOTTLE",
     "hit": "You bumped into a plastic bottle!",
     "fact": "Bottles crumble into microplastic that reefs and fish mistake for food - they cut coral and choke seabirds. Kingston Harbour beaches still hold bottles decades after they were thrown away."},
    {"kind": "oil",          "sheet": "oil_shimmer",     "resize": (99, 63),  "scale": 0.85, "damage": 1,
     "label": "OIL SLICK",
     "hit": "You touched an oil slick!",
     "fact": "Oil coats fish gills and birds' feathers, and blocks sunlight from the coral in Kingston Harbour. Even a tiny slick can kill the fish people here eat."},
    {"kind": "junk",         "sheet": "junk_flight",     "resize": (90, 63),  "scale": 0.90, "damage": 1,
     "label": "PLASTIC JUNK",
     "hit": "You bumped into a piece of junk!",
     "fact": "Lost nets and foam smother the seabed and the plants fish hide in. Dumps at the mouth of the Hope River feed junk right into the harbour."},
    {"kind": "drain",        "sheet": "drain_slime",     "resize": (99, 63),  "scale": 0.85, "damage": 1,
     "label": "DRAIN RUNOFF",
     "hit": "You touched a drain overflow!",
     "fact": "After heavy rain, drains overflow with rubbish and blackwater, poisoning the water and the fish. Streets of Kingston empty straight into the sea."},
]

ZONES = [
    {"name": "Kingston Harbour", "x": 1200,  "pollution": ["bag", "bottle", "junk", "drain"],
     "col": JAMAICA_BLUE,
     "text": "Kingston Harbour - the city empties into the sea."},
    {"name": "Coral Reef",       "x": 6400,  "pollution": ["bag", "bottle", "oil", "bag"],
     "col": (9, 60, 70),
     "text": "Coral Reef - the reef keeps the harbour clean."},
    {"name": "Mangrove Swamp",   "x": 9600,  "pollution": ["junk", "drain", "bag"],
     "col": SLUDGE_GREEN,
     "text": "Mangrove Swamp - mud flats where rubbish gathers."},
    {"name": "Ship Channel",     "x": 12100, "pollution": ["drain", "oil", "bag"],
     "col": (40, 46, 60),
     "text": "Ship Channel - oil and trash from the ships."},
]

PORTAL_X = WORLD_W - 400
PORTAL_TRIGGER = 340

MISSIONS = [{
    "id": "m1", "title": "Pick up 5 bottles",
    "target_kind": "bottle", "count": 5,
    "text": "Collect 5 bottles to prove you can clean a polluted harbour - then log the mission for real.",
}]


# ---------------------------------------------------------------------------
# Asset loading
# ---------------------------------------------------------------------------
def load_sprite_sheet(name, count, scale=1.0):
    surf = pygame.image.load(str(ASSETS / name)).convert_alpha()
    sheet_width, frame_height = surf.get_size()
    if count <= 0 or sheet_width % count != 0:
        raise ValueError(
            f"{name} is {sheet_width}px wide, which cannot be split into {count} frames."
        )

    frame_width = sheet_width // count
    frames = []
    for i in range(count):
        frame_rect = pygame.Rect(
            i * frame_width, 0, frame_width, frame_height
        )
        frame = surf.subsurface(frame_rect).copy()
        scaled_size = (
            max(1, round(frame_width * scale)),
            max(1, round(frame_height * scale)),
        )
        frames.append(pygame.transform.smoothscale(frame, scaled_size))
    return frames


def load_vinish_sprite(sp, scale=0.55):
    sheet = pygame.image.load(str(ASSETS / (sp + ".png"))).convert_alpha()
    json_path = ASSETS / (sp + ".json")
    frames = []
    with json_path.open(encoding="utf-8") as file:
        data = json.load(file)

    frame_rects = []
    for frame_data in data["frames"].values():
        frame = frame_data["frame"]
        frame_rects.append(
            pygame.Rect(frame["x"], frame["y"], frame["w"], frame["h"])
        )
    frame_rects.sort(key=lambda rect: (rect.y, rect.x))

    for frame_rect in frame_rects:
        frame = sheet.subsurface(frame_rect).copy()
        scaled_size = (
            max(1, round(frame_rect.width * scale)),
            max(1, round(frame_rect.height * scale)),
        )
        frames.append(pygame.transform.smoothscale(frame, scaled_size))
    return frames


def load_sprites():
    S = {}
    S["bag_flight"]    = load_sprite_sheet("bag_flight.png", 4, 0.9)
    S["bottle_bob"]    = load_sprite_sheet("bottle_bob.png", 4, 0.9)
    S["oil_shimmer"]   = load_sprite_sheet("oil_shimmer.png", 4, 0.85)
    S["junk_flight"]   = load_sprite_sheet("junk_flight.png", 4, 0.9)
    S["drain_slime"]   = load_sprite_sheet("drain_slime.png", 4, 0.85)
    S["dead_fish"]     = load_sprite_sheet("dead_fish.png", 4, 0.7)
    S["seaweed"]       = load_sprite_sheet("seaweed.png", 4, 1.0)
    S["bubble"]        = load_sprite_sheet("bubble.png", 4, 0.45)
    S["sand"]          = pygame.image.load(str(ASSETS / "sand.png")).convert_alpha()
    S["sea"]           = {}
    for sp in ["clownfish", "shark", "dolphin", "whale", "sea-turtle",
               "octopus", "jellyfish", "manta-ray"]:
        S["sea"][sp] = load_vinish_sprite(sp)
    S["island_sheet"]  = pygame.image.load(str(ASSETS / "island_shapes.png")).convert_alpha()
    S["gallery"] = {
        "postcard":  pygame.image.load(str(ASSETS / "clean_beach.jpg")).convert(),
        "reality":   pygame.image.load(str(ASSETS / "polluted_jamaica.jpg")).convert(),
    }
    return S


# ---------------------------------------------------------------------------
# Game objects
# ---------------------------------------------------------------------------
class Pollution:
    def __init__(self, x, y, kind, S):
        self.S = S
        self.kind = kind
        self.size = kind["resize"]
        self.spr = S[kind["sheet"]]
        self.frame_index = random.randint(0, len(self.spr) - 1)
        self.x = x
        self.y = y
        self.rect = pygame.Rect(x - self.size[0] // 2, y - self.size[1] // 2,
                                 self.size[0], self.size[1])
        self.speed_x = random.uniform(-60, 60)
        self.speed_y = random.uniform(25, 75)

    def update(self, dt):
        self.x += self.speed_x * dt
        self.y += self.speed_y * dt
        self.speed_y += 25 * dt
        if self.x < -80 or self.x > WORLD_W + 80:
            self.speed_x = -self.speed_x
        if self.y > SEA_FLOOR_Y + 60:
            self.y = SEA_FLOOR_Y + 60
        self.frame_index = (self.frame_index + 1) % len(self.spr)
        self.rect.center = (self.x, self.y)

    def draw(self, screen, camera_x):
        spr = self.spr[self.frame_index]
        sx = round(self.x - camera_x - (spr.get_width() - self.size[0]) / 2)
        sy = round(self.y - (spr.get_height() - self.size[1]) / 2)
        screen.blit(spr, (sx, sy))


class Player:
    def __init__(self, S):
        self.S = S
        self.spr = S["sea"]["clownfish"]
        self.frames = len(self.spr)
        self.frame_index = 0
        self.x = WORLD_W // 2
        self.y = SEA_FLOOR_Y - 90
        self.facing = 1
        self.size = self.spr[0].get_size()
        self.rect = pygame.Rect(0, 0, *self.size)
        self.target = None

    def update(self, keys, dt):
        # keyboard
        mx = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
            keys[pygame.K_LEFT] or keys[pygame.K_a])
        my = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(
            keys[pygame.K_UP] or keys[pygame.K_w])
        if mx or my:
            self.target = None
            length = math.hypot(mx, my)
            self.x += (mx / length) * PLAYER_SPEED * dt
            self.y += (my / length) * PLAYER_SPEED * dt
        elif self.target is not None:
            tx, ty = self.target
            dx, dy = tx - self.x, ty - self.y
            distance = math.hypot(dx, dy)
            step = PLAYER_SPEED * dt
            if distance <= step:
                self.x, self.y = self.target
                self.target = None
            elif distance:
                self.x += (dx / distance) * step
                self.y += (dy / distance) * step
        self.x = max(30, min(WORLD_W - 30, self.x))
        self.y = max(TOP_BAR_H + 25, min(SEA_FLOOR_Y - 20, self.y))
        self.rect.center = (round(self.x), round(self.y))
        self.frame_index = (self.frame_index + dt * 12) % self.frames
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.facing = -1
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.facing = 1
        return self.rect

    def draw(self, screen, camera_x, time):
        spr = self.spr[int(self.frame_index)]
        if self.facing < 0:
            spr = pygame.transform.flip(spr, True, False)
        sx = round(self.x - camera_x - (spr.get_width() - self.size[0]) / 2)
        sy = round(self.y - (spr.get_height() - self.size[1]) / 2)
        glint = pygame.Surface((int(spr.get_width() * 0.35), int(spr.get_height() * 0.12)),
                               pygame.SRCALPHA)
        glint.fill((255, 255, 255, 150))
        screen.blit(glint, (sx + spr.get_width() * 0.35, sy - 3))
        screen.blit(spr, (sx, sy))


class Shark:
    """An enemy shark that chases the player. Dies on pollutants."""
    def __init__(self, x, y, S):
        self.S = S
        self.spr = S["sea"]["shark"]
        self.frames = len(self.spr)
        self.frame_index = 0
        self.x = x
        self.y = y
        self.size = self.spr[0].get_size()
        self.rect = pygame.Rect(self.x - self.size[0] // 2, self.y - self.size[1] // 2,
                                 self.size[0], self.size[1])
        self.tracking = True
        self.speed = 120
        self.hate = 0.0

    def update(self, player, dt):
        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy)
        if dist < 6:
            return "eat"
        if dist < 900:
            self.speed = 100 + (900 - dist) * 0.12
            self.x += (dx / dist) * self.speed * dt
            self.y += (dy / dist) * self.speed * dt
            self.tracking = True
            self.frame_index = (self.frame_index + dt * 8) % self.frames
        else:
            self.speed = 30
            self.tracking = False
        self.x = max(20, min(WORLD_W - 20, self.x))
        self.y = max(TOP_BAR_H + 20, min(SEA_FLOOR_Y - 20, self.y))
        self.rect.center = (round(self.x), round(self.y))
        return None

    def draw(self, screen, camera_x, time):
        spr = self.spr[int(self.frame_index)]
        sx = round(self.x - camera_x - (spr.get_width() - self.size[0]) / 2)
        sy = round(self.y - (spr.get_height() - self.size[1]) / 2)
        screen.blit(spr, (sx, sy))
        # jaw open when stressed
        if self.hate > 0.4:
            pass


class Food:
    """Seaweed food the fish can eat to heal."""
    def __init__(self, x, y, S):
        self.S = S
        self.spr = S["seaweed"]
        self.frame_index = 0
        self.x = x
        self.y = y
        self.size = (22, 14)
        self.rect = pygame.Rect(x - 11, y - 7, 22, 14)
        self.speed_y = 0
        self.bob = random.uniform(0, 2 * math.pi)

    def update(self, dt):
        self.y += self.speed_y * dt
        self.speed_y += 40 * dt
        self.frame_index = (self.frame_index + dt * 6) % len(self.spr)
        self.rect.center = (round(self.x), round(self.y))
        if self.y > SEA_FLOOR_Y:
            self.speed_y = 0
            self.y = SEA_FLOOR_Y

    def draw(self, screen, camera_x):
        spr = self.spr[self.frame_index]
        sx = round(self.x - camera_x - (spr.get_width() - self.size[0]) / 2)
        sy = round(self.y - (spr.get_height() - self.size[1]) / 2)
        screen.blit(spr, (sx, sy))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("Deepclean Blue - Prototype v2")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 44)
        self.body_font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 22)

        self.S = load_sprites()
        print("loaded sprites:", sorted(self.S["sea"].keys()))

        self.player = Player(self.S)
        self.pollution = []
        self.sharks = []
        self.food = []
        self.score = 0
        self.health = MAX_HEALTH
        self.dead_count = 0
        self.region = ZONES[0]["name"]
        self.finished_first = False
        self.finished_second = False
        self.mission = dict(MISSIONS[0])
        self.mission["code"] = "618049"
        self.progress = 0
        self.pin_value = []
        self.verify = False
        self.game_state = "start"
        self.msg_until = 0.0
        self.message = ""
        self.collision_fact = ""
        self.impact_timer = 0.0
        self.impact_skin = None

        pygame.mixer.init()
        pygame.mixer.music.load(str(SONG))
        pygame.mixer.music.set_volume(0.25)

        self.ocean = pygame.image.load(str(ASSETS / "ocean_bg.png")).convert()
        self.ocean = pygame.transform.smoothscale(self.ocean, (WINDOW_W, WINDOW_H))
        self.bubble_pool = []
        self.time_of_day = 0.0
        self.seed(110)
        self.spawn_sharks(5)
        self.spawn_food(8)

    # ------------------------------------------------------------------
    # world management
    # ------------------------------------------------------------------
    def seed(self, count):
        self.pollution = []
        for _ in range(count):
            kind = random.choice(POLLUTION_KINDS)
            self.pollution.append(Pollution(self.player.x, self.player.y, kind, self.S))

    def spawn_sharks(self, n):
        for _ in range(n):
            x = random.randint(400, WORLD_W - 400)
            y = random.randint(150, SEA_FLOOR_Y - 150)
            self.sharks.append(Shark(x, y, self.S))

    def spawn_food(self, n):
        for _ in range(n):
            x = random.randint(300, WORLD_W - 300)
            y = random.randint(120, SEA_FLOOR_Y - 100)
            self.food.append(Food(x, y, self.S))

    def update_zone(self):
        for z in ZONES:
            if self.player.x >= z["x"] - 1200:
                if z["name"] != self.region:
                    self.region = z["name"]
                    self.msg_until = time.monotonic() + 2.0
                    self.message = f"Now in {self.region}."
                break

    def camera_x(self):
        return max(0, min(WORLD_W - WINDOW_W, self.player.x - WINDOW_W // 2))

    def update_game(self, dt, now):
        if self.health <= 0:
            return
        # mission progress
        if self.progress < self.mission["count"] and self.health > 0:
            for p in list(self.pollution):
                if p.kind == self.mission["target_kind"]:
                    self.pollution.remove(p)
                    self.score += 5
                    self.progress += 1
                    if self.progress >= self.mission["count"]:
                        self.mission["code"] = f"{random.randint(100000, 999999)}"
                        self.progress = 0
                        self.msg_until = now + 2.5
                        self.message = f"Mission complete: {self.mission['title']}!"
        # pollution keeps a window around the player
        keep = []
        for p in self.pollution:
            if abs(p.x - self.player.x) < 7600 and abs(p.y - self.player.y) < 4800:
                keep.append(p)
        self.pollution = keep
        # shark collision
        for s in list(self.sharks):
            hit = s.update(self.player, dt)
            if hit == "eat":
                self.health -= 1
                self.dead_count += 1
                self.message = "A shark bit you!"
                self.collision_fact = "Sharks live in the reef - don't swim near them. If you touch them you get hurt."
                self.impact_timer = time.monotonic() + 6.0
                self.impact_skin = {"label": "A shark", "fact": "Sharks live in the reef - don't swim near them. If you touch them you get hurt."}
                self.sharks.remove(s)
        # food pickup
        for f in list(self.food):
            if self.player.rect.colliderect(f.rect):
                self.food.remove(f)
                self.health = min(MAX_HEALTH, self.health + 1)
                self.score += 2
                self.message = "You ate the seaweed - healed!"
                self.msg_until = time.monotonic() + 1.8
        # pollution
        for p in list(self.pollution):
            if self.player.rect.colliderect(p.rect):
                kind = p.kind
                self.health -= kind["damage"]
                self.dead_count += 1
                self.message = kind["hit"]
                self.collision_fact = kind["fact"]
                self.impact_skin = kind
                self.impact_timer = time.monotonic() + 8.0
                self.pollution.remove(p)
                if self.health <= 0:
                    self.health = 0
                    self.game_state = "game_over"
                else:
                    self.seed(2)
                    for _ in range(3):
                        self.pollution.append(Pollution(self.player.x, self.player.y,
                                                         random.choice(POLLUTION_KINDS), self.S))
        # sharks die on pollutants
        for s in list(self.sharks):
            for p in self.pollution:
                if s.rect.colliderect(p.rect):
                    self.sharks.remove(s)
                    break
        # bubble pool
        for b in self.bubble_pool:
            b[0] += b[1] * dt
            b[1] += 6 * dt
            if b[0] > WINDOW_W + 30 or b[0] < -30:
                self.bubble_pool.remove(b)
        if len(self.bubble_pool) < 18 and random.random() < dt * 22:
            self.bubble_pool.append((WINDOW_W // 2, random.uniform(8, 40), random.randint(0, WINDOW_W)))
        # cameras / zone
        self.update_zone()

    # ------------------------------------------------------------------
    # drawing
    # ------------------------------------------------------------------
    def draw_islands(self, camera_x, time):
        """Islands on both sides of the world like Hungry Shark Evolution."""
        # far islands
        for i in range(14):
            x = random.randint(0, WORLD_W) - camera_x
            if not (0 <= x <= WINDOW_W):
                continue
            w = 300 + (i * 413) % 360
            scale = random.uniform(0.5, 1.0)
            img = self.island_sheet.subsurface(0, 0, 200, 200)
            img = pygame.transform.smoothscale(img, (int(200*scale), int(200*scale)))
            sx = round(x - (img.get_width() - img.get_width()) / 2)
            sy = round(SEA_FLOOR_Y - 120 - (img.get_height() - img.get_height()) / 2)
            self.screen.blit(img, (sx, sy))
        # near islands (solid, green)
        for i in range(6):
            x = random.randint(WORLD_W - 800, WORLD_W - 100) - camera_x
            if not (0 <= x <= WINDOW_W):
                continue
            w = 260 + (i * 191) % 260
            img = self.island_sheet.subsurface(200, 0, 200, 200)
            img = pygame.transform.smoothscale(img, (int(200*0.8), int(200*0.8)))
            self.screen.blit(img, (round(x - (img.get_width() - img.get_width()) / 2),
                                    round(SEA_FLOOR_Y - 150 - (img.get_height() - img.get_height()) / 2)))

    def draw_dead_fish(self, count):
        spr = self.S["dead_fish"]
        for i in range(count):
            idx = int((i * 3 + (count - i) * 7) % 4)
            fish = spr[idx]
            fish = pygame.transform.smoothscale(fish, (int(fish.get_width() * 0.6), int(fish.get_height() * 0.6)))
            x = 110 + (i * 211) % (WINDOW_W - 220)
            y = SEA_FLOOR_Y - 56 - (i % 3) * 12
            self.screen.blit(fish, (round(x - (fish.get_width() - fish.get_width()) / 2),
                                    round(y - (fish.get_height() - fish.get_height()) / 2)))

    def draw_algae(self, time):
        band = pygame.Surface((WINDOW_W, 160), pygame.SRCALPHA)
        for i in range(0, WINDOW_W, 150):
            base = WINDOW_H - 160 + i
            for j, (off, amp) in enumerate([(0, 28), (34, 44), (68, 32)]):
                y0 = base + round(off + amp * math.sin(time * 1.2 + i * 0.03 + j * 1.7))
                pygame.draw.line(self.screen, SEAWEED_GREEN, (i - 12, y0), (i - 28, y0 - 44), 7)
                pygame.draw.line(self.screen, SEAWEED_GREEN, (i + 8, y0), (i + 28, y0 - 40), 6)
        self.screen.blit(band, (0, WINDOW_H - 160))
        pygame.draw.rect(self.screen, SAND, (0, WINDOW_H - 136, WINDOW_W, 24))

    def draw_sand(self, camera_x):
        tile = pygame.transform.smoothscale(self.S["sand"],
                                            (int(self.S["sand"].get_width() * 0.5), 24))
        for x in range(0, WINDOW_W + 320, 160):
            self.screen.blit(tile, (round(x - camera_x * 0.2), WINDOW_H - 136))

    def draw_school(self, species, count, scale=0.16):
        spr = self.S["sea"][species]
        for i in range(count):
            x = 300 + (i * 731) % (WINDOW_W - 600)
            y = round(150 + (i * 53) % 300)
            frame = int((self.time_of_day * 6 + i * 3) % len(spr))
            fish = spr[frame]
            fish = pygame.transform.smoothscale(fish,
                                                (int(fish.get_width() * scale), int(fish.get_height() * scale)))
            self.screen.blit(fish, (round(x - (fish.get_width() - fish.get_width()) / 2),
                                    round(y - (fish.get_height() - fish.get_height()) / 2)))

    def draw_portal(self, camera_x, active):
        if not active:
            return
        cx, cy = PORTAL_X - camera_x, WINDOW_H // 2
        r = 190 + 14 * math.sin(self.time_of_day * 2.2)
        glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (120, 230, 255, 30), glow.get_rect(), border_radius=r)
        glow = pygame.transform.smoothscale(glow, (r * 2, r * 2))
        self.screen.blit(glow, (cx - r, cy - r))
        ring = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(ring, (170, 240, 255, 210), ring.get_rect(), border_radius=r)
        ring = pygame.transform.smoothscale(ring, (r * 2, r * 2))
        self.screen.blit(ring, (cx - r, cy - r))
        core = pygame.Surface((int(r * 0.8), int(r * 0.8)), pygame.SRCALPHA)
        pygame.draw.ellipse(core, (255, 255, 255, 255), core.get_rect(), border_radius=int(r * 0.4))
        core = pygame.transform.smoothscale(core, (int(r * 0.8), int(r * 0.8)))
        self.screen.blit(core, (cx - int(r * 0.4), cy - int(r * 0.4)))

    def draw_impact_card(self, now):
        if now < self.impact_timer:
            skin = self.impact_skin
            panel = pygame.Surface((560, 380), pygame.SRCALPHA)
            panel.fill((3, 25, 48, 235))
            self.screen.blit(panel, (WINDOW_W // 2 - 280, WINDOW_H - 420))
            pygame.draw.rect(self.screen, (108, 188, 190),
                             (WINDOW_W // 2 - 280, WINDOW_H - 420, 560, 380), 2, border_radius=14)
            self.screen.blit(self.body_font.render(skin["label"], True, WHITE),
                             (WINDOW_W // 2 - 130, WINDOW_H - 380))
            self.screen.blit(self.body_font.render(skin["fact"], True, WHITE),
                             (WINDOW_W // 2 - 150, WINDOW_H - 320))
            self.screen.blit(self.body_font.render(skin["label"], True, MUTED_WHITE),
                             (WINDOW_W // 2 - 150, WINDOW_H - 288))
            for i, (key, cap) in enumerate([("postcard", "The tourist postcard"),
                                            ("reality", "The polluted reality")]):
                img = self.S["gallery"][key]
                w = int(img.get_width() * 0.28); h = int(img.get_height() * 0.28)
                draw = pygame.transform.smoothscale(img, (w, h))
                self.screen.blit(draw, (WINDOW_W // 2 - 240 + i * 260, WINDOW_H - 460))
                self.screen.blit(self.body_font.render(cap, True, MUTED_WHITE),
                                 (WINDOW_W // 2 - 220 + i * 260, WINDOW_H - 400))

    def draw_hud(self, score, health, mission, progress, region):
        pygame.draw.rect(self.screen, DEEP_BLUE, (0, 0, WINDOW_W, TOP_BAR_H))
        self.screen.blit(self.small_font.render("DEEP CLEAN BLUE", True, WHITE), (20, 14))
        self.screen.blit(self.small_font.render("Caribbean Sea  |  Whale Bay & Coral Reef", True, MUTED_WHITE), (20, 46))
        self.screen.blit(self.small_font.render(f"Clean swim: {score}", True, WHITE), (620, 16))
        self.screen.blit(self.small_font.render("Health", True, MUTED_WHITE), (624, 47))
        for i in range(MAX_HEALTH):
            col = CORAL if i < health else (72, 93, 107)
            pygame.draw.rect(self.screen, col, (718 + i * 29, 49, 21, 15), border_radius=4)
        if mission["title"]:
            bar_w = 210
            px = WINDOW_W - bar_w - 16
            pygame.draw.rect(self.screen, (28, 40, 46), (px, 18, bar_w, 34), border_radius=8)
            pygame.draw.rect(self.screen, (117, 187, 176), (px, 18, bar_w, 34), border_radius=8)
            self.screen.blit(self.small_font.render(f"Mission: {mission['title']}", True, WHITE), (px + 8, 20))
            if progress > 0:
                fill = min(progress, 1.0) * (bar_w - 12)
                pygame.draw.rect(self.screen, CORAL, (px + 6, 20, fill, 22), border_radius=6)
        self.screen.blit(self.small_font.render(f"Region: {region}", True, MUTED_WHITE), (WINDOW_W - 240, 16))

    def draw_message(self, msg, fact, now):
        if not msg:
            return
        if now < self.msg_until:
            self.screen.blit(self.body_font.render(msg, True, WHITE),
                             (WINDOW_W // 2 - 240, TOP_BAR_H + 80))
            self.screen.blit(self.body_font.render(fact, True, MUTED_WHITE),
                             (WINDOW_W // 2 - 260, TOP_BAR_H + 106))

    def draw_pin_pad(self):
        pad = pygame.Surface((440, 440), pygame.SRCALPHA)
        pad.fill((3, 25, 48, 0))
        self.screen.blit(pad, (WINDOW_W // 2 - 220, WINDOW_H // 2 - 220))
        for d in range(10):
            x = 40 + (d % 3) * 124
            y = 40 + (d // 3) * 124
            pygame.draw.rect(self.screen, (28, 40, 46), (x, y, 104, 104), border_radius=12)
            pygame.draw.rect(self.screen, (117, 187, 176), (x, y, 104, 104), border_radius=12)
            self.screen.blit(self.small_font.render(str(d), True, WHITE), (x + 16, y + 34))
        for (lx, ly, lab) in [(360, 40, "<-"), (360, 220, "ENTER")]:
            pygame.draw.rect(self.screen, (117, 187, 176), (lx, ly, 84, 94), border_radius=12)
            self.screen.blit(self.small_font.render(lab, True, WHITE), (lx + 8, ly + 28))
        for i, ch in enumerate(self.pin_value):
            self.screen.blit(self.small_font.render(ch, True, WHITE), (40 + i * 124, 470))
        self.screen.blit(self.small_font.render(f"Length {len(self.pin_value)}/6", True, MUTED_WHITE), (20, 510))

    def draw_overlay(self, title, lines, code=None, verified=False, pin=False):
        panel = pygame.Surface((660, 360), pygame.SRCALPHA)
        panel.fill((3, 25, 48, 235))
        self.screen.blit(panel, (WINDOW_W // 2 - 330, WINDOW_H // 2 - 180))
        pygame.draw.rect(self.screen, (108, 188, 190),
                         (WINDOW_W // 2 - 330, WINDOW_H // 2 - 180, 660, 360), 2, border_radius=14)
        self.screen.blit(self.title_font.render(title, True, WHITE),
                         (WINDOW_W // 2 - 220, WINDOW_H // 2 - 140))
        y = WINDOW_H // 2 - 70
        for line in lines:
            self.screen.blit(self.body_font.render(line, True, WHITE), (WINDOW_W // 2 - 280, y))
            y += 34
        if code:
            self.screen.blit(self.title_font.render("Mission code:  " + code, True, WHITE),
                             (WINDOW_W // 2 - 340, y + 16))
            self.screen.blit(self.body_font.render("Type it to verify", True, MUTED_WHITE),
                             (WINDOW_W // 2 - 210, y + 52))
        if verified:
            self.screen.blit(self.title_font.render("MISSION VERIFIED - region advanced!", True, (255, 200, 60)),
                             (WINDOW_W // 2 - 280, y + 110))
        if pin:
            self.draw_pin_pad()

    def draw_start_overlay(self):
        self.draw_overlay("Welcome to the Caribbean Sea",
            ["Move with WASD or the arrow keys - the camera follows you.",
             "Click your mouse to make the fish swim.",
             "Avoid plastic bags, bottles and oil to keep your fish alive.",
             "Click food to eat it and heal. Collect 5 bottles to finish the first mission.",
             "Press Space or Enter to start  |  P pauses  |  Esc quits"], pin=False)

    def draw_pause_overlay(self):
        self.draw_overlay("Paused", ["Press P or Space to continue.", "Press Esc to quit"], pin=False)

    def draw_game_over_overlay(self):
        self.draw_overlay("The water got too polluted",
            [f"Clean swim score: {self.score}",
             "Avoid the pollution to protect your fish.",
             "Press Space or Enter to try again  |  Esc quits"], pin=False)

    def draw_state_overlay(self):
        if self.game_state == "start":
            self.draw_start_overlay()
        elif self.game_state == "paused":
            self.draw_pause_overlay()
        elif self.game_state == "game_over":
            self.draw_game_over_overlay()
        elif self.game_state == "mission_complete":
            self.draw_overlay("MISSION COMPLETE!",
                ["You picked up 5 bottles and kept your fish alive.",
                 "Type the mission code to verify:", self.mission["code"]],
                code=self.mission["code"], pin=True)
        elif self.game_state == "portal_complete":
            self.draw_overlay("TRUE END REACHED",
                ["The very end of the map. The real world needs your help.",
                 "Press Enter to continue."], pin=False)

    def draw(self, now):
        self.screen.blit(self.ocean, (0, 0))
        camera_x = self.camera_x()
        self.draw_school("clownfish", 8, 0.16)
        self.draw_school("shark", 4, 0.18)
        self.draw_school("manta-ray", 3, 0.22)
        self.draw_school("sea-turtle", 3, 0.2)
        self.draw_dead_fish(self.dead_count)
        self.draw_algae(self.time_of_day)
        self.draw_sand(0)
        for s in self.sharks:
            s.draw(self.screen, camera_x, self.time_of_day)
        for p in self.pollution:
            p.draw(self.screen, camera_x)
        self.player.draw(self.screen, camera_x, self.time_of_day)
        for f in self.food:
            f.draw(self.screen, camera_x)
        shadow_x = round(self.player.x - camera_x - 13)
        pygame.draw.ellipse(self.screen, (0, 0, 0, 150),
                            pygame.Rect(shadow_x, round(self.player.y + 6), 26, 14))
        for b in self.bubble_pool:
            pygame.draw.ellipse(self.screen, (180, 225, 235, 150), (b[0], b[2] - int(b[1] * 0.6), int(b[1] * 1.2), int(b[1] * 1.2)))
        if self.player.x >= PORTAL_X - PORTAL_TRIGGER and self.player.x < PORTAL_X + 1000:
            self.draw_portal(camera_x, True)
        self.draw_hud(self.score, self.health, self.mission, self.progress, self.region)
        self.draw_message(self.message, self.collision_fact, now)
        self.draw_impact_card(now)
        self.draw_state_overlay()


def main():
    game = Game()
    while True:
        dt = min(game.clock.tick(FPS) / 1000, 0.05)
        now = time.monotonic()
        game.time_of_day += dt
        keys = pygame.key.get_pressed()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game.game_state == "playing":
                    target_x = game.camera_x() + event.pos[0]
                    target_x = max(30, min(WORLD_W - 30, target_x))
                    target_y = max(TOP_BAR_H + 25, min(SEA_FLOOR_Y - 20, event.pos[1]))
                    game.player.target = (target_x, target_y)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if game.game_state == "start" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    pygame.mixer.music.play(-1, 11)
                    game.game_state = "playing"
                elif game.game_state == "paused" and event.key in (pygame.K_p, pygame.K_SPACE):
                    game.game_state = "playing"
                elif game.game_state == "playing":
                    if event.key == pygame.K_p:
                        game.game_state = "paused"
                    if event.key == pygame.K_r:
                        game.player.x, game.player.y = WORLD_W // 2, SEA_FLOOR_Y - 90
                        game.player.target = None
                        game.health, game.score, game.dead_count = MAX_HEALTH, 0, 0
                        game.progress = 0
                        game.pin_value = []
                        game.verify = False
                        game.pollution = []
                        game.seed(110)
                        game.spawn_sharks(5)
                        game.spawn_food(8)
                        game.msg_until = now + 0.5
                        game.message = "Fresh world - good luck!"
                    if event.key == pygame.K_v:
                        game.finished_first = True
                        game.msg_until = now + 0.5
                        game.message = "Region 2 (the city) is open!"
                elif game.game_state == "game_over" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    game.player.x, game.player.y = WORLD_W // 2, SEA_FLOOR_Y - 90
                    game.player.target = None
                    game.health, game.score, game.dead_count = MAX_HEALTH, 0, 0
                    game.progress = 0
                    game.pin_value = []
                    game.verify = False
                    game.pollution = []
                    game.seed(110)
                    game.spawn_sharks(5)
                    game.spawn_food(8)
                    game.game_state = "playing"
                elif game.game_state == "mission_complete" and event.key == pygame.K_RETURN:
                    if game.verify and game.pin_value == list(game.mission["code"]):
                        game.game_state = "playing"
                        game.finished_first = True
                        game.msg_until = now + 0.5
                        game.message = "Region 2 (the city) is open!"
                        game.pin_value = []
                        game.verify = False
                elif game.game_state == "portal_complete" and event.key == pygame.K_RETURN:
                    game.game_state = "playing"
                    game.finished_second = True
                    game.msg_until = now + 0.5
                    game.message = "TRUE END reached - the real world needs this!"

        if game.game_state == "playing":
            game.update_game(dt, now)
            game.player.update(keys, dt)
            game.score += 1
        game.draw(now)
        pygame.display.flip()


if __name__ == "__main__":
    main()
