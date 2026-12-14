from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50),
        parent=floor
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50),
        parent=floor
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')

snake_entities = []
food_entity = None

UP = (0, 1)
DOWN = (0, -1)
LEFT = (-1, 0)
RIGHT = (1, 0)

OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        global snake_entities, food_entity, game_over_text, speed_text

        for e in snake_entities:
            destroy(e)
        snake_entities.clear()

        if food_entity:
            destroy(food_entity)
            food_entity = None

        game_over_text.text = ''
        self.score = 0
        self.game_over = False
        self.base_speed = 0.22
        self.move_timer = 0
        self.speed = self.base_speed
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.started = False

        cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx - i, cy) for i in range(3)]

        for i, (x, y) in enumerate(self.snake):
            wx, wz = self.grid_to_world(x, y)
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader
            )
            snake_entities.append(e)

        self.spawn_food()
        self.update_score()
        self.update_speed_text()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        global food_entity
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.win()
            return
        fx, fy = random.choice(free)
        wx, wz = self.grid_to_world(fx, fy)
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.5, wz),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def update_speed_text(self):
        speed_text.text = f'Speed: {self.speed:.2f}s'

    def set_direction(self, d):
        if d != OPPOSITE.get(self.direction):
            self.next_direction = d
            self.started = True

    def step(self):
        if self.game_over:
            return

        if not self.started:
            return

        self.direction = self.next_direction
        dx, dy = self.direction
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if (nx, ny) in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, (nx, ny))

        ate = False
        if food_entity and (nx, ny) == self.food_grid():
            ate = True

        if not ate:
            self.snake.pop()

        if ate:
            self.score += 1
            self.update_score()
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            self.update_speed_text()
            self.spawn_food()

        self.update_visuals()

    def food_grid(self):
        if not food_entity:
            return (-1, -1)
        wx = food_entity.x
        wz = food_entity.z
        gx = int(round(wx / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        gy = int(round(wz / CELL_SIZE + GRID_SIZE / 2 - 0.5))
        return (gx, gy)

    def update_visuals(self):
        global snake_entities

        while len(snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=SNAKE_COLOR,
                shader=lit_with_shadows_shader
            )
            snake_entities.append(e)

        while len(snake_entities) > len(self.snake):
            destroy(snake_entities[-1])
            snake_entities.pop()

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            snake_entities[i].position = (wx, CELL_SIZE * 0.45, wz)
            if i == 0:
                snake_entities[i].color = SNAKE_HEAD_COLOR
            else:
                t = i / max(len(self.snake) - 1, 1)
                r = int(0 + t * 20)
                g = int(200 - t * 100)
                b = int(0 + t * 20)
                snake_entities[i].color = color.rgb(r, g, b)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.color = color.red

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.color = color.lime


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)


def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()


if food_entity:
    food_entity.update = lambda: setattr(food_entity, 'y',
                                         CELL_SIZE * 0.5 + 0.15 * abs(
                                             math.sin(time.time() * 3)))

app.run()
