from ursina import *
import math
import random

# ---------------------------------------------------------------- config ----
GRID = 20                      # board is GRID x GRID cells
OFF = (GRID - 1) / 2.0         # offset so the board is centred on the origin

START_SPEED = 4.5              # steps per second at the beginning
SPEED_PER_FOOD = 0.2           # extra steps per second for every food eaten
MAX_SPEED = 12.0
START_LENGTH = 3

DIRS = {
    'up':    (0, 1),
    'down':  (0, -1),
    'left':  (-1, 0),
    'right': (1, 0),
}
ANGLES = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): -90}


def cell_to_world(x, z):
    """Grid cell -> world position of a cube standing on that cell."""
    return (x - OFF, 0.5, z - OFF)


# ------------------------------------------------------------------ game ----
class SnakeGame:
    def __init__(self):
        self.build_board()
        self.build_ui()
        self.food = Entity(model='cube', scale=(0.85, 0.85, 0.85), color=color.red)
        self.segments = []
        self.food_pos = None
        self.reset()

    # ------------------------------------------------------------- building --
    def build_board(self):
        # camera looking down at the board from an angle
        Camera(position=(0, 22, -22), rotation=(45, 0, 0), fov=60)

        # the ground of the board
        Entity(model='cube', position=(0, -0.5, 0), scale=(GRID, 1, GRID), color=color.green)

        # thin grid lines so the cells are visible
        for i in range(GRID + 1):
            p = -OFF - 0.5 + i
            Entity(model='cube', position=(p, 0.02, 0), scale=(0.04, 0.04, GRID), color=color.black)
            Entity(model='cube', position=(0, 0.02, p), scale=(GRID, 0.04, 0.04), color=color.black)

        # walls
        long = GRID + 2
        Entity(model='cube', position=(-OFF - 1, 0.25, 0), scale=(1, 1.5, long), color=color.white)
        Entity(model='cube', position=(OFF + 1, 0.25, 0), scale=(1, 1.5, long), color=color.white)
        Entity(model='cube', position=(0, 0.25, -OFF - 1), scale=(long, 1.5, 1), color=color.white)
        Entity(model='cube', position=(0, 0.25, OFF + 1), scale=(long, 1.5, 1), color=color.white)

    def build_ui(self):
        self.score_text = Text(text='', position=(-0.85, 0.43), scale=1.6,
                               origin=(0, 0), color=color.white)
        self.hint = Text(text='Arrows / WASD : steer      R : restart      ESC : quit',
                         position=(-0.5, -0.45), scale=1.1, origin=(0, 0), color=color.white)
        self.status = Text(text='', position=(0, 0), scale=3.2,
                           origin=(0, 0), color=color.red)

    # --------------------------------------------------------------- reset --
    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []

        mid = GRID // 2
        self.snake = [(mid - i, mid) for i in range(START_LENGTH)]   # head first
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.alive = True
        self.status.text = ''

        for i, cell in enumerate(self.snake):
            self.segments.append(self.make_segment(cell, i == 0))

        self.spawn_food()
        self.refresh()

    def make_segment(self, cell, is_head):
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     color=color.white if is_head else color.yellow)
        seg.position = cell_to_world(*cell)
        if is_head:                       # two little eyes to show direction
            for ex in (-0.22, 0.22):
                Entity(model='cube', parent=seg, position=(ex, 0.18, 0.42),
                       scale=(0.2, 0.2, 0.2), color=color.black)
        return seg

    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in taken]
        if not free:
            self.alive = False
            self.status.text = 'YOU WIN!\nPress R to restart'
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_to_world(*self.food_pos)

    # -------------------------------------------------------------- input --
    def handle_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            self.turn('up')
        elif held_keys['down arrow'] or held_keys['s']:
            self.turn('down')
        elif held_keys['left arrow'] or held_keys['a']:
            self.turn('left')
        elif held_keys['right arrow'] or held_keys['d']:
            self.turn('right')

    def turn(self, name):
        new = DIRS[name]
        if (new[0] == -self.direction[0] and new[1] == -self.direction[1]):
            return                        # can't reverse into yourself
        self.pending = new

    # ---------------------------------------------------------- game logic --
    def step(self):
        self.direction = self.pending

        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        eats = (nx, nz) == self.food_pos
        body = self.snake if eats else self.snake[:-1]
        if (nx, nz) in body:              # self collision
            self.game_over()
            return

        self.snake.insert(0, (nx, nz))
        if eats:
            self.score += 1
            self.speed = min(MAX_SPEED, self.speed + SPEED_PER_FOOD)
            self.timer = 0
            self.segments.append(self.make_segment(self.snake[-1], False))
            self.spawn_food()
        else:
            self.snake.pop()

        self.refresh()

    def game_over(self):
        self.alive = False
        self.status.text = 'GAME OVER\nPress R to restart'

    # ---------------------------------------------------------- presentation -
    def refresh(self):
        for seg, cell in zip(self.segments, self.snake):
            seg.position = cell_to_world(*cell)
        self.segments[0].rotation_y = ANGLES[self.direction]
        self.score_text.text = 'Score: %d      Speed: %.1f' % (self.score, self.speed)

    def animate_food(self):
        self.food.rotation_y += time.dt * 120
        self.food.rotation_x += time.dt * 60
        s = 0.85 + math.sin(time.time() * 6) * 0.12
        self.food.scale = (s, s, s)

    # ---------------------------------------------------------------- update -
    def update(self):
        if held_keys['escape']:
            application.quit()
        if held_keys['r']:
            self.reset()

        if not self.alive:
            return

        self.handle_input()

        self.timer += time.dt
        interval = 1.0 / self.speed
        steps = 0
        while self.alive and self.timer >= interval and steps < 4:
            self.timer -= interval
            self.step()
            steps += 1
            interval = 1.0 / self.speed

        self.animate_food()


# ------------------------------------------------------------------- start --
app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False

game = SnakeGame()


def update():
    game.update()


app.run()
