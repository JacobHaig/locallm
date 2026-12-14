from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

def create_grid():
    for x in range(GRID_SIZE + 1):
        Entity(
            model='cube', scale=(0.05, 0.01, GRID_SIZE * CELL_SIZE),
            position=(x * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2, 0, 0),
            color=color.color(0, 0, 0.3), shader=lit_with_shadows_shader
        )
    for z in range(GRID_SIZE + 1):
        Entity(
            model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.05),
            position=(0, 0, z * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2),
            color=color.color(0, 0, 0.3), shader=lit_with_shadows_shader
        )

def create_border():
    half = GRID_SIZE * CELL_SIZE / 2
    wall_color = color.rgb(80, 80, 100)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.6, 0.3),
           position=(0, 0.3, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.6, 0.3),
           position=(0, 0.3, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, GRID_SIZE * CELL_SIZE + 0.5),
           position=(-half - 0.15, 0.3, 0), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, GRID_SIZE * CELL_SIZE + 0.5),
           position=(half + 0.15, 0.3, 0), color=wall_color, shader=lit_with_shadows_shader)

def grid_to_world(gx, gz):
    return Vec3(gx * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2, 0.35,
                gz * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        if hasattr(self, 'score_text'):
            self.score_text.enabled = False
        if hasattr(self, 'game_over_text'):
            self.game_over_text.enabled = False
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.5,
                               color=color.white, background=True)
        self.game_over_text = Text(text='', position=(0, 0), anchor='center',
                                   scale=2, color=color.red, background=True, enabled=False)

        for i, (gx, gz) in enumerate(self.snake):
            c = color.lerp(color.green, color.dark_green, i / max(len(self.snake) - 1, 1))
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                       position=grid_to_world(gx, gz), color=c, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=grid_to_world(*self.food_pos) + Vec3(0, 0.1, 0),
                                  color=color.red, shader=lit_with_shadows_shader)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        self.game_over_text.enabled = True

    def set_direction(self, d):
        if not self.game_over:
            opposite = (-self.direction[0], -self.direction[1])
            if d != opposite:
                self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.update_score()
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = grid_to_world(gx, gz)
            if i == 0:
                e.color = color.lime
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.8, CELL_SIZE * 0.95)
            else:
                t = i / max(len(self.snake) - 1, 1)
                e.color = color.lerp(color.green, color.dark_green, t)
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)

        if self.food_entity and not self.game_over:
            self.food_entity.y = 0.45 + sin(time.real_time * 3) * 0.15
            self.food_entity.rotation_y += time.dt * 90


def create_floor():
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
           position=(0, -0.05, 0), color=color.rgb(40, 60, 40),
           shader=lit_with_shadows_shader)

create_floor()
create_grid()
create_border()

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
        game.reset()

def update():
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0.0
        game.step()
    if not game.game_over and game.food_entity:
        game.food_entity.y = 0.45 + sin(time.real_time * 3) * 0.15
        game.food_entity.rotation_y += time.dt * 90

app.run()
