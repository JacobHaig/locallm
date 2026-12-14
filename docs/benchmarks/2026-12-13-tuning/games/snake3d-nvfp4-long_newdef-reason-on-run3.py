from ursina import *
import random
import math
from collections import deque

GRID = 20


def grid_to_world(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
scene.color = color.rgb(15, 15, 25)

# ---------- Environment ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.rgb(35, 42, 60))

# subtle grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='plane', scale=(0.04, 1, GRID), position=(p, 0.01, 0),
           color=color.rgb(60, 70, 100))
    Entity(model='plane', scale=(GRID, 1, 0.04), position=(0, 0.01, p),
           color=color.rgb(60, 70, 100))

# walls
wall_color = color.rgb(90, 100, 140)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, GRID / 2), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, -GRID / 2), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(GRID / 2, 0.6, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-GRID / 2, 0.6, 0), color=wall_color)

# camera looking down at an angle
camera.position = (0, 26, -22)
camera.look_at(Vec3(0, 0, 1))


class SnakeGame:
    def __init__(self):
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2,
                               color=color.white)
        self.msg_text = Text(text='', position=(0, 0.25), origin=(0, 0),
                             scale=3, color=color.orange)
        self.snake_entities = []
        self.food = None
        self.new_game()

    # ---------- setup ----------
    def new_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.snake = deque([(10, 10), (9, 10), (8, 10)])
        for i, cell in enumerate(self.snake):
            c = color.rgb(120, 255, 140) if i == 0 else color.rgb(0, 190, 90)
            self.snake_entities.append(
                Entity(model='cube', scale=0.95, position=grid_to_world(*cell), color=c))

        self.direction = Vec2(1, 0)
        self.next_direction = Vec2(1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.msg_text.text = ''
        self.update_score_text()
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game('YOU WIN! Press R to play again')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=grid_to_world(*self.food_cell),
                           color=color.rgb(255, 60, 60))

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    # ---------- input ----------
    def set_direction(self, dx, dy):
        if self.game_over:
            return
        if dx == -self.direction.x and dy == -self.direction.y:
            return  # no 180-degree turns
        self.next_direction = Vec2(dx, dy)

    def end_game(self, message):
        self.game_over = True
        self.msg_text.text = message + '\nPress R to restart'

    # ---------- logic ----------
    def step(self):
        self.direction = self.next_direction
        hx, hy = self.snake[0]
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.y)

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game('GAME OVER! You hit a wall')
            return

        ate = (nx, ny) == self.food_cell
        body = list(self.snake) if ate else list(self.snake)[:-1]

        # self collision
        if (nx, ny) in body:
            self.end_game('GAME OVER! You hit yourself')
            return

        # new head
        if self.snake_entities:
            self.snake_entities[0].color = color.rgb(0, 190, 90)
        self.snake.appendleft((nx, ny))
        self.snake_entities.insert(0, Entity(model='cube', scale=0.95,
                                             position=grid_to_world(nx, ny),
                                             color=color.rgb(120, 255, 140)))

        if ate:
            self.score += 1
            self.update_score_text()
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            removed_cell = self.snake.pop()
            destroy(self.snake_entities.pop())

    def update(self):
        if not self.game_over:
            self.move_timer += time.dt
            interval = max(0.05, 0.16 - self.score * 0.003)  # speed increases
            if self.move_timer >= interval:
                self.move_timer = 0.0
                self.step()

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.scale = 0.8 + math.sin(time.real_time * 5) * 0.1


game = SnakeGame()


# ---------- global input ----------
def input(key):
    if key == 'r':
        game.new_game()
    elif key in ('up arrow', 'w'):
        game.set_direction(0, 1)
    elif key in ('down arrow', 's'):
        game.set_direction(0, -1)
    elif key in ('left arrow', 'a'):
        game.set_direction(-1, 0)
    elif key in ('right arrow', 'd'):
        game.set_direction(1, 0)


def update():
    game.update()


app.run()
