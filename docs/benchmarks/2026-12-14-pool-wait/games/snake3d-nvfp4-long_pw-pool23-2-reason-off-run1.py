from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.Color(40, 120, 40),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=color.Color(30, 100, 30))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=color.Color(30, 100, 30))

wall_color = color.Color(80, 80, 80)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2

for side in ['north', 'south', 'east', 'west']:
    if side == 'north':
        pos = (0, wall_h / 2, half + 0.25)
        scale = (GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5)
    elif side == 'south':
        pos = (0, wall_h / 2, -half - 0.25)
        scale = (GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5)
    elif side == 'east':
        pos = (half + 0.25, wall_h / 2, 0)
        scale = (0.5, wall_h, GRID_SIZE * CELL_SIZE + 1)
    else:
        pos = (-half - 0.25, wall_h / 2, 0)
        scale = (0.5, wall_h, GRID_SIZE * CELL_SIZE + 1)
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center', scale=3,
                      color=color.red, enabled=False)


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        game_over_text.enabled = False
        score_text.text = 'Score: 0'

        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        self.snake_entities = []

        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0

        for i, (x, y) in enumerate(self.snake):
            shade = max(100, 200 - i * 15)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, y),
                color=color.Color(50, shade, 50)
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(*self.food_pos),
            color=color.red
        )

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.45 + 0.1 * abs(sin(time.real_time * 3))

    def step(self):
        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_y)
        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(0, -10, 0),
                color=color.Color(50, 180, 50)
            )
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = self.grid_to_world(gx, gy)
            if i == 0:
                e.color = color.Color(30, 220, 30)
            else:
                shade = max(80, 200 - i * 5)
                e.color = color.Color(30, shade, 30)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update():
    game.update(time.dt)


app.run()
