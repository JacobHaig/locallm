"""
3D Snake  -  a complete single-file game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Steer with the ARROW KEYS or WASD.  Eat the red cubes to grow.
Crash into a wall or into yourself and it's over - press R to play again.
"""

from ursina import *
import random
import math

# --------------------------------------------------------------- settings
GRID = 20                     # 20 x 20 board
HALF = (GRID - 1) / 2.0       # board is centred on the world origin

CAM_POS = (0.0, 20.0, -20.0)
CAM_ROT = (45.0, 0.0, 0.0)    # looking down at a 45 degree angle

START_DELAY = 0.20            # seconds per step at the beginning
MIN_DELAY = 0.065             # fastest possible step
DELAY_PER_POINT = 0.006       # speed gained per food eaten

KEYMAP = {
    'up arrow':    (0, 1),  'w': (0, 1),
    'down arrow':  (0, -1), 's': (0, -1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0),  'd': (1, 0),
}


def cell_to_world(cell):
    """Grid cell (x, z) -> world position."""
    return (cell[0] - HALF, 0.5, cell[1] - HALF)


class Snake3D(Entity):
    """All game logic, rendering and input handling."""

    def __init__(self):
        super().__init__()

        self.score = 0
        self.best = 0
        self.direction = (1, 0)
        self.pending = None
        self.timer = 0.0
        self.alive = True
        self.shake = 0.0

        self.body = []        # list of grid cells, head first
        self.segments = []    # cube entities, head first
        self.food = None
        self.food_pos = None

        self.build_board()

        self.score_text = Text(text='', position=(0, 0.45), scale=1.8,
                               color=color.white, origin=(0.5, 0.5))
        self.hint_text = Text(text='ARROWS / WASD  steer        R  restart',
                              position=(0, -0.45), scale=1.1,
                              color=color.gray, origin=(0.5, 0.5))
        self.title_text = Text(text='', position=(0, 0.30), scale=2.8,
                               color=color.orange, origin=(0.5, 0.5))
        self.sub_text = Text(text='', position=(0, 0.20), scale=1.5,
                             color=color.white, origin=(0.5, 0.5))

        self.new_game()

    # ------------------------------------------------------------- board
    def build_board(self):
        Cube(model='cube', scale=(GRID + 40, 2, GRID + 40),
             position=(0, -1.6, 0), color=color.rgb(15, 18, 28))
        Cube(model='cube', scale=(GRID, 1, GRID),
             position=(0, -0.5, 0), color=color.rgb(38, 78, 48))

        line = color.rgb(66, 112, 74)
        for i in range(GRID + 1):
            p = -GRID / 2.0 + i
            Cube(model='cube', scale=(0.06, 0.04, GRID),
                 position=(p, 0.03, 0), color=line)
            Cube(model='cube', scale=(GRID, 0.04, 0.06),
                 position=(0, 0.03, p), color=line)

        wall = color.rgb(95, 95, 118)
        Cube(model='cube', scale=(GRID + 2, 1.4, 1),
             position=(0, 0.7, -(HALF + 1)), color=wall)
        Cube(model='cube', scale=(GRID + 2, 1.4, 1),
             position=(0, 0.7, HALF + 1), color=wall)
        Cube(model='cube', scale=(1, 1.4, GRID + 2),
             position=(-(HALF + 1), 0.7, 0), color=wall)
        Cube(model='cube', scale=(1, 1.4, GRID + 2),
             position=(HALF + 1, 0.7, 0), color=wall)

    # ---------------------------------------------------------- lifecycle
    def new_game(self):
        for seg in self.segments:
            seg.destroy()
        self.segments = []
        if self.food is not None:
            self.food.destroy()
            self.food = None

        self.direction = (1, 0)
        self.pending = None
        self.timer = 0.0
        self.alive = True
        self.shake = 0.0
        self.score = 0

        self.body = [(7, 10), (6, 10), (5, 10)]     # head first, moving +x
        for cell in self.body:
            self.make_segment(cell)

        camera.position = CAM_POS
        camera.rotation = CAM_ROT
        self.title_text.text = ''
        self.sub_text.text = ''
        self.spawn_food()
        self.update_text()

    def die(self):
        self.alive = False
        self.shake = 0.25
        self.best = max(self.best, self.score)
        self.title_text.text = 'GAME  OVER'
        self.sub_text.text = 'Score %d   -   press R to restart' % self.score
        for seg in self.segments:
            seg.color = color.rgb(205, 70, 70)

    def win(self):
        self.alive = False
        self.best = max(self.best, self.score)
        self.title_text.text = 'YOU  WIN!'
        self.sub_text.text = 'Score %d   -   press R to play again' % self.score

    # ----------------------------------------------------------- segments
    def make_segment(self, cell, head=False):
        seg = Cube(model='cube', scale=1.08 if head else 1.0,
                   color=color.lime if head else color.green)
        seg.position = cell_to_world(cell)
        if head:
            self.segments.insert(0, seg)
        else:
            self.segments.append(seg)
        return seg

    def render_snake(self):
        for i, (seg, cell) in enumerate(zip(self.segments, self.body)):
            seg.position = cell_to_world(cell)
            if i == 0:
                seg.color = color.lime
                seg.scale = 1.08
            else:
                seg.scale = 1.0
                seg.color = color.green if i % 2 else color.rgb(0, 150, 62)

    # --------------------------------------------------------------- food
    def spawn_food(self):
        taken = set(self.body)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in taken]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        if self.food is None:
            self.food = Cube(model='cube', scale=0.8, color=color.red)
        self.food.position = cell_to_world(self.food_pos)
        self.food.y = 0.55

    # ------------------------------------------------------------- input
    def input(self, key):
        key = key.lower()
        if key in KEYMAP:
            self.turn(KEYMAP[key])
        elif key == 'r':
            self.new_game()

    def turn(self, new_dir):
        if not self.alive:
            return
        current = self.pending if self.pending is not None else self.direction
        if new_dir == current:
            return
        if new_dir[0] == -current[0] and new_dir[1] == -current[1]:
            return                      # no 180 degree turns
        self.pending = new_dir

    # --------------------------------------------------------------- loop
    def delay(self):
        return max(MIN_DELAY, START_DELAY - self.score * DELAY_PER_POINT)

    def update(self):
        if self.alive:
            self.timer += time.dt
            if self.timer >= self.delay():
                self.timer = 0.0
                self.step()
            if self.food is not None:
                self.food.rotation_y += time.dt * 150.0
                self.food.y = 0.55 + math.sin(time.time() * 5.0) * 0.12
        elif self.shake > 0:
            self.shake = max(0.0, self.shake - time.dt)
            s = self.shake * 1.6
            camera.position = (CAM_POS[0] + random.uniform(-s, s),
                               CAM_POS[1] + random.uniform(-s, s),
                               CAM_POS[2])

    def step(self):
        if self.pending is not None:
            self.direction = self.pending
            self.pending = None

        hx, hz = self.body[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return

        eating = (nx, nz) == self.food_pos
        # the tail cell frees up this step unless the snake grows
        occupied = self.body if eating else self.body[:-1]
        if (nx, nz) in occupied:
            self.die()
            return

        self.body.insert(0, (nx, nz))

        if eating:
            self.score += 1
            self.make_segment((nx, nz), head=True)
            self.spawn_food()
            self.update_text()
        else:
            self.body.pop()

        self.render_snake()

    def update_text(self):
        self.best = max(self.best, self.score)
        self.score_text.text = 'SCORE  %d        BEST  %d        LENGTH  %d' % (
            self.score, self.best, len(self.body))


# ------------------------------------------------------------------ start
game = None


def main():
    global game
    app = Ursina()
    window.title = '3D Snake'
    camera.fov = 80
    camera.position = CAM_POS
    camera.rotation = CAM_ROT
    game = Snake3D()
    app.run()


if __name__ == '__main__':
    main()
