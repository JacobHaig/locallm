from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_DECREASE = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 140, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 140, 50))

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 100, 100)
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, 0.5, z


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        global game_over_text
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.paused = False
        self.move_timer = 0

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake):
            wx, wy, wz = grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=(wx, wy, wz), color=color.rgb(0, 200, 0),
                           shader=snake_material)
            else:
                shade = max(0, 200 - i * 3)
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                           position=(wx, wy, wz), color=color.rgb(0, shade, 0),
                           shader=snake_material)
            self.snake_entities.append(e)

        self.food = None
        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.2f}'
        game_over_text.enabled = False
        game_over_text.text = ''

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            pos = random.choice(free)
            wx, wy, wz = grid_to_world(pos[0], pos[1])
            if self.food:
                destroy(self.food)
            self.food = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                               position=(wx, wy, wz), color=color.rgb(255, 50, 50),
                               shader=food_material)
            self.food_pos = pos

    def set_direction(self, d):
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d

    def update_snake(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_x = head_x + self.direction[0]
        new_z = head_z + self.direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = False
        if (new_x, new_z) == self.food_pos:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, self.speed - SPEED_DECREASE)
            speed_text.text = f'Speed: {self.speed:.2f}'

        if not ate:
            self.snake.pop()

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                wx, wy, wz = grid_to_world(self.snake[i][0], self.snake[i][1])
                e.position = (wx, wy, wz)

        if ate:
            wx, wy, wz = grid_to_world(self.snake[-1][0], self.snake[-1][1])
            shade = max(0, 200 - len(self.snake) * 3)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=(wx, wy, wz), color=color.rgb(0, shade, 0),
                       shader=snake_material)
            self.snake_entities.append(e)
            self.spawn_food()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True


game = SnakeGame()


def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.update_snake()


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


app.run()
