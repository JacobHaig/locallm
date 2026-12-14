from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
editor_camera = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# --- Ground ---
ground = Entity(
    model='plane',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.5, 0),
    color=color.rgb(30, 80, 50),
    shader=lit_with_shadows_shader,
    collider='box'
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.02), position=(0, 0.01, pos), color=color.rgb(50, 120, 70))
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE), position=(pos, 0.01, 0), color=color.rgb(50, 120, 70))

# Walls
wall_color = color.rgb(100, 60, 40)
wall_h = 0.8
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, -HALF - 0.25), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, HALF + 0.25), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE + 1), position=(-HALF - 0.25, wall_h / 2 - 0.5, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE + 1), position=(HALF + 0.25, wall_h / 2 - 0.5, 0), color=wall_color, shader=lit_with_shadows_shader)

# --- Lighting ---
DirectionalLight(y=-2, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.3)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=2.5, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5, color=color.yellow, origin=(0, 0), enabled=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        # Clear existing
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(HALF, 0), (HALF - 1, 0), (HALF - 2, 0)]
        self.direction = (1, 0)  # moving right
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed_level = 1

        game_over_text.enabled = False
        restart_text.enabled = False

        # Create snake body
        for i, (x, z) in enumerate(self.snake):
            wx = x - HALF + 0.5
            wz = z - HALF + 0.5
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=(wx, 0, wz), color=color.rgb(0, 200, 0), shader=lit_with_shadows_shader)
            else:
                shade = max(100, 200 - i * 5)
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, 0, wz), color=color.rgb(0, shade, 0), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_ui()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        pos = random.choice(free)
        wx = pos[0] - HALF + 0.5
        wz = pos[1] - HALF + 0.5
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.3, wz), color=color.red, shader=lit_with_shadows_shader)
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def set_direction(self, new_dir):
        # Prevent reversing
        if (new_dir[0] + self.direction[0] == 0 and new_dir[1] + self.direction[1] == 0):
            return
        self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.die()
            return

        # Self collision
        if new_head in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food_pos:
            self.score += 10
            ate = True
            self.speed_level = 1 + self.score // 50
            self.update_ui()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

        if ate:
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            self.spawn_food()

    def update_visuals(self):
        # Remove extra entities if snake shrank (shouldn't happen but safety)
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            wx = self.snake[i][0] - HALF + 0.5
            wz = self.snake[i][1] - HALF + 0.5
            e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, 0, wz), color=color.rgb(0, 150, 0), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            wx = x - HALF + 0.5
            wz = z - HALF + 0.5
            e = self.snake_entities[i]
            e.position = (wx, 0, wz)
            if i == 0:
                e.color = color.rgb(0, 220, 0)
                e.scale = (0.9, 0.9, 0.9)
            else:
                shade = max(80, 180 - i * 3)
                e.color = color.rgb(0, shade, 0)
                e.scale = (0.85, 0.85, 0.85)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 50, 50)


game = SnakeGame()

# --- Input ---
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


# --- Game Loop ---
def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    speed = max(0.05, game.base_speed - game.speed_level * 0.015)
    if game.move_timer >= speed:
        game.move_timer = 0
        game.step()

    # Rotate food for visual flair
    if game.food_entity:
        game.food_entity.rotation_y += time.dt * 90


app.run()
