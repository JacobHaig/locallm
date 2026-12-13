from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1

# Game state
snake_body = []
snake_direction = (1, 0)  # moving right initially
food_position = None
score = 0
game_over = False
move_timer = 0
move_interval = 0.2  # seconds between moves
base_speed = 0.2
speed_increase = 0.005

# Create the ground
ground = Entity(
    model='plane',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    texture='white_cube',
    color=color.gray(0.3),
    position=(GRID_SIZE / 2 - 0.5, 0, GRID_SIZE / 2 - 0.5)
)

# Create walls
wall_color = color.gray(0.5)
wall_thickness = 0.2
wall_height = 0.5

walls = []
# Top wall
walls.append(Entity(model='cube', scale=(GRID_SIZE + 1, wall_height, wall_thickness),
                     color=wall_color, position=(GRID_SIZE / 2 - 0.5, wall_height / 2, -1)))
# Bottom wall
walls.append(Entity(model='cube', scale=(GRID_SIZE + 1, wall_height, wall_thickness),
                     color=wall_color, position=(GRID_SIZE / 2 - 0.5, wall_height / 2, GRID_SIZE - 0.5 + 1)))
# Left wall
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + 1),
                     color=wall_color, position=(-1, wall_height / 2, GRID_SIZE / 2 - 0.5)))
# Right wall
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + 1),
                     color=wall_color, position=(GRID_SIZE - 0.5 + 1, wall_height / 2, GRID_SIZE / 2 - 0.5)))

# Grid lines for visual reference
grid_lines = []
for i in range(GRID_SIZE + 1):
    # Horizontal lines
    grid_lines.append(Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02),
                             color=color.gray(0.4), position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5)))
    # Vertical lines
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE),
                             color=color.gray(0.4), position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5)))

# Snake head
snake_head = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.green, position=(0, 0.45, 0))

# Snake body segments (visual entities)
snake_segments = []

# Food
food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red, position=(0, 0.4, 0))

# Score display
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)

# Game over text
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)

# Instructions
instructions = Text(text='Arrow Keys / WASD to move', position=(-0.85, 0.35), scale=1.5, color=color.white)


def spawn_food():
    global food_position
    occupied = set(snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if free_cells:
        food_position = random.choice(free_cells)
        food.position = (food_position[0], 0.4, food_position[1])
    else:
        # Player wins (filled the board)
        end_game()


def add_segment():
    seg = Entity(model='cube', scale=(0.85, 0.85, 0.85), color=color.green(0.8), position=snake_head.position)
    snake_segments.append(seg)


def reset_game():
    global snake_body, snake_direction, food_position, score, game_over, move_timer, move_interval
    global snake_segments

    # Clear existing segments
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []

    snake_body = [(5, 5), (4, 5), (3, 5)]
    snake_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    move_interval = base_speed

    snake_head.position = (snake_body[0][0], 0.45, snake_body[0][1])
    for i, pos in enumerate(snake_body[1:]):
        add_segment()

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True


def update_snake_visuals():
    snake_head.position = (snake_body[0][0], 0.45, snake_body[0][1])
    for i, seg in enumerate(snake_segments):
        seg.position = (snake_body[i + 1][0], 0.45, snake_body[i + 1][1])


def game_step():
    global snake_body, snake_direction, score, game_over, move_interval

    if game_over:
        return

    # Calculate new head position
    head = snake_body[0]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if new_head in snake_body:
        end_game()
        return

    # Move snake
    snake_body.insert(0, new_head)

    # Check food
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        add_segment()
        spawn_food()
        # Increase speed
        move_interval = max(0.05, base_speed - score * speed_increase)
    else:
        snake_body.pop()

    update_snake_visuals()


def input(key):
    global snake_direction

    if game_over:
        if key == 'r':
            reset_game()
        return

    # Arrow keys and WASD - prevent reversing
    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            snake_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            snake_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            snake_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            snake_direction = (1, 0)


def update():
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        game_step()


# Camera setup - angled view looking down at the board
camera.position = (GRID_SIZE / 2 - 0.5, 22, GRID_SIZE / 2 - 0.5 + 10)
camera.rotation = (55, 0, 0)
camera.fov = 60

# Initialize game
reset_game()

app.run()
