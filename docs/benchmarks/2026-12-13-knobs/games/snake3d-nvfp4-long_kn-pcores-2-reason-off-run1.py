from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

# Lighting
DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = (i - HALF) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.04),
           y=0.01, z=pos, color=color.rgb(50, 110, 50))
    Entity(model='cube', scale=(0.04, 0.02, GRID_SIZE * CELL_SIZE),
           y=0.01, x=pos, color=color.rgb(50, 110, 50))

# Walls
wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
wall_t = 0.3
for x, z, sx, sz in [
    (0, HALF * CELL_SIZE, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (0, -HALF * CELL_SIZE, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (HALF * CELL_SIZE, 0, wall_t, GRID_SIZE * CELL_SIZE),
    (-HALF * CELL_SIZE, 0, wall_t, GRID_SIZE * CELL_SIZE),
]:
    Entity(model='cube', scale=(sx, wall_h, sz), y=wall_h / 2,
           x=x, z=z, color=wall_color, shader=lit_with_shadows_shader,
           collider='box')

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2,
                  color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin=(0, 0), font='Consolas')

# --- Helpers ---
def grid_to_world(gx, gz):
    return ((gx - HALF + 0.5) * CELL_SIZE, 0.4, (gz - HALF + 0.5) * CELL_SIZE)

def in_bounds(gx, gz):
    return 0 <= gx < GRID_SIZE and 0 <= gz < GRID_SIZE

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        for e in self.snake_entities:
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)

        self.snake_entities = []
        self.food_entity = None
        self.game_over = False
        self.score = 0
        self.base_speed = 5.0
        self.speed = self.base_speed
        self.move_timer = 0
        self.interval = 1.0 / self.speed

        # Snake starts at center, length 3, moving right
        cx, cz = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        # Create snake head entity
        self.create_snake_visuals()
        self.spawn_food()
        self.update_ui()
        game_over_text.text = ''
        restart_text.text = ''

    def create_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            wx, wy, wz = grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.8, 0.9),
                           position=(wx, wy, wz),
                           color=color.rgb(0, 200, 50),
                           shader=lit_with_shadows_shader,
                           collider='box')
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(model='cube', scale=(0.85, 0.7, 0.85),
                           position=(wx, wy, wz),
                           color=color.rgb(0, shade, 30),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        fx, fz = random.choice(free)
        wx, wy, wz = grid_to_world(fx, fz)
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                                  position=(wx, wy + 0.1, wz),
                                  color=color.red,
                                  shader=lit_with_shadows_shader)
        self.food_pos = (fx, fz)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.1f}'

    def set_direction(self, d):
        # Prevent reversing
        if (d[0] + self.direction[0], d[1] + self.direction[1]) == (0, 0):
            return
        self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # Wall collision
        if not in_bounds(nx, nz):
            self.die()
            return

        # Self collision (exclude tail which will move)
        new_snake = [(nx, nz)] + self.snake[:-1]
        if (nx, nz) in self.snake[:-1]:
            self.die()
            return

        # Move
        self.snake = new_snake

        # Eat food?
        if (nx, nz) == self.food_pos:
            self.score += 10
            # Grow: add a segment (duplicate last)
            self.snake.append(self.snake[-1])
            # Increase speed
            self.speed = min(15.0, self.base_speed + self.score * 0.05)
            self.interval = 1.0 / self.speed
            self.update_ui()
            self.spawn_food()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Remove excess entities if any
        while len(self.snake_entities) < len(self.snake):
            last = self.snake[-1]
            wx, wy, wz = grid_to_world(*last)
            e = Entity(model='cube', scale=(0.85, 0.7, 0.85),
                       position=(wx, wy, wz),
                       color=color.rgb(0, 100, 30),
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i >= len(self.snake):
                break
            gx, gz = self.snake[i]
            wx, wy, wz = grid_to_world(gx, gz)
            e.position = (wx, wy, wz)
            if i == 0:
                e.color = color.rgb(0, 200, 50)
            else:
                shade = max(80, 200 - i * 5)
                e.color = color.rgb(0, shade, 30)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        # Flash head red
        if self.snake_entities:
            self.snake_entities[0].color = color.red

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.interval:
            self.move_timer -= self.interval
            self.step()

game = SnakeGame()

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

# --- Update ---
def update():
    game.update()
    # Rotate food for visual flair
    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += 90 * time.dt

app.run()
