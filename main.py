import pygame
import sys
from engine import Core
import numpy as np

pygame.init()
info = pygame.display.Info()
desktop_size = (info.current_w, info.current_h)

screen = pygame.display.set_mode(desktop_size, pygame.NOFRAME)
pygame.display.set_caption("Physics Engine")
clock = pygame.time.Clock()
FPS = 30

W, H = desktop_size

engine = Core(1, (0, -5), total_friction=0.9)




# --- Platformer level geometry (all static). Pixels, (0,0) bottom-left. ---
wall = 40
plat = 30   # platform thickness
def platform(cx, cy, w, h=plat):
    engine.add_object(position=(cx, cy), size=(w, h), friction_coefficient=1, restitution_coefficient=0.1, static=True)
# Ground and side walls (the outer box).
platform(W / 2, wall / 2, W, wall)           # floor
platform(wall / 2, H / 2, wall, H)           # left wall
platform(W - wall / 2, H / 2, wall, H)       # right wall
# A couple of ground-level steps rising from the left.
platform(W * 0.14, wall + 40,  220, 80)      # low step
platform(W * 0.26, wall + 110, 200, 80)      # higher step
# Staggered floating platforms climbing left-to-right.
platform(W * 0.42, H * 0.38, 240)
platform(W * 0.60, H * 0.52, 200)
platform(W * 0.44, H * 0.62, 180)
platform(W * 0.68, H * 0.72, 260)
# A high ledge on the right, reachable from the top platform.
platform(W * 0.86, H * 0.60, 200, 40)
# A small floating block near the middle as a hop stone.
platform(W * 0.52, H * 0.30, 90)

engine.add_object(position=(600, 200), velocity=(0, 0), size=(30, 30), static=False)

player = engine.add_object(position=(70, 200), velocity=(0, 0), size=(30, 30), static=False)

running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_g:
                engine.gravity = engine.gravity @ np.array([[0.7071, -0.7071], [0.7071, 0.7071]])

    pressed = pygame.key.get_pressed()
    if pressed[pygame.K_d]:
        player.add_impulse(np.array([3, 0]))
    if pressed[pygame.K_a]:
        player.add_impulse(np.array([-3, 0]))
    if pressed[pygame.K_w]:
        contact_requirements = (1 if engine.gravity[0] > 0 else -1 if engine.gravity[0] < 0 else None, 1 if engine.gravity[1] > 0 else -1 if engine.gravity[1] < 0 else None)
        if (player.in_contact[0] == contact_requirements[0] or contact_requirements[0] is None) or (player.in_contact[1] == contact_requirements[1] or contact_requirements[1] is None):
            player.add_impulse(engine.gravity * -8)
    if pressed[pygame.K_s]:
        player.add_impulse(np.array([0, -3]))

    engine.update()

    screen.fill('black')

    engine.render(screen)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit(0)
