from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
BASE_SPEED = 0.18
SPEED_INCREMENT = 0.002
MIN_SPEED = 0.06

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 130, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=2, color=color.orange, visible=False)

Direction = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.direction = 'up'
        self.next_direction = 'up'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED
        self.snake = []
        self.occupied = set()
        self.init_game()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def init_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        self.occupied = set()
        self.direction = 'up'
        self.next_direction = 'up'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            gy = start_y - i
            self.snake.append((start_x, gy))
            self.occupied.add((start_x, gy))

        for gx, gy in self.snake:
            wx, wz = self.grid_to_world(gx, gy)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(wx, CELL_SIZE * 0.45, wz), color=SNAKE_COLOR,
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.snake_entities[0].color = color.rgb(0, 200, 0)

        score_text.text = 'Score: 0'
        game_over_text.visible = False
        restart_text.visible = False

        self.spawn_food()

    def spawn_food(self):
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in self.occupied:
                    free_cells.append((x, y))
        if free_cells:
            fx, fy = random.choice(free_cells)
            wx, wz = self.grid_to_world(fx, fy)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                      position=(wx, CELL_SIZE * 0.35, wz), color=FOOD_COLOR,
                                      shader=lit_with_shadows_shader)
            self.food_pos = (fx, fy)

    def set_direction(self, new_dir):
        if new_dir != OPPOSITE.get(self.direction):
            self.next_direction = new_dir

    def update(self, time_delta):
        if self.game_over:
            return

        self.move_timer += time_delta
        if self.move_timer < self.current_speed:
            return

        self.move_timer = 0
        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = Direction[self.direction]
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.occupied:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_y))
        self.occupied.add((new_x, new_y))

        ate = False
        if hasattr(self, 'food_pos') and (new_x, new_y) == self.food_pos:
            self.score += 10
            ate = True
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)

        if not ate:
            tail = self.snake.pop()
            self.occupied.discard(tail)

        self.update_visuals()

        if ate:
            self.spawn_food()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       color=SNAKE_COLOR, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            self.snake_entities[i].position = (wx, CELL_SIZE * 0.45, wz)
            if i == 0:
                self.snake_entities[i].color = color.rgb(0, 200, 0)
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                self.snake_entities[i].color = color.rgb(int(50 * shade), int(220 * shade), int(50 * shade))

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.visible = True

    def restart(self):
        self.init_game()


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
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
