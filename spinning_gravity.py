import pygame
import sys
import numpy as np
from engine import Core
from level_editor import load_level, add_platforms

pygame.init()
info = pygame.display.Info()
desktop_size = (info.current_w, info.current_h)

screen = pygame.display.set_mode(desktop_size, pygame.NOFRAME)
pygame.display.set_caption("Cosmic Gravity")
clock = pygame.time.Clock()
FPS = 30

W, H = desktop_size

gravity_magnitude = 5

engine = Core(1, (0, -gravity_magnitude), total_friction=0.85, ultimate_gravity=True)

# --- Level loaded from a string (swap in your own level_editor output) -------
CELL = 40
LEVEL = "11111111111111111111111111111111111111111111111111/10000000000000000000000000000000000000000000000001/10011001100110011100100001110000000000000000000001/10000001000010000000100000010000000000000000000001/10000000000010000000100000000011100000000000000001/10000000000010000000100000000000000000000000000001/10001001000011011001100000111000001110000000000001/10001001000000001000000000001000000000111100000001/10000001000000001000000000001100000000000100000001/10000001000000001000000000011100001110000100000001/10001000000000000000000000110000000000000111110001/10001000000000000000000000100000000000000000000001/10001001000001111000000000100000000000000000011111/10000001000000010000100000100000111111000000000001/10000001000000110000100000000000000000000000000001/10001111000000100001100000000000000000000011000001/10001000000000100001100000011100000010000010000111/10001000000000000000100000010110000010000010000001/10100001110000000000000000000110000010011111000001/10100000000001111000000000011100000010000000000001/10100000000000000000000000110000000010000000000001/10000000000000000001111111000000000010000001000001/10000010000000000000000010000000000000000001000001/10010010000000000000000000000000111110000011011111/10010010000001001110000000000001100000000010000001/10000010000001001011000000000000000000000010000001/10000111000001010000000000000000000000000010000001/10011100000001010000011111011110011001000010111111/10000000000001000000000000000000000001000000000001/10010000000000000000000000011111000001000000000001/10010000000000000000000000000001000001000000000001/10011100000000000000000000000001000000000000001111/10000000001111100011100000000001000000000000001001/10011100001000000000000111000000000000000111001001/10001000001000000000000000000000000000000010000001/10001000000000000000000000000000010000000010000001/10001001111000000000000000000000010000000000000001/10000000001110000000000000000000011111000111000001/10000000000000000000000000000000000000000000000001/11111111111111111111111111111111111111111111111111"
grid = load_level(LEVEL)
add_platforms(grid, engine, cell=CELL)
LEVEL_W = len(grid[0]) * CELL
LEVEL_H = len(grid) * CELL

engine.add_object(position=(600, 200), velocity=(0, 0), size=(30, 30), static=False)
player = engine.add_object(position=(70, 200), velocity=(0, 0), size=(30, 30), static=False)


def render(surface, engine, player, cam_x, cam_y, angle):
    height = surface.get_height()
    pivot_x = surface.get_width() / 2      # camera position on screen
    pivot_y = height / 2
    cos_a = np.cos(angle)
    sin_a = np.sin(angle)

    def to_screen(wx, wy):
        # world -> camera-offset screen (y up -> y down), then rotate about pivot.
        sx = wx - cam_x - pivot_x
        sy = height - (wy - cam_y) - pivot_y
        return (pivot_x + sx * cos_a - sy * sin_a,
                pivot_y + sx * sin_a + sy * cos_a)

    for o in engine.objects:
        hw = o.size[0] / 2
        hh = o.size[1] / 2
        px, py = o.position[0], o.position[1]
        corners = [
            to_screen(px - hw, py - hh),
            to_screen(px + hw, py - hh),
            to_screen(px + hw, py + hh),
            to_screen(px - hw, py + hh),
        ]
        if o is player:
            color = (255, 210, 90)
        elif o.static:
            color = (70, 74, 92)
        else:
            color = (90, 180, 255)
        pygame.draw.polygon(surface, color, corners)


angle = 0

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEMOTION:
            mouse = pygame.mouse.get_pos()

            offset = np.array([mouse[0] - W / 2, mouse[1] - H / 2])
            angle = np.arctan2(offset[0], -offset[1])

            g = 5 * offset / np.linalg.norm(offset)

            engine.gravity = g

            engine.reset_contact()


        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_g:
                angle += 0.1

    pressed = pygame.key.get_pressed()
    if pressed[pygame.K_d]:
        player.add_impulse(np.array([-engine.gravity[1], engine.gravity[0]]) / 3)
    if pressed[pygame.K_a]:
        player.add_impulse(np.array([engine.gravity[1], -engine.gravity[0]]) / 3)
    if pressed[pygame.K_w]:
        contact_requirements = (1 if engine.gravity[0] > gravity_magnitude * 0.7071 else -1 if engine.gravity[0] < -gravity_magnitude * 0.7071 else None, 1 if engine.gravity[1] > gravity_magnitude * 0.7071 else -1 if engine.gravity[1] < -gravity_magnitude * 0.7071 else None)
        if (player.in_contact[0] == contact_requirements[0] or contact_requirements[0] is None) and (player.in_contact[1] == contact_requirements[1] or contact_requirements[1] is None):
            player.add_impulse(engine.gravity * -10)

    engine.update()

    # Camera centres on the player, clamped so it never shows past the level.
    # cam_x = min(max(player.position[0] - W / 2, 0), max(0, LEVEL_W - W))
    # cam_y = min(max(player.position[1] - H / 2, 0), max(0, LEVEL_H - H))

    cam_x = player.position[0] - W / 2
    cam_y = player.position[1] - H / 2


    screen.fill('black')
    render(screen, engine, player, cam_x, cam_y, angle)
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit(0)
