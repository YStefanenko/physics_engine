import pygame
import numpy as np


class Object:
    def __init__(self, position, velocity, size, mass, restitution_coefficient, friction_coefficient, static):
        self.position = np.array(position, dtype=float)
        self.velocity = np.array(velocity, dtype=float)
        self.size = np.array(size, dtype=float)
        self.mass = mass
        self.restitution_coefficient = restitution_coefficient
        self.friction_coefficient = friction_coefficient
        self.static = static

        self.in_contact = [0, 0]

    def move(self, index, objects, positions, sizes, maximum_step):
        if not np.any(self.velocity):
            return

        reach = self.size + np.abs(self.velocity) * 2
        boundaries = (sizes + reach) / 2
        distances = np.abs(positions - self.position)
        candidates = np.where((distances[:, 0] < boundaries[:, 0]) & (distances[:, 1] < boundaries[:, 1]))[0]
        candidates = candidates[candidates != index]

        number_of_steps = int(np.max(np.abs(self.velocity)) / maximum_step) + 1
        step = self.velocity / number_of_steps

        for axis in range(2):
            for _ in range(number_of_steps):
                self.position[axis] += step[axis]

                boundaries = (sizes[candidates] + self.size) / 2
                distances = np.abs(positions[candidates] - self.position)
                collisions = np.where((distances[:, 0] < boundaries[:, 0]) & (distances[:, 1] < boundaries[:, 1]))[0]

                if collisions.size:
                    self.in_contact[1 - axis] = 1

                    position_before_retreat = self.position.copy()
                    while collisions.size:
                        # Detect collision
                        last_collisions = collisions
                        self.position[axis] -= step[axis] / 10

                        boundaries = (sizes[candidates] + self.size) / 2
                        distances = np.abs(positions[candidates] - self.position)
                        collisions = np.where((distances[:, 0] < boundaries[:, 0]) & (distances[:, 1] < boundaries[:, 1]))[0]

                    collided_objects = [objects[candidates[c]] for c in last_collisions]

                    for o in collided_objects:
                        # Handle collision
                        delta = position_before_retreat - o.position
                        boundary = (self.size + o.size) / 2
                        overlap = boundary - np.abs(delta)

                        axis = 0 if overlap[0] < overlap[1] else 1
                        direction = 1.0 if delta[axis] >= 0 else -1.0

                        if o.static:
                            self.velocity[axis] *= -o.restitution_coefficient
                            self.velocity[1 - axis] *= o.friction_coefficient

                        else:
                            # m1u1 + m2u2 = m1v1 + m2v2
                            # ... = m1v1 + m2(v1 + r)
                            # ... = v1(m1 + m2) + m2r
                            # v1 = (m1u1 + m2u2 - m2r) / (m1 + m2)
                            # v2 = (m1u1 + m2u2 + m1r) / (m1 + m2)

                            momentum = self.velocity[axis] * self.mass + o.velocity[axis] * o.mass
                            total_mass = self.mass + o.mass
                            speed_of_approach = o.velocity[axis] - self.velocity[axis]
                            speed_of_restitution = -speed_of_approach * (self.restitution_coefficient + o.restitution_coefficient) / 2

                            self.velocity[axis] = (momentum - speed_of_restitution * o.mass) / total_mass
                            o.velocity[axis] = (momentum + speed_of_restitution * self.mass) / total_mass

                            self.velocity[1 - axis] *= o.friction_coefficient
                            o.velocity[1 - axis] *= self.friction_coefficient

                    break

                else:
                    self.in_contact[1 - axis] = 0

        positions[index] = self.position

        return

    def add_impulse(self, impulse):
        self.velocity = self.velocity + impulse / self.mass
        self.velocity = np.clip(self.velocity, np.array([-20, -100]), np.array([20, 100]))


class Core:
    def __init__(self, minimum_size=1, gravity=(0, 0)):
        self.objects = []

        self.positions = np.empty((0, 2))
        self.sizes = np.empty((0, 2))

        self.gravity = np.array(gravity, dtype=float)
        self.minimum_size = minimum_size

    def handle_collision(self, a, b):
        delta = a.position - b.position
        boundary = (a.size + b.size) / 2
        overlap = boundary - np.abs(delta)

        # Not actually overlapping.
        if overlap[0] <= 0 or overlap[1] <= 0:
            return

        axis = 0 if overlap[0] < overlap[1] else 1
        direction = 1.0 if delta[axis] >= 0 else -1.0

        # Push `a` out of the overlap along the minimum-penetration axis.
        a.position[axis] += direction * overlap[axis]

        if b.static:
            a.velocity[axis] *= b.restitution_coefficient

        else:
            # m1u1 + m2u2 = m1v1 + m2v2
            # ... = m1v1 + m2(v1 + r)
            # ... = v1(m1 + m2) + m2r
            # v1 = (m1u1 + m2u2 - m2r) / (m1 + m2)
            # v2 = (m1u1 + m2u2 + m1r) / (m1 + m2)

            momentum = a.velocity[axis] * a.mass + b.velocity[axis] * b.mass
            total_mass = a.mass + b.mass
            speed_of_approach = b.velocity[axis] - a.velocity[axis]
            speed_of_restitution = -speed_of_approach * (a.restitution_coefficient + b.restitution_coefficient) / 2

            a.velocity[axis] = (momentum - speed_of_restitution * b.mass) / total_mass
            b.velocity[axis] = (momentum + speed_of_restitution * a.mass) / total_mass

    # Outer
    def update(self):
        if not self.objects:
            return

        # Refresh the broad-phase arrays from the live objects (they moved last
        # frame, so the stored arrays are stale).
        # self.positions = np.array([o.position for o in self.objects])
        # self.sizes = np.array([o.size for o in self.objects])

        # Gravity (dynamic bodies only).
        for o in self.objects:
            if not o.static:
                o.velocity += self.gravity

        for index, o in enumerate(self.objects):
            o.move(index, self.objects, self.positions, self.sizes, self.minimum_size)

    def render(self, canvas):
        height = canvas.get_height()

        for o in self.objects:
            # World y points up with (0,0) at bottom-left; pygame y points down.
            # A box's top edge in world = center_y + half_h; flip that to screen.
            screen_x = o.position[0] - o.size[0] / 2
            screen_y = height - (o.position[1] + o.size[1] / 2)

            color = (120, 120, 120) if o.static else (80, 170, 255)
            rect = pygame.Rect(
                float(screen_x),
                float(screen_y),
                float(o.size[0]),
                float(o.size[1]),
            )
            pygame.draw.rect(canvas, color, rect)

    def add_object(self, position=(0, 0), velocity=(0, 0), size=(1, 1), mass=1, restitution_coefficient=1, friction_coefficient=0, static=True):
        o = Object(position, velocity, size, mass, restitution_coefficient, friction_coefficient, static)
        self.objects.append(o)

        self.positions = np.append(self.positions, np.array([position]), axis=0)
        self.sizes = np.append(self.sizes, np.array([size]), axis=0)

        return o

    def remove_object(self, o):
        index = self.objects.index(o)
        self.objects.pop(index)

        self.positions = np.delete(self.positions, index, axis=0)
        self.sizes = np.delete(self.sizes, index, axis=0)
