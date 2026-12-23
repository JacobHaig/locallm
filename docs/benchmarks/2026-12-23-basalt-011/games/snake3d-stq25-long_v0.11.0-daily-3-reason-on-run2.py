from ursina import *
import random

GRID = 20
CELL = 2.0
BOARD = GRID * CELL
OPP = {(1, 0): (-1, 0), (-1, 0): (1, 0), (0, 1): (0, -1), (0, -1): (0, 1)}


def cell_pos(col, row):
    return Vec3((col - GRID / 2 + 0.5) * CELL, 0.5, (row - GRID / 2 + 0.5) * CELL)


def build_scene():
    Cube(scale=(BOARD, 1, BOARD), position=(0, -0.5, 0),
         color=color.dark_green, texture=None)
    for i in range(GRID + 1):
        t = -BOARD / 2 + i * CELL
        Cube(scale=(BOARD, 0.05, 0.08), position=(0, 0.02, t),
             color=color.green, texture=None)
        Cube(scale=(0.08, 0.05, BOARD), position=(t, 0.02, 0),
             color=color.green, texture=None)
    wall_h = 1.2
    for pos, scale in [
        ((0, wall_h / 2 - 0.5, -BOARD / 2 - 0.25), (BOARD + 1, wall_h, 0.5)),
        ((0, wall_h / 2 - 0.5, BOARD / 2 + 0.25), (BOARD + 1, wall_h, 0.5)),
        ((-BOARD / 2 - 0.25, wall_h / 2 - 0.5, 0), (0.5, wall_h, BOARD + 1)),
        ((BOARD / 2 + 0.25, wall_h / 2 - 0.5, 0), (0.5, wall_h, BOARD + 1)),
    ]:
        Cube(scale=scale, position=pos, color=color.gray, texture=None)


class SnakeGame:
    def __init__(self):
        self.score_label = Text(text='Score: 0', position=(-0.85, 0.45),
                                scale=2, color=color.white)
        self.over_label = Text(text='GAME OVER\nPress R to restart',
                               position=(0, 0), scale=4, color=color.red,
                               origin=(-0.5, -0.5))
        self.over_label.enabled = False
        self.entities = []
        self.food = None
        self.new_game()

    def new_game(self):
        for e in self.entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.entities = []
        self.food = None
        self.positions = [(6, 10), (5, 10), (4, 10)]
        self.direction = (1, 0)
        self.next_dir = (1, 0)
        self.dead = False
        self.score = 0
        self.timer = 0.0
        self.step_interval = 0.18
        self.score_label.text = 'Score: 0'
        self.over_label.enabled = False
        for col, row in self.positions:
            self.add_segment(col, row)
        self.entities[0].color = color.lime
        self.spawn_food()

    def add_segment(self, col, row):
        seg = Cube(scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                   position=cell_pos(col, row), color=color.green, texture=None)
        self.entities.append(seg)
        return seg

    def spawn_food(self):
        free = [(c, r) for c in range(GRID) for r in range(GRID)
                if (c, r) not in self.positions]
        if not free:
            self.game_over('YOU WIN!\nPress R to restart')
            return
        c, r = random.choice(free)
        self.food_pos = (c, r)
        self.food = Cube(scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
                         position=cell_pos(c, r), color=color.red, texture=None)

    def turn(self, d):
        if self.dead:
            return
        if d == self.next_dir or OPP[d] == self.next_dir:
            return
        self.next_dir = d

    def game_over(self, msg='GAME OVER\nPress R to restart'):
        self.dead = True
        self.over_label.text = msg
        self.over_label.enabled = True

    def step(self):
        self.direction = self.next_dir
        hx, hy = self.positions[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]
        if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in self.positions[1:]:
            self.game_over()
            return
        eaten = (nx, ny) == self.food_pos
        self.positions.insert(0, (nx, ny))
        head = self.add_segment(nx, ny)
        head.color = color.lime
        if len(self.entities) > 2:
            self.entities[1].color = color.green
        if eaten:
            self.score += 1
            self.score_label.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.step_interval = max(0.06, self.step_interval - 0.006)
        else:
            destroy(self.entities.pop())

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 90
            self.food.y = 1.2 + sin(time.time() * 4) * 0.25
        if self.dead:
            return
        self.timer += time.dt
        if self.timer >= self.step_interval:
            self.timer = 0.0
            self.step()


app = Ursina()
Window.title = '3D Snake'
build_scene()
camera.position = (0, 38, -30)
camera.rotation = (52, 0, 0)

game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.turn((0, 1))
    elif key in ('down arrow', 's'):
        game.turn((0, -1))
    elif key in ('left arrow', 'a'):
        game.turn((-1, 0))
    elif key in ('right arrow', 'd'):
        game.turn((1, 0))
    elif key == 'r':
        game.new_game()


app.run()
