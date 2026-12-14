from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
GAME_OVER_COLOR = color.rgb(20, 20, 20)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

class Game:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake.append((start_x, start_y))
        self.snake.append((start_x - 1, start_y))
        self.snake.append((start_x - 2, start_y))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        self.spawn_food()
        self.update_score_text()
        self.update_game_over_text()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            self.food = random.choice(free_cells)
        else:
            self.food = None

    def update_score_text(self):
        score_text.text = f'Score: {self.score}'

    def update_game_over_text(self):
        if self.game_over:
            game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
            game_over_text.enabled = True
        else:
            game_over_text.enabled = False

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.game_over = True
            self.update_game_over_text()
            return

        # Check self collision
        if new_head in self.snake:
            self.game_over = True
            self.update_game_over_text()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food:
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.update_score_text()
            self.spawn_food()
        else:
            self.snake.pop()

    def update(self, time_elapsed):
        if self.game_over:
            return

        self.move_timer += time_elapsed
        interval = 1.0 / self.speed

        while self.move_timer >= interval:
            self.move_timer -= interval
            self.step()
            if self.game_over:
                break

        update_snake_visuals()


def grid_to_world(gx, gy):
    """Convert grid coordinates to world position (centered on origin)."""
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wy = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wy


# --- Build the scene ---

# Floor
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines (subtle)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 100, 50)
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
        color=color.rgb(50, 100, 50)
    )

# Walls
wall_height = 0.5
wall_thickness = 0.2
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', position=(0, wall_height/2, half + wall_thickness/2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_height, wall_thickness),
           color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height/2, -half - wall_thickness/2),
           scale=(GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_height, wall_thickness),
           color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + wall_thickness/2, wall_height/2, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=WALL_COLOR, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - wall_thickness/2, wall_height/2, 0),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           color=WALL_COLOR, shader=lit_with_shadows_shader),
]

# Snake body segments (pool)
MAX_SEGMENTS = GRID_SIZE * GRID_SIZE
snake_segments = []
for i in range(MAX_SEGMENTS):
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
        shader=lit_with_shadows_shader,
        cast_shadows=True
    )
    seg.enabled = False
    snake_segments.append(seg)

# Head entity (slightly different look)
head_entity = Entity(
    model='cube',
    scale=(CELL_SIZE * 0.95, CELL_SIZE * 0.7, CELL_SIZE * 0.95),
    color=color.rgb(0, 200, 0),
    shader=lit_with_shadows_shader,
    cast_shadows=True
)

# Food entity
food_entity = Entity(
    model='cube',
    scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
    color=FOOD_COLOR,
    shader=lit_with_shadows_shader,
    cast_shadows=True
)

# Camera
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# Lighting
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    anchor='center',
    scale=3,
    color=color.red,
    enabled=False
)

# Instructions text
instructions = Text(
    text='Arrow Keys / WASD to move',
    position=(-0.85, -0.45),
    scale=1.2,
    color=color.rgb(200, 200, 200)
)


def update_snake_visuals():
    """Update 3D entities to match game state."""
    # Update head
    hx, hy = grid_to_world(game.snake[0][0], game.snake[0][1])
    head_entity.position = (hx, CELL_SIZE * 0.35, hy)

    # Update body
    for i in range(1, len(game.snake)):
        seg = snake_segments[i - 1]
        seg.enabled = True
        sx, sy = grid_to_world(game.snake[i][0], game.snake[i][1])
        seg.position = (sx, CELL_SIZE * 0.3, sy)
        # Gradient color for body
        t = i / max(len(game.snake), 1)
        g = int(180 * (1 - t * 0.5))
        seg.color = color.rgb(0, g, 0)

    # Hide unused segments
    for i in range(len(game.snake) - 1, MAX_SEGMENTS):
        snake_segments[i].enabled = False

    # Update food
    if game.food:
        fx, fy = grid_to_world(game.food[0], game.food[1])
        food_entity.position = (fx, CELL_SIZE * 0.4, fy)
        food_entity.enabled = True
    else:
        food_entity.enabled = False


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
            update_snake_visuals()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


# Initialize game
game = Game()
update_snake_visuals()

# Food bobbing animation
def animate_food():
    if food_entity.enabled:
        food_entity.y = CELL_SIZE * 0.4 + sin(time.real_time * 3) * 0.15
        food_entity.rotation_y += time.real_time * 0  # handled below

def update():
    animate_food()
    if food_entity.enabled:
        food_entity.rotation_y += time.dt * 90

app.run()
