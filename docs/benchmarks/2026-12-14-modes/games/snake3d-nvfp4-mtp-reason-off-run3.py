from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity.model = Mesh()
Entity.shader = lit_with_shadows_shader

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 0.4, 0.15, GRID_SIZE * CELL_SIZE + 0.4),
    position=(0, -0.12, 0),
    color=color.rgb(20, 60, 20)
)

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 140, 50))
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 140, 50))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

for x, z, sx, sz in [
    (0, half + wall_thickness/2, GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_thickness),
    (0, -half - wall_thickness/2, GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_thickness),
    (half + wall_thickness/2, 0, wall_thickness, GRID_SIZE * CELL_SIZE),
    (-half - wall_thickness/2, 0, wall_thickness, GRID_SIZE * CELL_SIZE)
]:
    Entity(model='cube', scale=(sx, wall_height, sz),
           position=(x, wall_height/2, z), color=color.rgb(100, 60, 30))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake_entities = []
        self.food_entity = None
        self.game_over = False
        self.paused = False
        self.score = 0
        self.move_timer = 0
        self.speed = BASE_SPEED

        center = GRID_SIZE // 2
        self.snake = [(center, center), (center - 1, center), (center - 2, center)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.update_visuals()
        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.5, wz)

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=pos, color=color.rgb(0, 200, 0))
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                           position=pos, color=color.rgb(0, shade, 0))
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        self.food_pos = pos
        if self.food_entity:
            destroy(self.food_entity)
        world_pos = self.grid_to_world(*pos)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(world_pos[0], 0.5, world_pos[2]),
                                  color=color.rgb(220, 30, 30))

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        if (new_x, new_z) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update():
    game.update()

app.run()
