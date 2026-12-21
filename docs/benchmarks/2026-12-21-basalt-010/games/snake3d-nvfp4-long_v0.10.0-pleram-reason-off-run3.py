from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
        else:
            self.food = None

    def set_direction(self, new_dir):
        if new_dir != OPPOSITE.get(self.direction):
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[-1]
        new_head = (head[0] + self.direction.x, head[2] + self.direction.z)

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.game_over = True
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.append(new_head)

        # Food check
        if new_head == self.food:
            self.score += 1
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop(0)

def grid_to_world(x, z):
    return Vec3(
        (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE,
        0.5 * CELL_SIZE,
        (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    )

# Scene setup
camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)
camera.fov = 50

# Lighting
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

# Floor
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

# Grid lines
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.from_hex('#3a7a33'),
        unlit=True
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
        position=(0, 0.01, offset),
        color=color.from_hex('#3a7a33'),
        unlit=True
    )

# Walls
wall_color = color.from_hex('#8B4513')
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(half + 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(-half - 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

# Game state
game = Game()

# Snake body entities
snake_entities = []
head_entity = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9), color=color.from_hex('#00cc44'), shader=lit_with_shadows_shader)

# Food entity
food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7), color=color.red, shader=lit_with_shadows_shader)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 5.0', position=(-0.85, 0.38), scale=1.5, color=color.yellow)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), anchor_v='center')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0), anchor_v='center')

def update_snake_visuals():
    # Update head
    head_pos = grid_to_world(*game.snake[-1])
    head_entity.position = head_pos

    # Remove excess entities
    while len(snake_entities) < len(game.snake) - 1:
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85), color=color.from_hex('#00aa33'), shader=lit_with_shadows_shader)
        snake_entities.append(e)

    # Remove entities if snake shrank (shouldn't happen but safety)
    while len(snake_entities) > len(game.snake) - 1:
        e = snake_entities.pop()
        destroy(e)

    # Update body positions
    for i, entity in enumerate(snake_entities):
        pos = grid_to_world(*game.snake[i])
        entity.position = pos

def update_food_visual():
    if game.food:
        food_entity.position = grid_to_world(*game.food)
        food_entity.enabled = True
    else:
        food_entity.enabled = False

def input(key):
    if game.game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)

def restart_game():
    game.reset()
    game_over_text.text = ''
    restart_text.text = ''
    update_snake_visuals()
    update_food_visual()

def update():
    prev_score = game.score
    prev_game_over = game.game_over

    game.update(time.dt)

    if game.game_over and not prev_game_over:
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

    if not game.game_over:
        update_snake_visuals()
        update_food_visual()

    score_text.text = f'Score: {game.score}'
    speed_text.text = f'Speed: {game.speed:.1f}'

# Initial visual setup
update_snake_visuals()
update_food_visual()

app.run()
