from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle
camera.position = (0, 18, 15)
camera.rotation = (52, 0, 0)

# Lighting
light = DirectionalLight()
light.rotation = (50, -25, 0)

def to_world(x, z):
    """Convert grid cell to world position."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

# Board
board = Entity(model='square', scale=(GRID, GRID), rotation_x=90,
               y=0, color=color.dark_gray, texture_scale=(GRID, GRID))

# Boundary walls
wall_color = color.gray
for i in range(GRID):
    Entity(model='cube', position=to_world(i, -1) + Vec3(0, 0, -0.05), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=to_world(i, GRID) + Vec3(0, 0, 0.05), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=to_world(-1, i) + Vec3(-0.05, 0, 0), scale=(1, 1, 1), color=wall_color)
    Entity(model='cube', position=to_world(GRID, i) + Vec3(0.05, 0, 0), scale=(1, 1, 1), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.0, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0), scale=2.5, color=color.red, visible=False)

KEY_MAP = {
    'up': (0, 1), 'down': (0, -1),
    'w': (0, 1), 's': (0, -1),
    'left': (-1, 0), 'right': (1, 0),
    'a': (-1, 0), 'd': (1, 0),
}

class SnakeGame:
    def __init__(self):
        self.entities = []
        self.snake = [(5, 10), (4, 10), (3, 10)]  # head first
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.alive = True
        self.food_pos = None
        for cell in self.snake:
            e = Entity(model='cube', position=to_world(*cell),
                       scale=(0.9, 0.9, 0.9), color=color.azure)
            self.entities.append(e)
        self.entities[0].color = color.lime
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
        self.spawn_food()
        score_text.text = 'Score: 0'

    @property
    def interval(self):
        # speed increases gradually as score grows
        return max(0.08, 0.25 - self.score * 0.01)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        self.food_pos = random.choice(free)
        self.food.position = to_world(*self.food_pos)

    def turn(self, key):
        if not self.alive or key not in KEY_MAP:
            return
        nd = KEY_MAP[key]
        # disallow reversing directly into yourself
        if nd[0] + self.direction[0] == 0 and nd[1] + self.direction[1] == 0:
            return
        self.pending = nd

    def step(self):
        self.direction = self.pending
        head = self.snake[0]
        nh = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall collision
        if nh[0] < 0 or nh[0] >= GRID or nh[1] < 0 or nh[1] >= GRID:
            self.game_over()
            return

        # self collision
        if nh in self.snake:
            self.game_over()
            return

        eat = (nh == self.food_pos)
        self.snake.insert(0, nh)
        e = Entity(model='cube', position=to_world(*nh),
                   scale=(0.9, 0.9, 0.9), color=color.azure)
        self.entities.insert(0, e)

        if eat:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.entities.pop())

        self.entities[0].color = color.lime
        if len(self.entities) > 1:
            self.entities[1].color = color.azure

    def game_over(self):
        self.alive = False
        destroy(self.food)
        for e in self.entities:
            e.color = color.red
        game_over_text.text = f'Game Over!\nScore: {self.score}\nPress R to restart'
        game_over_text.visible = True

    def restart(self):
        global game
        for e in self.entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        game = SnakeGame()
        game_over_text.visible = False

game = SnakeGame()

def input(key):
    game.turn(key)
    if key == 'r' and not game.alive:
        game.restart()

def update():
    if game.alive:
        game.timer += time.dt
        if game.timer >= game.interval:
            game.timer = 0.0
            game.step()
    # spin the food for flair
    if game.alive:
        game.food.rotation_y += time.dt * 120

app.run()
