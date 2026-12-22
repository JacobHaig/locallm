from ursina import *
import random
import math

GRID = 20
START_INTERVAL = 0.18
MIN_INTERVAL = 0.06

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

DirectionalLight(y=30, rotations=[50, -30, 0], color=color.color(0, 0, 0.8))
AmbientLight(color=color.color(0, 0, 0.6))

camera.position = (0, 26, -22)
camera.rotation_x = 55
camera.fov = 55

floor = Entity(model='plane', scale=(GRID, GRID), y=0, color=color.rgb(45, 95, 45))

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(GRID + 0.02, 0.02, 0.03), position=(0, 0.02, p), color=color.rgb(30, 70, 30))
    Entity(model='cube', scale=(0.03, 0.02, GRID + 0.02), position=(p, 0.02, 0), color=color.rgb(30, 70, 30))

wall_h = 1.0
for x, z, sx, sz in [(0, -GRID/2 - 0.25, GRID + 1, 0.5),
                     (0,  GRID/2 + 0.25, GRID + 1, 0.5),
                     (-GRID/2 - 0.25, 0, 0.5, GRID + 1),
                     ( GRID/2 + 0.25, 0, 0.5, GRID + 1)]:
    Entity(model='cube', scale=(sx, wall_h, sz), position=(x, wall_h / 2, z), color=color.rgb(90, 90, 110))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
msg_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=2.2, color=color.red)


def cell_to_world(gx, gy):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


food = Entity(model='cube', scale=0.8, color=color.red)


class Game:
    def __init__(self):
        self.segment_entities = []
        self.reset()

    def reset(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        self.snake = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.pending = None
        self.dead = False
        self.timer = 0.0
        self.score = 0
        score_text.text = 'Score: 0'
        msg_text.text = ''
        self.spawn_food()
        self.sync_visuals()

    def interval(self):
        return max(MIN_INTERVAL, START_INTERVAL - self.score * 0.006)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.dead = True
            msg_text.text = 'You WIN! Press R to play again'
            return
        self.food_cell = random.choice(free)
        food.position = cell_to_world(*self.food_cell)
        food.enabled = True

    def set_direction(self, d):
        if self.dead:
            return
        current = self.pending if self.pending else self.direction
        if d[0] == -current[0] and d[1] == -current[1]:
            return
        self.pending = d

    def sync_visuals(self):
        while len(self.segment_entities) < len(self.snake):
            e = Entity(model='cube', scale=0.9)
            self.segment_entities.append(e)
        while len(self.segment_entities) > len(self.snake):
            destroy(self.segment_entities.pop())
        for i, (e, (gx, gy)) in enumerate(zip(self.segment_entities, self.snake)):
            e.position = cell_to_world(gx, gy)
            e.color = color.lime if i == 0 else color.green

    def game_over(self):
        self.dead = True
        msg_text.text = 'GAME OVER - Press R to restart'
        for e in self.segment_entities:
            e.color = color.rgb(200, 50, 50)

    def step(self):
        if self.pending:
            self.direction = self.pending
            self.pending = None
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]
        if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in self.snake:
            self.game_over()
            return
        self.snake.insert(0, (nx, ny))
        if (nx, ny) == self.food_cell:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()
        self.sync_visuals()


game = Game()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.reset()


def update():
    food.rotation_y += 90 * time.dt
    food.y = 0.5 + math.sin(time.time() * 4) * 0.15
    if not game.dead:
        game.timer += time.dt
        if game.timer >= game.interval():
            game.timer = 0
            game.step()


app.run()
