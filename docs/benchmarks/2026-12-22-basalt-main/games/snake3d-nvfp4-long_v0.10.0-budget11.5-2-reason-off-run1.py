from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(
    parent=floor,
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 0.2, 0.15, GRID_SIZE * CELL_SIZE + 0.2),
    position=(0, -0.1, 0),
    color=color.from_hex('#1a3a17')
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.from_hex('#8B4513')

walls = []
wall_positions = [
    ((0, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scl in wall_positions:
    w = Entity(model='cube', position=pos, scale=scl, color=wall_color, shader=lit_with_shadows_shader)
    walls.append(w)

for i in range(1, GRID_SIZE):
    offset = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02), position=(0, 0.01, offset), color=color.from_hex('#3a6b33'))
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE), position=(offset, 0.01, 0), color=color.from_hex('#3a6b33'))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, anchor='center', visible=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.move_interval = 1.0 / self.speed

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))

        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            world_x, world_z = self.grid_to_world(x, z)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                           position=(world_x, CELL_SIZE * 0.35, world_z),
                           color=color.from_hex('#00cc00'), shader=lit_with_shadows_shader)
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                c = color.from_hex('#00cc00')
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                           position=(world_x, CELL_SIZE * 0.3, world_z),
                           color=color.rgb(int(c[0] * shade), int(c[1] * shade), int(c[2] * shade)),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.food = None
        self.food_entity = None
        self.spawn_food()
        self.update_score()

    def grid_to_world(self, gx, gz):
        world_x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        world_z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return world_x, world_z

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free_cells:
            self.end_game()
            return
        self.food = random.choice(free_cells)
        world_x, world_z = self.grid_to_world(*self.food)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(world_x, CELL_SIZE * 0.5, world_z),
                                  color=color.red, shader=lit_with_shadows_shader)

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.1f}'

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.visible = True

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.move_interval:
            return
        self.move_timer = 0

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
        if self.food and (new_x, new_z) == self.food:
            ate = True
            self.score += 10
            self.speed = min(MAX_SPEED, self.speed + SPEED_INCREMENT)
            self.move_interval = 1.0 / self.speed
            self.update_score()
            self.spawn_food()

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            shade = max(0.3, 1.0 - i * 0.03)
            c = color.from_hex('#00cc00')
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                       position=(0, -10, 0),
                       color=color.rgb(int(c[0] * shade), int(c[1] * shade), int(c[2] * shade)),
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            world_x, world_z = self.grid_to_world(gx, gz)
            if i == 0:
                self.snake_entities[i].position = (world_x, CELL_SIZE * 0.35, world_z)
                self.snake_entities[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
            else:
                self.snake_entities[i].position = (world_x, CELL_SIZE * 0.3, world_z)

        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = CELL_SIZE * 0.5 + 0.1 * sin(time.time * 3)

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
        for e in game.snake_entities:
            if e:
                destroy(e)
        if game.food_entity:
            destroy(game.food_entity)
        game_over_text.visible = False
        game.restart()

def update():
    game.update()

app.run()
