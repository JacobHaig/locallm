from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.color = color.rgb(20, 20, 35)

# ---------- Board ----------
floor = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               color=color.rgb(45, 55, 75), position=(0, 0, 0))

# checker pattern
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(CELL, 1, CELL),
                   position=cell_to_world(i, j) if False else (0,0,0),
                   color=color.rgb(55, 65, 85)) if False else None

def grid_to_world(ix, iy):
    return Vec3((ix - (GRID - 1) / 2) * CELL, 0.5, (iy - (GRID - 1) / 2) * CELL)

# checker tiles
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', scale=(CELL * 0.98, 1, CELL * 0.98),
                   position=(grid_to_world(i, j).x, 0.01, grid_to_world(i, j).z),
                   color=color.rgb(55, 65, 90))

# walls
wall_h = 1.0
wall_color = color.rgb(90, 110, 150)
half = GRID * CELL / 2
for pos, scale in [((0, wall_h/2,  half + 0.25), (GRID * CELL + 1, wall_h, 0.5)),
                   ((0, wall_h/2, -half - 0.25), (GRID * CELL + 1, wall_h, 0.5)),
                   (( half + 0.25, wall_h/2, 0), (0.5, wall_h, GRID * CELL + 1)),
                   ((-half - 0.25, wall_h/2, 0), (0.5, wall_h, GRID * CELL + 1))]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

# ---------- Camera ----------
camera.position = (0, 20, -16)
camera.rotation = (52, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
gameover_text = Text(text='', position=(0, 0.1), scale=3, color=color.rgb(255, 80, 80),
                     origin=(0, 0), enabled=False)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(0, -0.45), scale=1.4, color=color.gray, origin=(0, 0))

# ---------- Game state ----------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.step_time = 0.18
        # models
        for e in getattr(self, 'models', []):
            destroy(e)
        self.models = []
        for idx in range(len(self.snake)):
            m = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                       color=color.lime if idx == 0 else color.rgb(60, 200, 80))
            self.models.append(m)
        if getattr(self, 'food', None):
            destroy(self.food)
        self.food = Entity(model='cube', scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
                           color=color.rgb(255, 70, 70))
        self.spawn_food()
        score_text.text = 'Score: 0'
        gameover_text.enabled = False
        self.update_models()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            return
        c = random.choice(free)
        self.food.position = grid_to_world(c[0], c[1])

    def update_models(self):
        for i, (cell, m) in enumerate(zip(self.snake, self.models)):
            w = grid_to_world(cell[0], cell[1])
            m.position = w
            m.color = color.lime if i == 0 else color.rgb(60, 200, 80)

    def set_dir(self, d):
        # no 180-degree turns
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return
        self.pending = d

    def step(self):
        self.direction = self.pending
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.die()
            return

        grew = (nx, ny) == (self.food.x // 1 and (nx, ny)) if False else False
        food_cell = ((self.food.position.x / CELL) + (GRID - 1) / 2,
                     (self.food.position.z / CELL) + (GRID - 1) / 2)
        food_cell = (int(round(food_cell[0])), int(round(food_cell[1])))
        grew = (nx, ny) == food_cell

        # self collision (tail cell will move away unless growing)
        body = self.snake if grew else self.snake[:-1]
        if (nx, ny) in body:
            self.die()
            return

        self.snake.insert(0, (nx, ny))
        if grew:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # speed increases gradually
            self.step_time = max(0.06, 0.18 - self.score * 0.004)
            # add new segment model
            m = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                       color=color.rgb(60, 200, 80))
            self.models.append(m)
            self.spawn_food()
        else:
            self.snake.pop()
        self.update_models()

    def die(self):
        self.alive = False
        self.models[0].color = color.red
        gameover_text.text = 'GAME OVER\nPress R to restart'
        gameover_text.enabled = True


game = Game()

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        game.set_dir((0, 1))
    elif key in ('down arrow', 's'):
        game.set_dir((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_dir((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_dir((1, 0))
    elif key == 'r':
        game.reset()

# ---------- Update loop ----------
def update(dt):
    if not game.alive:
        return
    game.timer += dt
    if game.timer >= game.step_time:
        game.timer = 0
        game.step()
    # small food animation
    game.food.y = 0.5 + abs(sin(time.real_time * 4)) * 0.25
    game.food.rotation_y += dt * 90

app.run()
