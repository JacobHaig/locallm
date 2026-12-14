from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 2, 0.1, GRID_SIZE * CELL_SIZE + 2),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(10, 10)
)

grid_lines = []
offset = (GRID_SIZE - 1) * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos = -offset + i * CELL_SIZE - CELL_SIZE / 2
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, 0.02, 0.03),
           position=(0, 0.01, pos - CELL_SIZE / 2), color=color.from_hex('#1a3a1a'))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE + 1),
           position=(pos - CELL_SIZE / 2, 0.01, 0), color=color.from_hex('#1a3a1a'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.4),
       position=(0, wall_height / 2, half + 0.2), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.4),
       position=(0, wall_height / 2, -half - 0.2), color=wall_color)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.2, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.2, wall_height / 2, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gold,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0),
                    font='Consolas')

class SnakeGame:
    def __init__(self):
        self.snake_segments = []
        self.snake_models = []
        self.food = None
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.paused = False
        self.move_timer = 0
        self.level = 1
        self.init_game()

    def grid_to_world(self, gx, gy):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (x, 0.4, z)

    def init_game(self):
        for m in self.snake_models:
            destroy(m)
        self.snake_segments = []
        self.snake_models = []

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2

        for i in range(3):
            gx = start_x - i
            self.snake_segments.append((gx, start_y))
            world_pos = self.grid_to_world(gx, start_y)
            shade = 1.0 - i * 0.1
            c = color.from_hex('#00cc00') * shade
            m = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                       position=world_pos, color=color.lime if i == 0 else color.green,
                       texture='white_cube')
            self.snake_models.append(m)

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.move_timer = 0
        self.level = 1

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.text = ''
        restart_text.text = ''

        self.spawn_food()

    def spawn_food(self):
        if self.food:
            destroy(self.food)
            self.food = None

        occupied = set(self.snake_segments)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.end_game('YOU WIN!')
            return

        cell = random.choice(free_cells)
        world_pos = self.grid_to_world(cell[0], cell[1])
        self.food = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                           position=world_pos, color=color.red, texture='white_cube',
                           rotation=(0, 45, 0))
        self.food.grid_pos = cell

    def end_game(self, message='GAME OVER'):
        self.game_over = True
        game_over_text.text = message
        restart_text.text = 'Press R to restart'

    def move(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake_segments[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game('HIT THE WALL!')
            return

        if new_head in self.snake_segments:
            self.end_game('BIT YOURSELF!')
            return

        ate = False
        if self.food and new_head == self.food.grid_pos:
            ate = True

        self.snake_segments.insert(0, new_head)

        world_pos = self.grid_to_world(new_head[0], new_head[1])
        head_model = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                            position=world_pos, color=color.lime, texture='white_cube')
        self.snake_models.insert(0, head_model)

        if ate:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
            self.level = int((SPEED_START - self.speed) / SPEED_INCREMENT) + 1
            speed_text.text = f'Speed: {self.level}'
            self.spawn_food()
        else:
            self.snake_segments.pop()
            old_model = self.snake_models.pop()
            destroy(old_model)

        for i, m in enumerate(self.snake_models):
            pos = self.grid_to_world(self.snake_segments[i][0], self.snake_segments[i][1])
            m.position = pos
            if i == 0:
                m.color = color.lime
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                m.color = color.green * shade

        if self.food:
            self.food.rotation_y += 5
            bob = 0.4 + 0.1 * sin(time.real_time * 3)
            self.food.y = bob

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.move()

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.init_game()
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
    game.update()

app.run()
