from ursina import *
import random
from collections import deque

GRID = 20


def cell_to_world(x, z):
    return Vec3(x - (GRID - 1) / 2, 0.5, z - (GRID - 1) / 2)


def cell_to_xy(x, z):
    return (x - (GRID - 1) / 2, z - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 20, -22)
camera.rotation_x = 42

# Board
Entity(model='cube', scale=(GRID + 4, 1, GRID + 4), position=(0, -0.5, 0),
       color=color.from_hex('#1e1e1e'), collider=None)

# Checkerboard tiles
for x in range(GRID):
    for z in range(GRID):
        c = color.from_hex('#3a7d44') if (x + z) % 2 == 0 else color.from_hex('#2f6b39')
        Entity(model='cube', scale=(1, 0.02, 1),
               position=(cell_to_xy(x, z)[0], 0.02, cell_to_xy(x, z)[1]),
               color=c, collider=None)

# Walls
for i in range(GRID + 2):
    for edge in [((-1, i - 1),), ((GRID, i - 1),), ((i - 1, -1),), ((i - 1, GRID),)]:
        (wx, wz) = edge[0]
        if -1 <= wx <= GRID and -1 <= wz <= GRID:
            if (wx < 0 or wx >= GRID or wz < 0 or wz >= GRID):
                Entity(model='cube', scale=(1, 1, 1), color=color.from_hex('#8b3a3a'),
                       position=(cell_to_xy(wx, wz)[0] if -1 <= wx < GRID else wx,
                                 0.5,
                                 cell_to_xy(wx, wz)[1] if -1 <= wz < GRID else wz))


class Game:
    def __init__(self):
        self.snake = []
        self.cells = set()
        self.head_cell = (10, 10)
        self.direction = Vec2(0, 1)
        self.pending = deque()
        self.score = 0
        self.alive = True
        self.food = None
        self.food_cell = None
        self.reset()

    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = []
        self.cells = set()
        self.pending = deque()
        self.direction = Vec2(0, 1)
        self.score = 0
        self.alive = True
        score_text.text = 'Score: 0'
        message.text = ''
        for (x, z) in [(10, 10), (9, 10), (8, 10)]:
            e = Entity(model='cube', scale=0.9, color=color.green,
                       position=cell_to_world(x, z))
            self.snake.append(e)
            self.cells.add((x, z))
        self.head_cell = (10, 10)
        self.snake[-1].color = color.lime
        self.spawn_food()
        invoke(self.tick, delay=self.delay())

    def delay(self):
        return max(0.06, 0.18 - self.score * 0.004)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.game_over(win=True)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.7, color=color.red,
                           position=cell_to_world(*self.food_cell))

    def queue_dir(self, d):
        nd = Vec2(d[0], d[1])
        last = self.pending[-1] if self.pending else self.direction
        if nd == last:
            return
        if nd.x == -last.x and nd.y == -last.y:
            return
        if len(self.pending) < 2:
            self.pending.append(nd)

    def tick(self):
        if not self.alive:
            return
        if self.pending:
            self.direction = self.pending.popleft()

        hx, hz = self.head_cell
        hx += int(self.direction.x)
        hz += int(self.direction.y)

        if not (0 <= hx < GRID and 0 <= hz < GRID) or (hx, hz) in self.cells:
            self.game_over()
            return

        eating = (hx, hz) == self.food_cell

        if not eating:
            tail = self.snake.pop(0)
            tx = int(round(tail.position.x + (GRID - 1) / 2))
            tz = int(round(tail.position.z + (GRID - 1) / 2))
            self.cells.discard((tx, tz))
            destroy(tail)

        self.snake[-1].color = color.green
        new_head = Entity(model='cube', scale=0.95, color=color.lime,
                          position=cell_to_world(hx, hz))
        self.snake.append(new_head)
        self.cells.add((hx, hz))
        self.head_cell = (hx, hz)

        if eating:
            self.score += 1
            score_text.text = 'Score: {}'.format(self.score)
            if self.food:
                destroy(self.food)
            self.spawn_food()

        invoke(self.tick, delay=self.delay())

    def game_over(self, win=False):
        self.alive = False
        message.text = 'YOU WIN!' if win else 'GAME OVER  -  press R to restart'
        message.color = color.yellow if win else color.red


KEY_MAP = {
    'up': (0, 1), 'w': (0, 1),
    'down': (0, -1), 's': (0, -1),
    'left': (-1, 0), 'a': (-1, 0),
    'right': (1, 0), 'd': (1, 0),
}

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white)
message = Text(text='', position=(0, 0.3), scale=2, color=color.red,
               origin=(0, 0))
Text(text='Arrows / WASD to steer   |   R to restart',
     position=(-0.5, -0.45), scale=1.2, color=color.light_gray)

game = Game()


def input(key):
    if not game.alive:
        if key == 'r':
            game.reset()
        return
    if key in KEY_MAP:
        game.queue_dir(KEY_MAP[key])


def update():
    if game.food:
        game.food.position.y = 0.5 + sin(time.time() * 5) * 0.15
        game.food.rotation_y += time.dt * 90


app.run()
