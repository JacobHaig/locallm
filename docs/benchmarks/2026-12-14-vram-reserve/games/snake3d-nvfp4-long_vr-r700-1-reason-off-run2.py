from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 200, 0)
snake_body_color = color.rgb(50, 180, 50)
food_color = color.rgb(255, 50, 50)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           y=-0.04, x=pos, color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           y=-0.04, z=pos, color=grid_line_color)

wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color,
           shader=lit_with_shadows_shader),
]

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False, font='VeraMono.ttf')

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0.0

        self.occupied = set(self.snake)

        center_x = (GRID_SIZE // 2 - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        center_z = (GRID_SIZE // 2 - GRID_SIZE / 2 + 0.5) * CELL_SIZE

        head = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(center_x, CELL_SIZE * 0.45, center_z),
            color=snake_head_color, shader=lit_with_shadows_shader
        )
        self.snake_entities.append(head)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in self.occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.end_game()
            return
        fx, fz = random.choice(free_cells)
        wx, wz = self.grid_to_world(fx, fz)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=food_color, shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fz)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0.0

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[-1]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.occupied:
            self.end_game()
            return

        self.snake.append((new_x, new_z))
        self.occupied.add((new_x, new_z))

        wx, wz = self.grid_to_world(new_x, new_z)

        if (new_x, new_z) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            old = self.snake.pop(0)
            self.occupied.discard(old)
            if len(self.snake_entities) > 0:
                old_entity = self.snake_entities.pop(0)
                destroy(old_entity)

        new_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, CELL_SIZE * 0.425, wz),
            color=snake_body_color, shader=lit_with_shadows_shader
        )
        self.snake_entities.append(new_entity)

        if len(self.snake_entities) > 0:
            self.snake_entities[-1].color = snake_head_color
            if len(self.snake_entities) > 1:
                self.snake_entities[-2].color = snake_body_color

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))

def update():
    game.update(time.dt)

app.run()
