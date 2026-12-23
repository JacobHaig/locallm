"""
3D Snake - single file, Ursina engine.
Install with:  pip install ursina
Run with:      python snake3d.py
"""

from ursina import *
import math
import random

# --------------------------------------------------------------- settings
GRID = 20                       # board is GRID x GRID cells
HALF = (GRID - 1) / 2.0         # cell (0,0) -> world -9.5, board centred on origin

START_DELAY = 0.20              # seconds per step at score 0
MIN_DELAY = 0.06                # fastest allowed step time
SPEEDUP = 0.006                 # seconds shaved off per food eaten

HEAD_COLOR = color.rgb(150, 245, 130)
BODY_COLOR = color.rgb(45, 165, 95)
DEAD_COLOR = color.rgb(190, 70, 70)
FOOD_COLOR = color.rgb(245, 90, 90)
GROUND_COLOR = color.rgb(38, 46, 64)
LINE_COLOR = color.rgb(72, 84, 112)
WALL_COLOR = color.rgb(95, 108, 140)


def cell_to_world(x, z, y=0.5):
    """grid cell (x, z) -> world position"""
    return Vec3(x - HALF, y, z - HALF)


# -------------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(14, 16, 24)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, 28)
camera.rotation = (0, 0, 0)
camera.fov = 75
camera.look_at(Vec3(0, 0, 0))


def build_board():
    # ground slab (top surface at y = 0)
    Entity(model='cube', scale=(GRID, 0.4, GRID), position=(0, -0.2, 0), color=GROUND_COLOR)

    # grid lines
    for i in range(GRID + 1):
        p = i - GRID / 2.0
        Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.01, 0), color=LINE_COLOR)
        Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.01, p), color=LINE_COLOR)

    # walls just outside the playfield
    t, h = 0.8, 1.3
    y = h / 2 - 0.2
    off = HALF + 0.5 + t / 2
    length = GRID + t * 2
    Entity(model='cube', scale=(length, h, t), position=(0, y, -off), color=WALL_COLOR)
    Entity(model='cube', scale=(length, h, t), position=(0, y, off), color=WALL_COLOR)
    Entity(model='cube', scale=(t, h, length), position=(-off, y, 0), color=WALL_COLOR)
    Entity(model='cube', scale=(t, h, length), position=(off, y, 0), color=WALL_COLOR)


build_board()

score_text = Text(text='SCORE: 0', position=(-0.87, 0.44), scale=1.6, color=color.white)
len_text = Text(text='LENGTH: 3', position=(-0.87, 0.36), scale=1.1, color=color.gray)
hint_text = Text(text='Arrow keys / WASD to steer    |    R to restart    |    ESC to quit',
                 position=(-0.87, -0.45), scale=1.0, color=color.gray)
over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.0,
                 align='center', color=color.orange)


# ------------------------------------------------------------------ game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.key_map = {
            'up arrow': (0, 1), 'w': (0, 1),
            'down arrow': (0, -1), 's': (0, -1),
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0),
        }
        self.entities = []
        self.food = None
        self.food_pos = None
        self.anim = 0.0
        self.reset()

    # -------------------------------------------------------------- reset
    def reset(self):
        for e in self.entities:
            e.destroy()
        self.entities = []
        if self.food is not None:
            self.food.destroy()
            self.food = None

        c = GRID // 2
        self.snake = [(c, c), (c - 1, c), (c - 2, c)]
        self.occupied = set(self.snake)
        self.moved = (1, 0)          # direction of last completed step
        self.direction = (1, 0)      # requested direction
        self.score = 0
        self.alive = True
        self.timer = 0.0

        self.food = Entity(model='cube', scale=0.8, color=FOOD_COLOR,
                           position=cell_to_world(0, 0, 0.5))
        self.spawn_food()
        self.sync()
        self.update_hud()
        over_text.text = ''

    # ------------------------------------------------------------ helpers
    @property
    def delay(self):
        return max(MIN_DELAY, START_DELAY - SPEEDUP * self.score)

    def update_hud(self):
        score_text.text = 'SCORE: {}'.format(self.score)
        len_text.text = 'LENGTH: {}'.format(len(self.snake))

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.occupied]
        if not free:
            self.finish('YOU WIN!\n\nSCORE: {}\n\nPress R to play again'.format(self.score))
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_to_world(self.food_pos[0], self.food_pos[1], 0.5)

    def sync(self):
        """keep one cube per snake cell and place them on the grid"""
        n = len(self.snake)
        while len(self.entities) < n:
            self.entities.append(Entity(model='cube', scale=0.9, color=BODY_COLOR))
        while len(self.entities) > n:
            self.entities.pop().destroy()
        for i, (x, z) in enumerate(self.snake):
            e = self.entities[i]
            e.position = cell_to_world(x, z)
            e.scale = 0.98 if i == 0 else 0.9
            e.color = HEAD_COLOR if i == 0 else BODY_COLOR

    def steer(self, key):
        if not self.alive or key not in self.key_map:
            return
        d = self.key_map[key]
        if (d[0], d[1]) == (-self.moved[0], -self.moved[1]):
            return                                   # never reverse into the neck
        self.direction = d

    # --------------------------------------------------------------- step
    def step(self):
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.die()

        eating = (nx, nz) == self.food_pos
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            return self.die()

        self.moved = (dx, dz)
        self.snake.insert(0, (nx, nz))
        self.occupied.add((nx, nz))

        if eating:
            self.score += 1
            self.spawn_food()
        else:
            tail = self.snake.pop()
            self.occupied.discard(tail)

        self.sync()
        self.update_hud()

    def die(self):
        self.alive = False
        for e in self.entities:
            e.color = DEAD_COLOR
        over_text.text = 'GAME OVER\n\nSCORE: {}\n\nPress R to restart'.format(self.score)

    def finish(self, message):
        self.alive = False
        over_text.text = message

    # ------------------------------------------------------------ per frame
    def update(self):
        self.anim += time.dt
        if self.alive:
            self.timer += time.dt
            if self.timer >= self.delay:
                self.timer = 0
                self.step()
        if self.food is not None:
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + math.sin(self.anim * 3.0) * 0.12


game = SnakeGame()


def input(key):
    if key == 'escape':
        application.quit()
    elif key == 'r':
        game.reset()
    else:
        game.steer(key)


app.run()
