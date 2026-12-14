from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, -half - wall_t / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, half + wall_t / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_t / 2, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
       position=(half + wall_t / 2, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.2, color=color.gray,
                  font='Consolas')

game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.12), origin='center',
                    scale=1.5, color=color.orange, font='Consolas')

UP = (0, 1)
DOWN = (0, -1)
LEFT = (-1, 0)
RIGHT = (1, 0)

OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


class SnakeGame:
    def __init__(self):
        self.init()

    def init(self):
        self.snake_entities = []
        self.food_entity = None
        self.restart()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        game_over_text.text = ''
        restart_text.text = ''

        cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0.0
        self.game_over = False

        for i, (gx, gy) in enumerate(self.snake):
            shade = 0.7 if i == 0 else max(0.3, 0.7 - i * 0.015)
            c = color.from_hex('#00cc00' if i == 0 else '#009900')
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, gy),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_ui()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.win()
            return
        fx, fy = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(fx, fy),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.y = 0.5
        self.food_pos = (fx, fy)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.from_hex('#660000')

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_level = int((BASE_SPEED - self.speed) / SPEED_INCREMENT) + 1
        speed_text.text = f'Speed: {max(1, speed_level)}'

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if (nx, ny) in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, (nx, ny))

        ate = (nx, ny) == self.food_pos

        if ate:
            self.score += 10
            self.speed = max(MIN_SPEED, self.speed - SPEED_INCREMENT)
            self.spawn_food()
        else:
            old = self.snake.pop()
            idx = self.snake.index(old)
            if idx < len(self.snake_entities):
                self.snake_entities[idx].position = self.grid_to_world(*old)

        for i, (gx, gy) in enumerate(self.snake):
            if i < len(self.snake_entities):
                self.snake_entities[i].position = self.grid_to_world(gx, gy)

        if self.food_entity and not self.game_over:
            self.food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2

        self.update_ui()

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.step()


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != DOWN:
            game.next_direction = UP
    elif key in ('down arrow', 's'):
        if game.direction != UP:
            game.next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if game.direction != RIGHT:
            game.next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if game.direction != LEFT:
            game.next_direction = RIGHT


def update():
    game.update(time.dt)


app.run()
