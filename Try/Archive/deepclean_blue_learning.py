import pygame as pg

import time
import random as r
import math
from pathlib import Path

# Game constants or settings.
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 650
FPS = 60
PLAYER_SPEED = 260
MAX_HEALTH = 3

WATER_COLOR = (5, 39, 72)
WAVE_COLOR = (20, 91, 128)
SAND_COLOR = (190, 157, 99)

FISH_BODY_COLOR = (255, 197, 91)
FISH_TAIL_COLOR = (233, 117, 103)
FISH_EYE_COLOR = (5, 39, 72)

SONG_PATH = Path(__file__).with_name("poison_blooms.mp3")

def draw_player_fish(surface, x, y):
    tail_points = [
        (x - 18, y),
        (x - 30, y - 9),
        (x - 30, y + 9),
    ]
    pg.draw.polygon(surface, FISH_TAIL_COLOR, tail_points)

    body = pg.Rect(x - 20, y - 12, 40, 24)
    pg.draw.ellipse(surface, FISH_BODY_COLOR, body)

    pg.draw.circle(surface, FISH_EYE_COLOR, (x + 11, y - 3), 3)

def main():
    pg.init()
    screen = pg.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pg.RESIZABLE)
    pg.display.set_caption("DeepClean Blue")
    clock = pg.time.Clock()
    running = True

    while running:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False

        screen_width, screen_height = screen.get_size()
        sea_floor_y = int(screen_height * 0.88)

        screen.fill(WATER_COLOR)

        for wave_y in range(100, sea_floor_y, 100):
            pg.draw.line(
                screen,
                WAVE_COLOR,
                (0, wave_y),
                (screen_width, wave_y),
                2,
            )

        pg.draw.rect(
            screen,
            SAND_COLOR,
            (0, sea_floor_y, screen_width, screen_height - sea_floor_y),
        )

        fish_x = screen_width // 2
        fish_y = sea_floor_y - 50
        draw_player_fish(screen, fish_x, fish_y)

        # Update game state here (e.g., player movement, collision detection).

        pg.display.flip()  # Update the full display surface to the screen.
        clock.tick(FPS)  # Maintain the target FPS.
    pg.quit()

if __name__ == "__main__":
    main()