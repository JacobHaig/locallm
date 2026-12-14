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
DirectionalLight(y=10, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.5)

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
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

UP = (0, 0, 1)
DOWN = (0, 0, -1)
LEFT = (-1, 0, 0)
RIGHT = (1, 0, 0)

OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.init()

    def init(self):
        self.game_over = False
        self.score = 0
        self.base_speed = 0.18
        self.move_interval = self.base_speed
        self.move_timer = 0.0
        self.direction = RIGHT
        self.next_direction = RIGHT

        center = GRID_SIZE // 2
        self.snake = [(center, center), (center - 1, center), (center - 2, center)]

        self.clear_entities()
        self.build_snake()
        self.spawn_food()
        self.update_score()
        self.update_speed_display()
        game_over_text.enabled = False

    def clear_entities(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def build_snake(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i == 0:
                c = SNAKE_HEAD_COLOR
                s = CELL_SIZE * 0.9
            else:
                c = SNAKE_COLOR
                s = CELL_SIZE * 0.85
            e = Entity(
                model='cube',
                position=(wx, s / 2, wz),
                scale=(s, s, s),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        wx, wz = self.grid_to_world(*pos)
        s = CELL_SIZE * 0.7
        self.food_pos = pos
        self.food_entity = Entity(
            model='cube',
            position=(wx, s / 2 + 0.1, wz),
            scale=(s, s, s),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def update_speed_display(self):
        speed_text.text = f'Speed: {self.move_interval:.2f}s'

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        if OPPOSITE.get(d) != self.direction:
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hy = self.snake[0]
        dx, dy, _ = self.direction
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.die()
            return

        if (nx, ny) in self.snake[1:]:
            self.die()
            return

        self.snake.insert(0, (nx, ny))

        if (nx, ny) == self.food_pos:
            self.score += 10
            self.update_score()
            self.move_interval = max(0.06, self.base_speed - self.score * 0.003)
            self.update_speed_display()
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            s = CELL_SIZE * 0.85
            e = Entity(
                model='cube',
                scale=(s, s, s),
                color=SNAKE_COLOR,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            e = self.snake_entities[i]
            if i == 0:
                e.color = SNAKE_HEAD_COLOR
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                e.color = SNAKE_COLOR
                e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
            e.position = (wx, e.scale[1] / 2, wz)

        if self.food_entity:
            s = CELL_SIZE * 0.7
            self.food_entity.scale = (s, s, s)


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)
    elif key == 'r':
        game.init()


def update(dt):
    if game.game_over:
        return
    game.move_timer += dt
    if game.move_timer >= game.move_interval:
        game.move_timer = 0.0
        game.step()


app.run()
