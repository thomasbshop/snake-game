import sys
import random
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

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (30, 30, 30)
GREEN = (0, 200, 0)
RED = (220, 20, 60)
YELLOW = (255, 215, 0)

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


def main():
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 28)
    font_big = pygame.font.SysFont(None, 56)

    def reset_game():
        center = (GRID_COLS // 2, GRID_ROWS // 2)
        snake = [
            center,
            (center[0] - 1, center[1]),
            (center[0] - 2, center[1]),
        ]
        direction = DIRS["RIGHT"]
        food = random_empty_cell(set(snake))
        score = 0
        fps = FPS_START
        return snake, direction, food, score, fps

    snake, direction, food, score, fps = reset_game()
    game_over = False
    paused = False
    wrap_edges = WRAP_EDGES_DEFAULT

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
                    snake, direction, food, score, fps = reset_game()
                    game_over = False
                    paused = False

                # Toggle wrap-around mode
                if event.key == pygame.K_t and not game_over:
                    wrap_edges = not wrap_edges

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
            else:
                # Check collisions with self (excluding tail if it will move)
                if next_head in snake[:-1]:
                    game_over = True
                else:
                    # Eat
                    if next_head == food:
                        step_snake(snake, next_head, grow=True)
                        score += 1
                        # Increase speed every few foods
                        if score % SPEED_INCREMENT_EVERY == 0:
                            fps += SPEED_INCREMENT_BY
                        # New food
                        food = random_empty_cell(set(snake))
                    else:
                        step_snake(snake, next_head, grow=False)

        # Draw
        screen.fill((10, 10, 10))
        draw_grid(screen)
        draw_food(screen, food)
        draw_snake(screen, snake)
        # HUD with mode indicator
        mode_label = "Wrap" if wrap_edges else "Walls"
        hud_text = font.render(f"Score: {score}  Speed: {fps}  Mode: {mode_label}", True, WHITE)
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
