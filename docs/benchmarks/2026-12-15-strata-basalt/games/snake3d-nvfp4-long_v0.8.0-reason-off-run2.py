from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_DECREASE = 0.008

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID * CELL, 0.1, GRID * CELL),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID, GRID)
)

wall_color = color.from_hex('#8B4513')
for i in range(GRID + 1):
    Entity(model='cube', scale=(GRID * CELL + 0.4, 0.5, 0.2),
           y=0.2, z=(i - GRID // 2) * CELL,
           color=wall_color, parent=board)
    Entity(model='cube', scale=(0.2, 0.5, GRID * CELL + 0.4),
           y=0.2, x=(i - GRID // 2) * CELL,
           color=wall_color, parent=board)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.clear()
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.move_timer = 0
        mid = GRID // 2
        self.snake = [(mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]
        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            c = color.from_hex('#00cc00') if i == 0 else color.from_hex('#009900')
            e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.6, CELL * 0.9),
                       position=self.grid_to_world(x, y), y=0.3, color=c)
            self.snake_entities.append(e)
        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

    def grid_to_world(self, gx, gy):
        return ((gx - GRID // 2 + 0.5) * CELL, 0.3, (gy - GRID // 2 + 0.5) * CELL)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_pos = pos
        self.food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                                  position=self.grid_to_world(*pos), y=0.35,
                                  color=color.red, rotation_y=45)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0
        self.direction = self.pending_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        if (new_head[0] < 0 or new_head[0] >= GRID or
                new_head[1] < 0 or new_head[1] >= GRID):
            self.end_game()
            return
        if new_head in self.snake[1:]:
            self.end_game()
            return
        self.snake.insert(0, new_head)
        e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.6, CELL * 0.9),
                   position=self.grid_to_world(*new_head), y=0.3,
                   color=color.from_hex('#009900'))
        self.snake_entities.append(e)
        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, self.speed - SPEED_DECREASE)
            self.spawn_food()
        else:
            old = self.snake.pop()
            destroy(self.snake_entities.pop())

    def set_direction(self, d):
        if self.game_over:
            return
        opposite = (-d[0], -d[1])
        if d != opposite:
            self.pending_direction = d

game = SnakeGame()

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
        game.restart()

def update(dt):
    game.update(dt)

app.run()
