"""A small, asset-free Pygame prototype for Deepclean Blue.

Run this file with Python. Use the arrow keys or WASD to swim.
"""

import math
import random
import time
import pygame
from pathlib import Path


BASE = Path(__file__).resolve().parent
ASSETS = BASE / "Assets"
SONG_PATH = ASSETS / "poison_blooms.mp3"

# These constants keep the window size and game speeds easy to adjust.
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
TOP_BAR_HEIGHT = 82
WORLD_WIDTH = 3840
WORLD_HEIGHT = 2160
SEA_FLOOR_Y = WORLD_HEIGHT - 80
PLAYER_SPEED = 260  # Pixels per second.
PLAYER_SIZE = (46, 28)
MAX_HEALTH = 3

# The colours are named so the drawing code is easier to read.
DEEP_BLUE = (5, 39, 72)
WATER_BLUE = (8, 77, 116)
LIGHT_BLUE = (56, 154, 183)
SAND = (190, 157, 99)
WHITE = (239, 249, 246)
MUTED_WHITE = (183, 213, 219)
CORAL = (233, 117, 103)
FISH_YELLOW = (255, 197, 91)
PLASTIC_PALE = (210, 236, 224)
OIL_DARK = (31, 39, 54)

POLLUTION_KINDS = ("bag", "bottle", "oil")
OCEAN_FACTS = {
    "bag": "Plastic bags can entangle marine animals or be mistaken for food.",
    "bottle": "Plastic can break into tiny pieces that are hard to remove from water.",
    "oil": "Oil can coat animals and harm the habitats they depend on.",
}


class Pollution:
    """One simple piece of pollution drawn with Pygame shapes."""

    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind
        self.animation_phase = random.uniform(0, math.tau)

        # Each shape gets a matching rectangle for basic collision detection.
        if kind == "oil":
            self.rect = pygame.Rect(x - 34, y - 16, 68, 32)
        elif kind == "bottle":
            self.rect = pygame.Rect(x - 12, y - 22, 24, 44)
        else:
            self.rect = pygame.Rect(x - 19, y - 17, 38, 34)

    def draw(self, surface, camera_x, camera_y, animation_time):
        """Draw this hazard with a small motion appropriate to its kind."""
        screen_x = round(self.x - camera_x)
        bob = round(math.sin(animation_time * 2 + self.animation_phase) * 3)
        screen_y = round(self.y + bob - camera_y)
        screen_rect = self.rect.move(-round(camera_x), bob - round(camera_y))

        if self.kind == "oil":
            pygame.draw.ellipse(surface, OIL_DARK, screen_rect)
            pygame.draw.ellipse(
                surface, (62, 83, 99), screen_rect.inflate(-22, -12), 2
            )
            shimmer_radius = 3 + round(
                (math.sin(animation_time * 5 + self.animation_phase) + 1)
            )
            pygame.draw.circle(
                surface,
                (81, 103, 116),
                (screen_x - 12, screen_y - 2),
                shimmer_radius,
            )
        elif self.kind == "bottle":
            bottle_body = pygame.Rect(screen_x - 9, screen_y - 15, 18, 30)
            bottle_neck = pygame.Rect(screen_x - 5, screen_y - 21, 10, 8)
            pygame.draw.rect(surface, PLASTIC_PALE, bottle_body, border_radius=5)
            pygame.draw.rect(surface, PLASTIC_PALE, bottle_neck, border_radius=2)
            pygame.draw.rect(
                surface, (117, 187, 176), bottle_body, 2, border_radius=5
            )
            pygame.draw.line(
                surface, (117, 187, 176),
                (screen_x - 6, screen_y), (screen_x + 6, screen_y), 2
            )
        else:
            flutter = round(
                math.sin(animation_time * 7 + self.animation_phase) * 3
            )
            bag_points = [
                (screen_x - 17, screen_y - 11),
                (screen_x - 7, screen_y - 17 + flutter),
                (screen_x, screen_y - 10),
                (screen_x + 9, screen_y - 16 - flutter),
                (screen_x + 17, screen_y - 7),
                (screen_x + 12, screen_y + 15),
                (screen_x - 11, screen_y + 13),
            ]
            pygame.draw.polygon(surface, PLASTIC_PALE, bag_points)
            pygame.draw.line(
                surface, (117, 187, 176),
                (screen_x - 8, screen_y - 12), (screen_x - 4, screen_y - 5), 2
            )
            pygame.draw.line(
                surface, (117, 187, 176),
                (screen_x + 8, screen_y - 11), (screen_x + 4, screen_y - 5), 2
            )


