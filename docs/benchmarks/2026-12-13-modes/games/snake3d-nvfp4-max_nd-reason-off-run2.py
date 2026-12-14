from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0), direction=vec3(0.3, -1, 0.5))
AmbientLight(intensity=0.4)

# --- Ground ---
ground = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 45, 60),
    shader=lit_with_shadows_shader
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = (i - HALF) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03), y=0.01,
           position=(0, 0.01, pos), color=color.rgb(50, 65, 85))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE), y=0.01,
           position=(pos, 0.01, 0), color=color.rgb(50, 65, 85))

# Walls
wall_color = color.rgb(80, 120, 180)
wall_h = 0.5
wall_t = 0.2
for x, z, sx, sz in [
    (0, HALF * CELL_SIZE, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (0, -HALF * CELL_SIZE, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (HALF * CELL_SIZE, 0, wall_t, GRID_SIZE * CELL_SIZE),
    (-HALF * CELL_SIZE, 0, wall_t, GRID_SIZE * CELL_SIZE),
]:
    Entity(model='cube', scale=(sx, wall_h, sz), y=wall_h / 2,
           position=(x, 0, z), color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=4, color=color.red,
                      origin=(0, 0), anchor_v='center', anchor_h='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.orange,
                    origin=(0, 0), anchor_v='center', anchor_h='center', enabled=False)

# --- Game State ---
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

        self.snake = [(0, 0), (0, 1), (0, 2)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed_level = 1

        game_over_text.enabled = False
        restart_text.enabled = False

        self.create_snake_visuals()
        self.spawn_food()
        self.update_ui()

    def create_snake_visuals(self):
        for i, (x, z) in enumerate(self.snake):
            wx = (x - HALF + 0.5) * CELL_SIZE
            wz = (z - HALF + 0.5) * CELL_SIZE
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=(wx, CELL_SIZE * 0.45, wz),
                           color=color.rgb(0, 220, 80), shader=lit_with_shadows_shader)
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                           position=(wx, CELL_SIZE * 0.42, wz),
                           color=color.rgb(0, shade, 50), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        fx, fz = random.choice(free)
        wx = (fx - HALF + 0.5) * CELL_SIZE
        wz = (fz - HALF + 0.5) * CELL_SIZE
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(wx, CELL_SIZE * 0.5, wz),
                                  color=color.rgb(255, 60, 60), shader=lit_with_shadows_shader)
        self.food_pos = (fx, fz)

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        restart_text.enabled = True
        game_over_text.text = 'GAME OVER'
        score_text.text = f'Final Score: {self.score}'

    def get_speed(self):
        return max(0.06, self.base_speed - (self.speed_level - 1) * 0.015)

    def update(self, dt):
        if self.game_over:
            return

        # Animate food bobbing
        if self.food_entity:
            self.food_entity.y = CELL_SIZE * 0.5 + 0.1 * abs(sin(time.real_time * 3))
            self.food_entity.rotation_y += 90 * dt

        self.move_timer += dt
        speed = self.get_speed()
        if self.move_timer < speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_z))

        # Check food
        ate = False
        if (new_x, new_z) == self.food_pos:
            self.score += 10
            ate = True
            self.speed_level = 1 + self.score // 30
            self.update_ui()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_snake_visuals()

        if ate:
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            self.spawn_food()

    def update_snake_visuals(self):
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            wx = (self.snake[i][0] - HALF + 0.5) * CELL_SIZE
            wz = (self.snake[i][1] - HALF + 0.5) * CELL_SIZE
            shade = max(80, 200 - i * 5)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=(wx, CELL_SIZE * 0.42, wz),
                       color=color.rgb(0, shade, 50), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            wx = (x - HALF + 0.5) * CELL_SIZE
            wz = (z - HALF + 0.5) * CELL_SIZE
            if i == 0:
                self.snake_entities[i].position = (wx, CELL_SIZE * 0.45, wz)
                self.snake_entities[i].color = color.rgb(0, 220, 80)
            else:
                self.snake_entities[i].position = (wx, CELL_SIZE * 0.42, wz)
                shade = max(80, 200 - i * 5)
                self.snake_entities[i].color = color.rgb(0, shade, 50)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update():
    game.update(time.dt)


app.run()
