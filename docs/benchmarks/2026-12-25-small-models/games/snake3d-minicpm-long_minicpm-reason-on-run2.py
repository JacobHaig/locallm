import random
from ursina import *

app = Ursina()

CELL = 1.0
SIZE = 20
HALF = SIZE // 2

HEAD_COLOR = color.rgb(80, 230, 130)
BODY_COLOR = color.rgb(50, 190, 90)
FOOD_COLOR = color.rgb(255, 90, 90)
WALL_COLOR = color.rgb(235, 235, 235)


def cell_pos(x, z):
    return (x * CELL, 0, z * CELL)


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(0, 0), (0, 1), (0, 2), (0, 3)]
        self.direction = (1, 0)
        self.score = 0
        self.speed = 0.06
        self.game_over = False
        self.won = False
        self.build_board()
        self.spawn_food()
        self.build_snake()
        self.update_text()

    def build_board(self):
        for x in range(-HALF, HALF + 1):
            for z in range(-HALF, HALF + 1):
                if abs(x) == HALF or abs(z) == HALF:
                    Entity(model='cube', texture='white_cube', scale=CELL,
                           position=cell_pos(x, z), color=WALL_COLOR, collider='box')

    def spawn_food(self):
        if self.won:
            self.food_pos = None
            if self.food:
                self.food.destroy()
                self.food = None
            return
        free = [(x, z) for x in range(-HALF, HALF + 1) for z in range(-HALF, HALF + 1)
                if (x, z) not in self.snake and abs(x) < HALF and abs(z) < HALF]
        if not free:
            self.won = True
            self.food_pos = None
            if self.food:
                self.food.destroy()
                self.food = None
            return
        self.food_pos = random.choice(free)
        self.build_food()

    def build_food(self):
        if self.food:
            self.food.destroy()
        if self.won or self.food_pos is None:
            self.food = None
            return
        self.food = Entity(model='sphere', texture='white_cube', scale=CELL * 0.9,
                           position=cell_pos(self.food_pos[0], self.food_pos[1]),
                           color=FOOD_COLOR, collider='sphere')

    def build_snake(self):
        for e in self.snake_entities:
            e.destroy()
        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            e = Entity(model='cube', texture='white_cube', scale=CELL,
                       position=cell_pos(x, z),
                       color=HEAD_COLOR if i == 0 else BODY_COLOR,
                       collider='box')
            self.snake_entities.append(e)

    def update_snake_positions(self):
        for i, e in enumerate(self.snake_entities):
            x, z = self.snake[i]
            e.position = cell_pos(x, z)

    def step(self):
        if self.game_over or self.won:
            return
        head = self.snake[0]
        nhead = (head[0] + self.direction[0], head[1] + self.direction[1])
        if abs(nhead[0]) > HALF or abs(nhead[1]) > HALF:
            self.game_over = True
            self.over_text.visible = True
            return
        if nhead in self.snake[:-1]:
            self.game_over = True
            self.over_text.visible = True
            return
        self.snake.insert(0, nhead)
        e = Entity(model='cube', texture='white_cube', scale=CELL,
                   position=cell_pos(nhead[0], nhead[1]),
                   color=HEAD_COLOR, collider='box')
        self.snake_entities.insert(0, e)
        self.update_snake_positions()
        if nhead == self.food_pos:
            self.score += 1
            self.speed = max(0.015, self.speed - 0.0012)
            self.update_text()
            self.spawn_food()
            self.build_food()
        else:
            self.snake.pop()
            self.snake_entities.pop()
            self.update_snake_positions()

    def update_text(self):
        score_text.text = f'Score: {self.score}'


score_text = Text(text='Score: 0', position=(-0.6, 0.45), scale=1.5,
                  color=color.black, origin=('left', 'top'))
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2,
                 color=color.red, origin=('center', 'center'), visible=False)
win_text = Text(text='YOU WIN\nPress R to restart', position=(0, 0), scale=2,
                color=color.green, origin=('center', 'center'), visible=False)

game = SnakeGame()
game.over_text = over_text
game.win_text = win_text


def update():
    if game.game_over or game.won:
        if held_keys['r']:
            game.reset()
        return
    dx = dz = 0
    if keys['left'] or keys['a']:
        dx = -1
    if keys['right'] or keys['d']:
        dx = 1
    if keys['up'] or keys['w']:
        dz = 1
    if keys['down'] or keys['s']:
        dz = -1
    if dx or dz:
        if not (dx == -game.direction[0] and dz == -game.direction[1]):
            game.direction = (dx, dz)
    game.step()
    invoke(game.step, delay=game.speed)


camera.position = Vec3(18, 12, 18)
camera.look_at(Vec3(0, 1.5, 0))

app.run()
