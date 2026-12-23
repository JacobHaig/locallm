import random
from ursina import *

GRID = 20

app = Ursina(title='3D Snake')
window.color = color.color(235, 0.15)

# camera looking down at an angle
camera.position = (0, 24, -18)
camera.rotation_x = 53

# checkerboard board, top surface at y=0
for i in range(GRID):
    for j in range(GRID):
        c = color.dark_gray if (i + j) % 2 else color.gray
        Entity(model='cube', scale=(1, 0.2, 1), origin_y=-0.5,
               position=(i - GRID / 2 + 0.5, 0, j - GRID / 2 + 0.5), color=c)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
gameover_text = Text(text='', position=(0, 0.05), scale=2.2, color=color.red, anchor_center=True)
Text(text='Arrows / WASD to steer   |   R to restart',
     position=(-0.7, -0.45), scale=1.0, color=color.light_gray)


def cell_pos(i, j):
    return Vec3(i - GRID / 2 + 0.5, 0.5, j - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.cells = []          # (i, j) tuples, head at the end
        self.food = None
        self.food_cell = None
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.acc = 0.0
        self.score = 0
        self.game_over = False
        self.reset()

    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = []
        self.cells = []
        self.game_over = False
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.acc = 0.0
        self.score = 0
        gameover_text.text = ''
        score_text.text = 'Score: 0'
        start = GRID // 2
        for i, j in [(start - 2, start), (start - 1, start), (start, start)]:
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9), origin_y=-0.5,
                       position=cell_pos(i, j), color=color.green)
            self.snake.append(e)
            self.cells.append((i, j))
        self.spawn_food()

    def delay(self):
        # speed increases gradually with score
        return max(0.07, 0.22 - self.score * 0.008)

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.cells]
        if not free:
            self.game_over = True
            gameover_text.text = 'YOU WIN!  Press R to restart'
            return
        self.food_cell = random.choice(free)
        i, j = self.food_cell
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9), origin_y=-0.5,
                           position=cell_pos(i, j), color=color.red)

    def step(self):
        self.dir = self.pending
        dx, dz = self.dir
        hi, hj = self.cells[-1]
        ni, nj = hi + dx, hj + dz
        eating = (ni, nj) == self.food_cell
        body = self.cells if eating else self.cells[:-1]
        if not (0 <= ni < GRID and 0 <= nj < GRID) or (ni, nj) in body:
            self.game_over = True
            gameover_text.text = 'GAME OVER  -  press R to restart'
            return
        if not eating:
            old = self.cells.pop(0)
            destroy(self.snake.pop(0))
        self.cells.append((ni, nj))
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9), origin_y=-0.5,
                   position=cell_pos(ni, nj), color=color.green)
        self.snake.append(e)
        if eating:
            self.score += 1
            destroy(self.food)
            score_text.text = f'Score: {self.score}'
            self.spawn_food()


game = SnakeGame()


def update():
    if game.food:
        s = 0.9 + sin(time.time() * 5) * 0.08
        game.food.scale = (s, s, s)
    if game.game_over:
        return
    game.acc += time.dt
    if game.acc >= game.delay():
        game.acc = 0
        game.step()


def input(key):
    dirs = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs and not game.game_over:
        nd = dirs[key]
        if nd == (-game.pending[0], -game.pending[1]):
            return  # ignore 180-degree turn
        game.pending = nd
    if key == 'r':
        game.reset()


app.run()
