from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_STEP = 0.004

def grid_pos(x, y):
    return Vec3((x - GRID / 2 + 0.5) * CELL, 0.5 * CELL, (y - GRID / 2 + 0.5) * CELL)

floor = Entity(
    model='cube', scale=(GRID * CELL, 0.1, GRID * CELL),
    y=-0.05, color=color.from_hex('#2d5a27'),
    texture='white_cube', texture_scale=(GRID, GRID)
)

wall_mat = color.from_hex('#5c4033')
wall_h = 1.0
for i in range(GRID + 1):
    Entity(model='cube', scale=(CELL, wall_h, 0.3),
           position=(grid_pos(0, i).x - CELL / 2, wall_h / 2, -GRID * CELL / 2),
           color=wall_mat)
    Entity(model='cube', scale=(CELL, wall_h, 0.3),
           position=(grid_pos(0, i).x - CELL / 2, wall_h / 2, GRID * CELL / 2),
           color=wall_mat)
    Entity(model='cube', scale=(0.3, wall_h, CELL),
           position=(-GRID * CELL / 2, wall_h / 2, grid_pos(i, 0).z - CELL / 2),
           color=wall_mat)
    Entity(model='cube', scale=(0.3, wall_h, CELL),
           position=(GRID * CELL / 2, wall_h / 2, grid_pos(i, 0).z - CELL / 2),
           color=wall_mat)

grid_lines = Entity(parent=floor)
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.04, 0.12, GRID * CELL),
           position=(-GRID * CELL / 2 + i * CELL, 0.01, 0),
           color=color.from_hex('#3a7a32'), parent=grid_lines)
    Entity(model='cube', scale=(GRID * CELL, 0.12, 0.04),
           position=(0, 0.01, -GRID * CELL / 2 + i * CELL),
           color=color.from_hex('#3a7a32'), parent=grid_lines)

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))

Direction = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.snake = [(GRID // 2 + i, GRID // 2) for i in range(3)]
        self.direction = 'right'
        self.next_direction = 'right'
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.timer = 0.0
        self.snake_entities = []
        cx = GRID // 2
        cy = GRID // 2
        for i, (sx, sy) in enumerate(self.snake):
            shade = max(0.4, 1.0 - i * 0.06)
            e = Entity(
                model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                position=grid_pos(sx, sy),
                color=color.from_hex('#22cc44').with_alpha(1),
                texture='white_cube'
            )
            e.color = lerp(color.black, color.from_hex('#22cc44'), shade)
            self.snake_entities.append(e)
            self.entities.append(e)
        self.food = None
        self.spawn_food()
        score_text.update_text()
        game_over_text.enabled = False
        game_over_text.text = ''

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.win()
            return
        fx, fy = random.choice(free)
        if self.food:
            destroy(self.food)
        self.food = Entity(
            model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
            position=grid_pos(fx, fy),
            color=color.red, texture='white_cube'
        )
        self.entities.append(self.food)
        self.food_y_base = self.food.y
        self.food_time = 0.0

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        if OPPOSITE.get(d) != self.direction:
            self.next_direction = d

    def update(self, dt):
        if self.game_over:
            return
        if self.food:
            self.food_time += dt
            self.food.y = self.food_y_base + 0.15 * abs(sin(self.food_time * 3))
            self.food.rotation_y += 90 * dt

        self.timer += dt
        if self.timer < self.speed:
            return
        self.timer -= self.speed

        self.direction = self.next_direction
        dx, dy = Direction[self.direction]
        hx, hy = self.snake[-1]
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.die()
            return
        if (nx, ny) in self.snake:
            self.die()
            return

        self.snake.append((nx, ny))
        new_e = Entity(
            model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
            position=grid_pos(nx, ny),
            color=color.from_hex('#22cc44'), texture='white_cube'
        )
        self.snake_entities.append(new_e)
        self.entities.append(new_e)

        if (nx, ny) == (int(self.food.x / CELL + GRID / 2 - 0.5),
                          int(self.food.z / CELL + GRID / 2 - 0.5)):
            self.score += 1
            self.grow_pending += 1
            self.speed = max(SPEED_MIN, self.speed - SPEED_STEP)
            score_text.update_text()
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            old = self.snake.pop(0)
            if self.snake_entities:
                e = self.snake_entities.pop(0)
                if e:
                    destroy(e)

        for i, e in enumerate(self.snake_entities):
            if e:
                shade = max(0.35, 1.0 - i * 0.04)
                e.color = lerp(color.black, color.from_hex('#22cc44'), shade)

    def die(self):
        self.game_over = True
        for e in self.snake_entities:
            if e:
                e.color = color.red
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True

game = SnakeGame()

score_text = Text(
    text='', position=(-0.85, 0.45), scale=1.5,
    color=color.white, origin=(-0.5, 0.5)
)
score_text.update_text = lambda: setattr(score_text, 'text', f'Score: {game.score}')
score_text.update_text()

game_over_text = Text(
    text='', position=(0, 0.05), scale=2,
    color=color.yellow, origin=(0, 0), anchor_v='center'
)
game_over_text.enabled = False

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    if key in ('up arrow', 'w'):
        game.set_direction('up')
    elif key in ('down arrow', 's'):
        game.set_direction('down')
    elif key in ('left arrow', 'a'):
        game.set_direction('left')
    elif key in ('right arrow', 'd'):
        game.set_direction('right')

def update():
    game.update(time.dt)

app.run()
