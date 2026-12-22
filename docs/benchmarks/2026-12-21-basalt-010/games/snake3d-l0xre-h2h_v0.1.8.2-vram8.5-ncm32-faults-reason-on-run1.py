from ursina import *
import random
import math

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(22, 24, 32)
scene.background.color = color.rgb(22, 24, 32)

camera.position = (0, 26, -20)
camera.rotation = (55, 0, 0)


def to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


board = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(45, 95, 55), double_sided=True)

wc = color.rgb(130, 130, 150)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wc)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wc)
Entity(model='cube', scale=(1, 1, GRID), position=(-GRID / 2 - 0.5, 0.5, 0), color=wc)
Entity(model='cube', scale=(1, 1, GRID), position=(GRID / 2 + 0.5, 0.5, 0), color=wc)

score_text = Text(text='Score: 0', position=(-0.85, 0.44), origin=(-0.5, 0.5), scale=1.6)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), origin=(-0.5, 0.5), scale=1, color=color.gray)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.2, color=color.red)


class Snake(Entity):
    def __init__(self):
        super().__init__()
        self.food = Entity(model='cube', scale=0.8, color=color.rgb(230, 60, 60))
        self.segments = []
        self.reset()

    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments.clear()
        self.cells = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.pending = None
        self.score = 0
        self.speed = 4.0
        self.timer = 0.0
        self.game_over = False
        for c in self.cells:
            self.segments.append(Entity(model='cube', scale=0.9,
                                        position=to_world(*c),
                                        color=color.lime))
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.end_game('You win!')
            return
        self.food_cell = random.choice(free)
        self.food.position = to_world(*self.food_cell)

    def end_game(self, msg):
        self.game_over = True
        game_over_text.text = msg + '   Score: ' + str(self.score) + '   Press R to restart'

    def step(self):
        if self.pending is not None and \
                self.pending != (-self.direction[0], -self.direction[1]):
            self.direction = self.pending
        self.pending = None

        hx, hz = self.cells[0]
        new = (hx + self.direction[0], hz + self.direction[1])
        nx, nz = new

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game('Crashed into the wall!')

        eating = new == self.food_cell
        body = self.cells if eating else self.cells[:-1]
        if new in body:
            return self.end_game('Crashed into yourself!')

        self.cells.insert(0, new)
        self.segments.insert(0, Entity(model='cube', scale=0.9,
                                       position=to_world(nx, nz),
                                       color=color.rgb(150, 255, 150)))
        if eating:
            self.score += 1
            self.speed = min(10.0, 4.0 + self.score * 0.15)
            score_text.text = 'Score: ' + str(self.score)
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())
            self.segments[-1].position = to_world(*self.cells[-1])

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        interval = 1.0 / self.speed
        while self.timer >= interval and not self.game_over:
            self.timer -= interval
            self.step()
        self.food.rotation_y += time.dt * 120
        self.food.y = 0.5 + math.sin(time.time() * 5) * 0.15


game = Snake()

KEY_MAP = {
    'up': (0, 1), 'w': (0, 1),
    'down': (0, -1), 's': (0, -1),
    'left': (-1, 0), 'a': (-1, 0),
    'right': (1, 0), 'd': (1, 0),
}


def input(key):
    if key == 'r':
        game.reset()
    elif key in KEY_MAP:
        game.pending = KEY_MAP[key]


app.run()
