from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2.0

# --- Scene ---
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)
window.exit_button.visible = False

camera.position = (0, 28, -22)
camera.rotation = (52, 0, 0)
camera.fov = 50

# --- Lighting ---
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

# --- Board ---
board = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.01, 0),
               color=color.rgb(30, 80, 30), shader=lit_with_shadows_shader)

# Grid lines
for i in range(GRID + 1):
    p = -HALF + i * CELL
    Entity(model='plane', scale=(0.03, 1, GRID), position=(p, 0.005, 0), color=color.rgb(40, 100, 40))
    Entity(model='plane', scale=(GRID, 1, 0.03), position=(0, 0.005, p), color=color.rgb(40, 100, 40))

# Walls
wall_h = 0.6
wall_c = color.rgb(80, 80, 100)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2, HALF + 0.25), color=wall_c, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2, -HALF - 0.25), color=wall_c, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(HALF + 0.25, wall_h / 2, 0), color=wall_c, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-HALF - 0.25, wall_h / 2, 0), color=wall_c, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), anchor=(1, 0.5), scale=1.2, color=color.rgb(200, 200, 100))

# --- Helpers ---
def grid_to_world(gx, gz):
    return (gx * CELL - HALF + CELL / 2, 0.5, gz * CELL - HALF + CELL / 2)

def make_snake_segment(pos):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), position=grid_to_world(*pos),
                  color=color.rgb(0, 200, 50), shader=lit_with_shadows_shader)

def make_head():
    return Entity(model='cube', scale=(0.95, 0.95, 0.95), color=color.rgb(0, 255, 80),
                  shader=lit_with_shadows_shader)

def make_food():
    return Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.rgb(255, 50, 50),
                  shader=lit_with_shadows_shader)

# --- Game State ---
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food_entity', None):
            destroy(self.food_entity)

        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx, cz - 1), (cx, cz - 2)]
        self.direction = (0, 1)  # +z
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.base_interval = 0.25
        self.move_interval = self.base_interval
        self.timer = 0.0

        self.snake_entities = []
        # Head
        head = make_head()
        head.position = grid_to_world(*self.snake[0])
        self.snake_entities.append(head)
        # Body
        for seg in self.snake[1:]:
            self.snake_entities.append(make_snake_segment(seg))

        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        if self.food_entity:
            self.food_entity.position = grid_to_world(*pos)
        else:
            self.food_entity = make_food()
            self.food_entity.position = grid_to_world(*pos)
        self.food_pos = pos

    def set_direction(self, d):
        # Prevent 180-degree reversal
        if (d[0] + self.direction[0], d[1] + self.direction[1]) == (0, 0):
            return
        self.next_direction = d

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        new_head = (nx, nz)

        # Self collision (check against all except tail which will move, unless growing)
        will_grow = (new_head == self.food_pos)
        check = self.snake if will_grow else self.snake[:-1]
        if new_head in check:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        if will_grow:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # Speed increases: decrease interval, min 0.06
            self.move_interval = max(0.06, self.base_interval - self.score * 0.008)
            speed_text.text = f'Speed: {self.score}'
            self.spawn_food()
            # Add new segment entity
            self.snake_entities.append(make_snake_segment(self.snake[-1]))
        else:
            self.snake.pop()

        # Update entity positions
        for i, seg in enumerate(self.snake):
            self.snake_entities[i].position = grid_to_world(*seg)

        # Pulse food
        if self.food_entity:
            self.food_entity.scale = (0.8, 0.8, 0.8)

    def update(self, dt):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()

game = Game()

# --- Input ---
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

def update():
    game.update(time.dt)

app.run()
