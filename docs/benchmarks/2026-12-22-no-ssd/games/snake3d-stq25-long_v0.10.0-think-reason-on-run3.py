from ursina import *
import random
import math

# ------------------------------------------------------------------ config
GRID = 20                 # 20 x 20 board
HALF = (GRID - 1) / 2.0
BASE_SPEED = 0.22         # seconds per step
MIN_SPEED = 0.075         # fastest step

HEAD_COLOR = Color(0.98, 0.86, 0.25)
BODY_COLOR = Color(0.20, 0.78, 0.55)
FOOD_COLOR = Color(0.92, 0.15, 0.18)

KEYMAP = {
    'w': (0, 1), 'up arrow': (0, 1),
    's': (0, -1), 'down arrow': (0, -1),
    'a': (-1, 0), 'left arrow': (-1, 0),
    'd': (1, 0), 'right arrow': (1, 0),
}

HEAD_ROTATION = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}


# ------------------------------------------------------------------ app
app = Ursina()
window.title = '3D Snake  (Ursina)'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 20, -18)
camera.rotation = (48, 0, 0)


def cell_to_world(x, y, height=0.5):
    """grid cell -> world position (board centered on origin)"""
    return Vec3(x - HALF, height, y - HALF)


# ------------------------------------------------------------------ board
tile_light = Color(0.19, 0.43, 0.25)
tile_dark = Color(0.13, 0.33, 0.19)
for y in range(GRID):
    for x in range(GRID):
        Entity(model='cube',
               position=(x - HALF, -0.03, y - HALF),
               scale=(1, 0.06, 1),
               color=tile_light if (x + y) % 2 == 0 else tile_dark)

Entity(model='cube', position=(0, -0.45, 0), scale=(GRID + 10, 0.8, GRID + 10),
       color=Color(0.07, 0.09, 0.11))


def make_wall(px, pz, sx, sz):
    return Entity(model='cube', position=(px, 0.45, pz), scale=(sx, 0.9, sz),
                  color=Color(0.55, 0.38, 0.22))


make_wall(-(GRID / 2 + 0.25), 0, 0.5, GRID + 1.0)
make_wall(GRID / 2 + 0.25, 0, 0.5, GRID + 1.0)
make_wall(0, -(GRID / 2 + 0.25), GRID + 1.0, 0.5)
make_wall(0, GRID / 2 + 0.25, GRID + 1.0, 0.5)

# ------------------------------------------------------------------ food
food = Entity(model='cube', scale=0.7, color=FOOD_COLOR)

# ------------------------------------------------------------------ hud
score_text = Text(text='', position=(-0.86, 0.44), scale=1.5, color=Color.white)
speed_text = Text(text='', position=(0.66, 0.44), scale=1.1, color=Color(0.75, 0.85, 0.75))
hint_text = Text(text='Arrows / WASD to steer        R to restart',
                 position=(-0.40, -0.45), scale=1.0, color=Color(0.8, 0.8, 0.8))
over_text = Text(text='', position=(0, 0.06), scale=2.0, color=Color(1, 0.35, 0.35))
over_text.visible = False


# ------------------------------------------------------------------ snake
def make_segment(cell, is_head):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               position=cell_to_world(*cell),
               color=HEAD_COLOR if is_head else BODY_COLOR)
    if is_head:
        for sx in (-0.24, 0.24):
            Entity(model='cube', scale=0.18, position=(sx, 0.20, 0.42),
                   color=Color.black, parent=e)
    return e


class SnakeGame:
    def __init__(self):
        self.objs = []
        self.snake = []
        self.reset()

    # ---------------- setup ----------------
    def reset(self):
        for e in self.objs:
            destroy(e)
        self.objs = []
        self.snake = [(10, 10), (9, 10), (8, 10)]     # head first
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.speed = BASE_SPEED
        self.alive = True
        self.timer = 0.0
        self.food = None
        food.visible = True
        over_text.visible = False
        self.spawn_food()
        self.refresh()
        self.update_hud()

    def update_hud(self):
        score_text.text = f'SCORE: {self.score}'
        speed_text.text = f'SPEED: {BASE_SPEED / self.speed:.2f}x'

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for y in range(GRID) for x in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.game_over('BOARD FULL - YOU WIN!')
            return
        self.food = random.choice(free)
        food.position = cell_to_world(*self.food, height=0.45)

    def refresh(self):
        while len(self.objs) < len(self.snake):
            self.objs.append(make_segment(self.snake[-1], False))
        while len(self.objs) > len(self.snake):
            destroy(self.objs.pop())
        for i, (e, cell) in enumerate(zip(self.objs, self.snake)):
            e.position = cell_to_world(*cell)
            e.color = HEAD_COLOR if i == 0 else BODY_COLOR
        if self.objs:
            self.objs[0].rotation_y = HEAD_ROTATION[self.direction]

    # ---------------- game logic ----------------
    def read_input(self):
        wanted = None
        for key, direction in KEYMAP.items():
            if key in held_keys:
                wanted = direction
        if wanted is not None:
            dx, dy = self.direction
            wx, wy = wanted
            if not (wx == -dx and wy == -dy):          # no instant reversal
                self.pending = wanted

    def step(self):
        self.direction = self.pending
        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.game_over('YOU CRASHED INTO A WALL!')
            return

        if (nx, ny) in set(self.snake[:-1]):
            self.game_over('YOU BIT YOURSELF!')
            return

        self.snake.insert(0, (nx, ny))
        if (nx, ny) == self.food:
            self.score += 1
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * 0.006)
            self.spawn_food()
            self.update_hud()
        else:
            self.snake.pop()

        self.refresh()

    def game_over(self, message):
        self.alive = False
        food.visible = False
        over_text.text = f'{message}\n\nSCORE: {self.score}\n\npress   R   to restart'
        over_text.visible = True

    # ---------------- loop ----------------
    def tick(self):
        if not self.alive:
            if 'r' in held_keys:
                self.reset()
            return

        self.read_input()
        self.timer += time.dt
        guard = 0
        while self.timer >= self.speed and self.alive and guard < 3:
            self.timer -= self.speed
            guard += 1
            self.step()


game = SnakeGame()


# ------------------------------------------------------------------ main update
def update():
    game.tick()

    if food.visible:
        food.rotation_y += time.dt * 130
        food.rotation_x += time.dt * 80
        pulse = 0.7 + math.sin(time.time() * 6.0) * 0.09
        food.scale = (pulse, pulse, pulse)


app.run()
