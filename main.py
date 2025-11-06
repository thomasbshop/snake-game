import sys
import os
import math
import random
from array import array
from typing import Optional
import pygame

# --- Config ---
WIDTH, HEIGHT = 600, 600
CELL_SIZE = 20
GRID_COLS = WIDTH // CELL_SIZE
GRID_ROWS = HEIGHT // CELL_SIZE

FPS_START = 12  # base speed
SPEED_INCREMENT_EVERY = 5  # increase speed every N foods eaten
SPEED_INCREMENT_BY = 1

# Gameplay options
WRAP_EDGES_DEFAULT = True  # When True, snake wraps around screen edges
OBSTACLE_COUNT_DEFAULT = 15  # Number of random obstacles to place each game

# High score persistence
HIGHSCORE_FILE = os.path.join(os.path.dirname(__file__), "highscore.txt")

# Audio config (mono 16-bit)
MIXER_FREQ = 44100
MIXER_SIZE = -16  # signed 16-bit
MIXER_CHANNELS = 1  # mono
MIXER_BUFFER = 512

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (30, 30, 30)
GREEN = (0, 200, 0)
RED = (220, 20, 60)
YELLOW = (255, 215, 0)
BLUE = (65, 105, 225)

# Directions as (dx, dy)
DIRS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}
OPPOSITE = {
    DIRS["UP"]: DIRS["DOWN"],
    DIRS["DOWN"]: DIRS["UP"],
    DIRS["LEFT"]: DIRS["RIGHT"],
    DIRS["RIGHT"]: DIRS["LEFT"],
}


def grid_to_px(cell):
    x, y = cell
    return x * CELL_SIZE, y * CELL_SIZE


def random_empty_cell(occupied):
    while True:
        c = (random.randint(0, GRID_COLS - 1), random.randint(0, GRID_ROWS - 1))
        if c not in occupied:
            return c


def draw_grid(surface):
    # Subtle grid lines
    for x in range(0, WIDTH, CELL_SIZE):
        pygame.draw.line(surface, GRAY, (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, CELL_SIZE):
        pygame.draw.line(surface, GRAY, (0, y), (WIDTH, y), 1)


def draw_snake(surface, snake):
    # Head brighter
    for i, (cx, cy) in enumerate(snake):
        rect = pygame.Rect(cx * CELL_SIZE, cy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        color = GREEN if i > 0 else YELLOW
        pygame.draw.rect(surface, color, rect)
        pygame.draw.rect(surface, BLACK, rect, 1)


def draw_food(surface, food):
    fx, fy = food
    rect = pygame.Rect(fx * CELL_SIZE, fy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
    pygame.draw.rect(surface, RED, rect)


def draw_obstacles(surface, obstacles):
    for (ox, oy) in obstacles:
        rect = pygame.Rect(ox * CELL_SIZE, oy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(surface, BLUE, rect)
        pygame.draw.rect(surface, BLACK, rect, 1)


def draw_hud(surface, font, score, fps):
    text = font.render(f"Score: {score}  Speed: {fps}", True, WHITE)
    surface.blit(text, (10, 10))


def show_message(surface, font_big, msg, sub_msg=None):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    surface.blit(overlay, (0, 0))

    text = font_big.render(msg, True, WHITE)
    rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20))
    surface.blit(text, rect)

    if sub_msg:
        font_small = pygame.font.SysFont(None, 28)
        sub = font_small.render(sub_msg, True, WHITE)
        sub_rect = sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20))
        surface.blit(sub, sub_rect)


def step_snake(snake, new_head, grow=False):
    if not grow:
        snake.pop()  # remove tail
    snake.insert(0, new_head)
    return new_head


def is_out_of_bounds(cell):
    x, y = cell
    return x < 0 or y < 0 or x >= GRID_COLS or y >= GRID_ROWS


def compute_next_head(head, direction, wrap_edges):
    x = head[0] + direction[0]
    y = head[1] + direction[1]
    if wrap_edges:
        x %= GRID_COLS
        y %= GRID_ROWS
    return (x, y)


def generate_obstacles(occupied: set, count: int) -> set:
    # Generate a set of obstacle cells not in occupied
    obstacles = set()
    attempts = 0
    max_attempts = count * 20
    while len(obstacles) < count and attempts < max_attempts:
        attempts += 1
        c = (random.randint(0, GRID_COLS - 1), random.randint(0, GRID_ROWS - 1))
        if c not in occupied and c not in obstacles:
            obstacles.add(c)
    return obstacles


def load_highscore(path: str) -> int:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return 0


def save_highscore(path: str, score: int) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(max(0, int(score))))
    except Exception:
        # Non-fatal if we can't save
        pass


def make_tone(freq_hz: float, duration_ms: int, volume: float = 0.4) -> Optional[pygame.mixer.Sound]:
    try:
        sample_rate = MIXER_FREQ
        n_samples = max(1, int(sample_rate * (duration_ms / 1000.0)))
        amp = int(32767 * max(0.0, min(1.0, volume)))
        buf = array('h')
        two_pi_f = 2.0 * math.pi * float(freq_hz)
        for i in range(n_samples):
            t = i / sample_rate
            sample = int(amp * math.sin(two_pi_f * t))
            buf.append(sample)
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