def make_pollution(x, y, kind):
    """Create one hazard at a valid position in the larger ocean."""
    x = max(50, min(WORLD_WIDTH - 50, x))
    y = max(TOP_BAR_HEIGHT + 45, min(SEA_FLOOR_Y - 35, y))
    return Pollution(x, y, kind)


def create_pollution_away_from(player_x, player_y, kind):
    """Choose a safe respawn spot so a hazard cannot hit the fish immediately."""
    for _ in range(100):
        x = random.randint(60, WORLD_WIDTH - 60)
        y = random.randint(TOP_BAR_HEIGHT + 50, SEA_FLOOR_Y - 45)
        if math.hypot(x - player_x, y - player_y) >= 220:
            return make_pollution(x, y, kind)

    # This should be unreachable in a world much larger than the safe radius.
    raise RuntimeError("Could not find a safe place to place a pollution hazard.")


def create_starting_pollution(player_x, player_y):
    """Scatter hazards through the sea, not just in the starting view."""
    hazards = []
    while len(hazards) < 80:
        kind = random.choice(POLLUTION_KINDS)
        hazards.append(create_pollution_away_from(player_x, player_y, kind))
    return hazards


def get_camera_offset(player_x, player_y):
    """Keep the fish near the center while clamping the view to the world."""
    camera_x = max(0, min(WORLD_WIDTH - WINDOW_WIDTH, player_x - WINDOW_WIDTH / 2))
    play_area_center_y = (TOP_BAR_HEIGHT + WINDOW_HEIGHT) / 2
    camera_y = max(
        0,
        min(WORLD_HEIGHT - WINDOW_HEIGHT, player_y - play_area_center_y),
    )
    return camera_x, camera_y


def draw_fish(surface, x, y, facing, animation_time):
    """Draw the player fish with a gently wagging tail."""
    tail_wag = round(math.sin(animation_time * 10) * 5)
    tail = [
        (x - facing * 19, y),
        (x - facing * 34, y - 11 + tail_wag),
        (x - facing * 34, y + 11 - tail_wag),
    ]
    pygame.draw.polygon(surface, CORAL, tail)

    # A fin and oval body give the player a recognizable fish silhouette.
    fin = [(x - 3, y - 7), (x + 5, y - 17), (x + 11, y - 6)]
    pygame.draw.polygon(surface, CORAL, fin)
    body = pygame.Rect(x - 22, y - 13, 44, 26)
    pygame.draw.ellipse(surface, FISH_YELLOW, body)

    # Put the eye at the front of the fish based on its facing direction.
    eye_x = x + facing * 13
    pygame.draw.circle(surface, WHITE, (eye_x, y - 3), 4)
    pygame.draw.circle(surface, DEEP_BLUE, (eye_x + facing, y - 3), 2)


