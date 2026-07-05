import pygame
import sys

# --- Configuration (edit these) ---------------------------------------------
GRID_W, GRID_H = 50, 40      # level size in cells (may exceed the screen)
CELL = 32                    # pixel size of one cell
WINDOW_W, WINDOW_H = 832, 640  # editor window size in pixels
SCROLL_STEP = 1              # cells moved per key press

# --- Colors -----------------------------------------------------------------
BG = (24, 24, 28)
EMPTY = (40, 40, 48)
WALL = (200, 200, 210)
GRID_LINE = (55, 55, 62)

# --- Level state ------------------------------------------------------------
# grid[row][col]: 1 = wall, 0 = empty. Row 0 is the BOTTOM (origin bottom-left).
grid = [[0] * GRID_W for _ in range(GRID_H)]


def fill_border():
    """Put walls around the whole level (indices 0 and -1 on each axis)."""
    for x in range(GRID_W):
        grid[0][x] = 1
        grid[GRID_H - 1][x] = 1
    for y in range(GRID_H):
        grid[y][0] = 1
        grid[y][GRID_W - 1] = 1


def level_string():
    """The whole level on one line, rows joined by '/'  ->  '111/101/111'."""
    return "/".join("".join(str(c) for c in row) for row in grid)


def print_level():
    print(level_string())


def load_level(text):
    """Parse a one-line level string (as produced by level_string) back into a
    grid[row][col] of ints. Row 0 is the bottom, matching the editor's origin.
    Not used by the editor itself -- provided for import from other files."""
    return [[int(c) for c in row] for row in text.split("/")]


def add_platforms(grid, engine, cell=CELL, restitution_coefficient=0.1, friction_coefficient=1):
    """Add the walls of a grid (from load_level) to a physics Core as static
    blocks. Consecutive horizontal walls in a row are merged into one platform
    to keep the object count down. Origin is bottom-left, matching the editor.
    Not used by the editor itself -- provided for import from other files."""
    for row in range(len(grid)):
        col = 0
        width = len(grid[row])
        while col < width:
            if grid[row][col]:
                start = col
                while col < width and grid[row][col]:
                    col += 1
                run = col - start
                engine.add_object(
                    position=((start + run / 2) * cell, (row + 0.5) * cell),
                    size=(run * cell, cell),
                    restitution_coefficient=restitution_coefficient,
                    friction_coefficient=friction_coefficient,
                    static=True,
                )
            else:
                col += 1


# --- Editor runtime (only when this file is run directly, not on import) -----
if __name__ == "__main__":
    fill_border()
    print_level()

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("Level Editor  -  WASD/arrows: move   L-click: add   R-click: remove")
    clock = pygame.time.Clock()
    pygame.key.set_repeat(180, 40)  # let held movement keys repeat

    view_cols = WINDOW_W // CELL
    view_rows = WINDOW_H // CELL
    cam_x, cam_y = 0, 0
    max_cam_x = max(0, GRID_W - view_cols)
    max_cam_y = max(0, GRID_H - view_rows)

    def clamp_camera():
        global cam_x, cam_y
        cam_x = max(0, min(cam_x, max_cam_x))
        cam_y = max(0, min(cam_y, max_cam_y))

    def cell_at_pixel(px, py):
        """Screen pixel -> (col, row) in grid coords, or None if off-grid.
        Screen y grows downward but the grid's y grows upward, so flip it."""
        col = cam_x + px // CELL
        row = cam_y + (WINDOW_H - 1 - py) // CELL
        if 0 <= col < GRID_W and 0 <= row < GRID_H:
            return col, row
        return None

    def paint(px, py, value):
        """Set the cell under the cursor to value; print only if it changed."""
        cell = cell_at_pixel(px, py)
        if cell is None:
            return
        col, row = cell
        if grid[row][col] != value:
            grid[row][col] = value
            print_level()

    paint_value = None  # 1 while L-held, 0 while R-held, None otherwise

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_a, pygame.K_LEFT):
                    cam_x -= SCROLL_STEP
                elif event.key in (pygame.K_d, pygame.K_RIGHT):
                    cam_x += SCROLL_STEP
                elif event.key in (pygame.K_w, pygame.K_UP):
                    cam_y += SCROLL_STEP   # up = toward higher rows (y grows up)
                elif event.key in (pygame.K_s, pygame.K_DOWN):
                    cam_y -= SCROLL_STEP
                clamp_camera()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    paint_value = 1
                elif event.button == 3:
                    paint_value = 0
                if paint_value is not None:
                    paint(event.pos[0], event.pos[1], paint_value)

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button in (1, 3):
                    paint_value = None

            elif event.type == pygame.MOUSEMOTION:
                if paint_value is not None:  # drag to keep painting
                    paint(event.pos[0], event.pos[1], paint_value)

        # --- Draw the visible part of the grid ---
        screen.fill(BG)
        for sy in range(view_rows + 1):
            for sx in range(view_cols + 1):
                col = cam_x + sx
                row = cam_y + sy       # sy = 0 is the bottom visible row
                if col >= GRID_W or row >= GRID_H:
                    continue
                # Flip vertically: higher rows are drawn higher on screen.
                px = sx * CELL
                py = WINDOW_H - (sy + 1) * CELL
                rect = pygame.Rect(px, py, CELL, CELL)
                pygame.draw.rect(screen, WALL if grid[row][col] else EMPTY, rect)
                pygame.draw.rect(screen, GRID_LINE, rect, 1)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit(0)