def safe_play(snd: Optional[pygame.mixer.Sound]):
    try:
        if snd is not None:
            snd.play()
    except Exception:
        # Audio failures should not crash the game
        pass


def main():
    # Init audio first for lower latency
    try:
        pygame.mixer.pre_init(MIXER_FREQ, MIXER_SIZE, MIXER_CHANNELS, MIXER_BUFFER)
    except Exception:
        pass
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 28)
    font_big = pygame.font.SysFont(None, 56)

    # Prepare sounds (no external assets; synthesized tones)
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(MIXER_FREQ, MIXER_SIZE, MIXER_CHANNELS, MIXER_BUFFER)
    except Exception:
        pass

    eat_sound = make_tone(880, 90, 0.35)
    game_over_sound = make_tone(220, 280, 0.4)
    toggle_sound = make_tone(660, 80, 0.3)

    def reset_game():
        center = (GRID_COLS // 2, GRID_ROWS // 2)
        snake = [
            center,
            (center[0] - 1, center[1]),
            (center[0] - 2, center[1]),
        ]
        direction = DIRS["RIGHT"]
        # Place obstacles avoiding the initial snake
        obstacles = generate_obstacles(set(snake), OBSTACLE_COUNT_DEFAULT)
        # Place food avoiding snake and obstacles
        food = random_empty_cell(set(snake) | obstacles)
        score = 0
        fps = FPS_START
        return snake, direction, food, score, fps, obstacles

    snake, direction, food, score, fps, obstacles = reset_game()
    game_over = False
    paused = False
    wrap_edges = WRAP_EDGES_DEFAULT
    best_score = load_highscore(HIGHSCORE_FILE)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    new_dir = DIRS["UP"]
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    new_dir = DIRS["DOWN"]
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    new_dir = DIRS["LEFT"]
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    new_dir = DIRS["RIGHT"]
                else:
                    new_dir = None

                if event.key == pygame.K_p and not game_over:
                    paused = not paused

                if event.key == pygame.K_r and game_over:
                    snake, direction, food, score, fps, obstacles = reset_game()
                    game_over = False
                    paused = False

                # Toggle wrap-around mode
                if event.key == pygame.K_t and not game_over:
                    wrap_edges = not wrap_edges
                    safe_play(toggle_sound)

                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit(0)

                # Prevent reversing directly into itself
                if new_dir and not game_over and not paused:
                    if len(snake) < 2 or new_dir != OPPOSITE.get(direction):
                        direction = new_dir

        if not game_over and not paused:
            # Move
            next_head = compute_next_head(snake[0], direction, wrap_edges)

            # Check collisions with walls
            if (not wrap_edges) and is_out_of_bounds(next_head):
                game_over = True
                safe_play(game_over_sound)
                if score > best_score:
                    best_score = score
                    save_highscore(HIGHSCORE_FILE, best_score)
            else:
                # Check collisions with self (excluding tail if it will move)
                if next_head in snake[:-1]:
                    game_over = True
                    safe_play(game_over_sound)
                    if score > best_score:
                        best_score = score
                        save_highscore(HIGHSCORE_FILE, best_score)
                # Check collisions with obstacles
                elif next_head in obstacles:
                    game_over = True
                    safe_play(game_over_sound)
                    if score > best_score:
                        best_score = score
                        save_highscore(HIGHSCORE_FILE, best_score)
                else:
                    # Eat
                    if next_head == food:
                        step_snake(snake, next_head, grow=True)
                        score += 1
                        if score > best_score:
                            best_score = score
                            # Save opportunistically
                            save_highscore(HIGHSCORE_FILE, best_score)
                        safe_play(eat_sound)
                        # Increase speed every few foods
                        if score % SPEED_INCREMENT_EVERY == 0:
                            fps += SPEED_INCREMENT_BY
                        # New food
                        food = random_empty_cell(set(snake) | obstacles)
                    else:
                        step_snake(snake, next_head, grow=False)

        # Draw
        screen.fill((10, 10, 10))
        draw_grid(screen)
        draw_obstacles(screen, obstacles)
        draw_food(screen, food)
        draw_snake(screen, snake)
        # HUD with mode indicator
        mode_label = "Wrap" if wrap_edges else "Walls"
        hud_text = font.render(
            f"Score: {score}  Best: {best_score}  Obst: {len(obstacles)}  Speed: {fps}  Mode: {mode_label}",
            True,
            WHITE,
        )
        screen.blit(hud_text, (10, 10))

        if paused and not game_over:
            show_message(screen, font_big, "Paused", "Press P to resume")
        if game_over:
            show_message(
                screen,
                font_big,
                "Game Over",
                "Press R to restart • Esc to quit",
            )

        pygame.display.flip()
        clock.tick(fps)


if __name__ == "__main__":
    main()