def draw_seabed(surface, camera_x, camera_y):
    """Draw the distant sea floor only when it enters the camera view."""
    floor_screen_y = round(SEA_FLOOR_Y - camera_y)
    if floor_screen_y >= WINDOW_HEIGHT:
        return

    floor_screen_y = max(0, floor_screen_y)
    pygame.draw.rect(
        surface,
        SAND,
        (0, floor_screen_y, WINDOW_WIDTH, WINDOW_HEIGHT - floor_screen_y),
    )
    pygame.draw.line(
        surface,
        (224, 192, 132),
        (0, floor_screen_y),
        (WINDOW_WIDTH, floor_screen_y),
        3,
    )

    # Draw sea plants across the visible section of the much wider world.
    first_plant_x = int(camera_x // 190) * 190
    for world_x in range(first_plant_x, int(camera_x) + WINDOW_WIDTH + 190, 190):
        screen_x = round(world_x - camera_x)
        pygame.draw.line(
            surface, (39, 131, 111),
            (screen_x, floor_screen_y), (screen_x - 8, floor_screen_y - 34), 5
        )
        pygame.draw.line(
            surface, (39, 131, 111),
            (screen_x - 8, floor_screen_y - 34),
            (screen_x + 2, floor_screen_y - 58), 5
        )
        pygame.draw.line(
            surface, (39, 131, 111),
            (screen_x - 8, floor_screen_y - 34),
            (screen_x - 22, floor_screen_y - 48), 5
        )


def draw_ocean(surface, camera_y):
    """Draw water waves anchored to the larger world behind the action."""
    surface.fill(WATER_BLUE)
    first_wave_y = int(camera_y // 145) * 145
    for world_y in range(first_wave_y, int(camera_y) + WINDOW_HEIGHT + 145, 145):
        screen_y = round(world_y - camera_y)
        pygame.draw.line(
            surface, (15, 104, 139), (0, screen_y), (WINDOW_WIDTH, screen_y), 1
        )


def draw_centered_text(surface, font, text, color, center, shadow=True):
    """Render a line of centered text, with a subtle shadow for contrast."""
    image = font.render(text, True, color)
    text_rect = image.get_rect(center=center)
    if shadow:
        shadow_image = font.render(text, True, DEEP_BLUE)
        surface.blit(shadow_image, text_rect.move(2, 2))
    surface.blit(image, text_rect)


def draw_hud(surface, font, score, health):
    """Show the current survival score and remaining health."""
    pygame.draw.rect(surface, DEEP_BLUE, (0, 0, WINDOW_WIDTH, TOP_BAR_HEIGHT))
    surface.blit(font.render("DEEP CLEAN BLUE", True, WHITE), (22, 15))
    surface.blit(
        font.render("Caribbean Sea  |  Follow camera", True, MUTED_WHITE),
        (22, 46),
    )
    surface.blit(font.render(f"Clean swim: {score}", True, WHITE), (650, 16))
    surface.blit(font.render("Health", True, MUTED_WHITE), (650, 47))

    # Filled blocks make health visible even if the player misses the number.
    for index in range(MAX_HEALTH):
        color = CORAL if index < health else (72, 93, 107)
        pygame.draw.rect(
            surface, color, (718 + index * 29, 49, 21, 15), border_radius=4
        )


def draw_overlay(surface, title_font, body_font, title, lines):
    """Draw a readable panel for the start, pause, or game-over screen."""
    panel = pygame.Surface((650, 250), pygame.SRCALPHA)
    panel.fill((3, 25, 48, 225))
    panel_rect = panel.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
    surface.blit(panel, panel_rect)
    pygame.draw.rect(surface, (108, 188, 190), panel_rect, 2, border_radius=12)

    draw_centered_text(
        surface, title_font, title, WHITE, (WINDOW_WIDTH // 2, panel_rect.y + 54)
    )
    for line_index, line in enumerate(lines):
        draw_centered_text(
            surface,
            body_font,
            line,
            MUTED_WHITE,
            (WINDOW_WIDTH // 2, panel_rect.y + 116 + line_index * 34),
            shadow=False,
        )


def main():
    """Run the game loop: read input, update the game, and draw each frame."""
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Deepclean Blue - Pygame Prototype")
    clock = pygame.time.Clock()

    title_font = pygame.font.Font(None, 52)
    body_font = pygame.font.Font(None, 27)
    hud_font = pygame.font.Font(None, 27)

    # World coordinates are larger than the window so there is room to explore.
    player_x = WORLD_WIDTH // 2
    player_y = WORLD_HEIGHT // 2
    facing = 1
    health = MAX_HEALTH
    score = 0
    pollution = create_starting_pollution(player_x, player_y)
    game_state = "start"
    collision_message = ""
    collision_fact = ""
    message_until = 0.0
    last_score_time = time.monotonic()
    running = True

    # Prepare the soundtrack at startup, but wait to play it until the player starts.
    pygame.mixer.init()
    pygame.mixer.music.load(str(SONG_PATH))
    pygame.mixer.music.set_volume(0.25)

    while running:
        # Limit the game to a steady frame rate and use seconds for movement.
        delta_time = min(clock.tick(60) / 1000, 0.05)
        now = time.monotonic()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif game_state == "start" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    # Start directly at the estimated chorus instead of the intro.
                    pygame.mixer.music.play(
                        loops = -1, start = 11
                    )
                    game_state = "playing"
                    last_score_time = now
                elif game_state == "paused" and event.key in (pygame.K_p, pygame.K_SPACE):
                    game_state = "playing"
                    last_score_time = now
                elif game_state == "playing" and event.key == pygame.K_p:
                    game_state = "paused"
                elif game_state == "game_over" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    # Reset the prototype so it can be played again immediately.
                    player_x = WORLD_WIDTH // 2
                    player_y = WORLD_HEIGHT // 2
                    facing = 1
                    health = MAX_HEALTH
                    score = 0
                    pollution = create_starting_pollution(player_x, player_y)
                    collision_message = ""
                    collision_fact = ""
                    game_state = "playing"
                    last_score_time = now

        if game_state == "playing":
            keys = pygame.key.get_pressed()
            move_x = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
                keys[pygame.K_LEFT] or keys[pygame.K_a]
            )
            move_y = int(keys[pygame.K_DOWN] or keys[pygame.K_s]) - int(
                keys[pygame.K_UP] or keys[pygame.K_w]
            )

            # Normalizing diagonal input prevents faster diagonal swimming.
            if move_x or move_y:
                movement_length = math.hypot(move_x, move_y)
                player_x += (move_x / movement_length) * PLAYER_SPEED * delta_time
                player_y += (move_y / movement_length) * PLAYER_SPEED * delta_time
                if move_x:
                    facing = 1 if move_x > 0 else -1

            # Keep the fish inside the much larger playable water area.
            player_x = max(30, min(WORLD_WIDTH - 30, player_x))
            player_y = max(TOP_BAR_HEIGHT + 25, min(SEA_FLOOR_Y - 20, player_y))

            # One point is earned for every full second spent avoiding hazards.
            while now - last_score_time >= 1:
                score += 1
                last_score_time += 1

            # A fish-sized rectangle gives us a simple, easy-to-understand hitbox.
            player_rect = pygame.Rect(0, 0, *PLAYER_SIZE)
            player_rect.center = (round(player_x), round(player_y))
            for hazard in pollution:
                if player_rect.colliderect(hazard.rect):
                    health -= 1
                    collision_message = f"You hit a {hazard.kind} pollution hazard!"
                    collision_fact = OCEAN_FACTS[hazard.kind]
                    message_until = now + 3.5

                    # Respawn the hazard away from the fish to prevent repeat hits.
                    pollution.remove(hazard)
                    pollution.append(
                        create_pollution_away_from(player_x, player_y, hazard.kind)
                    )
                    if health <= 0:
                        game_state = "game_over"
                    break

        # The camera follows the fish but cannot scroll past the world edges.
        camera_x, camera_y = get_camera_offset(player_x, player_y)

        # Draw the visible part of the world using camera-adjusted positions.
        draw_ocean(screen, camera_y)
        draw_seabed(screen, camera_x, camera_y)

        for hazard in pollution:
            hazard.draw(screen, camera_x, camera_y, now)
        screen_player_x = round(player_x - camera_x)
        screen_player_y = round(player_y - camera_y)
        draw_fish(screen, screen_player_x, screen_player_y, facing, now)
        draw_hud(screen, hud_font, score, health)

        if collision_message and now < message_until and game_state != "game_over":
            draw_centered_text(
                screen, body_font, collision_message, WHITE,
                (WINDOW_WIDTH // 2, TOP_BAR_HEIGHT + 28)
            )
            draw_centered_text(
                screen, body_font, collision_fact, MUTED_WHITE,
                (WINDOW_WIDTH // 2, TOP_BAR_HEIGHT + 54), shadow=False
            )

        if game_state == "start":
            draw_overlay(
                screen,
                title_font,
                body_font,
                "Welcome to the Caribbean Sea",
                [
                    "Move with WASD or the arrow keys; the camera follows you.",
                    "Avoid plastic, oil spills, and biodegradable waste to protect your health.",
                    "Explore a wide ocean and survive to build your score.",
                    "Press Space or Enter Key to start  |  P pauses  |  Esc quits",
                ],
            )
        elif game_state == "paused":
            draw_overlay(
                screen,
                title_font,
                body_font,
                "Paused",
                ["Press P or Space to continue.", "Press Esc to quit."],
            )
        elif game_state == "game_over":
            draw_overlay(
                screen,
                title_font,
                body_font,
                "The water got too polluted",
                [
                    f"Clean swim score: {score}",
                    collision_fact or "Avoid the pollution to protect your fish.",
                    "Press Space or Enter Key to try again  |  Esc quits",
                ],
            )

        pygame.display.flip()

    pygame.mixer.music.stop()
    pygame.mixer.quit()
    pygame.quit()


if __name__ == "__main__":
    main()
