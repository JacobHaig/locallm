from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_START_LEN = 3
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

# Colors
SNAKE_HEAD_COLOR = color.lime
SNAKE_BODY_COLOR = color.green
FOOD_COLOR = color.red
FLOOR_COLOR = color.dark_gray
WALL_COLOR = color.gray

# Game state variables
snake_body = []
snake_direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = Vec3(0, 0, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED

# Entities
floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), position=(GRID_SIZE/2 - 0.5, -0.5, GRID_SIZE/2 - 0.5),
               color=FLOOR_COLOR, texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

# Grid lines for visual reference
for i in range(GRID_SIZE + 1):
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE), position=(i - 0.5, -0.49, GRID_SIZE/2 - 0.5), color=color.color(0, 0, 0.3))
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.02), position=(GRID_SIZE/2 - 0.5, -0.49, i - 0.5), color=color.color(0, 0, 0.3))

# Walls
wall_thickness = 0.3
wall_height = 1.0
Entity(model='cube', scale=(GRID_SIZE + wall_thickness*2, wall_height, wall_thickness),
       position=(GRID_SIZE/2 - 0.5, wall_height/2 - 0.5, -1), color=WALL_COLOR)
Entity(model='cube', scale=(GRID_SIZE + wall_thickness*2, wall_height, wall_thickness),
       position=(GRID_SIZE/2 - 0.5, wall_height/2 - 0.5, GRID_SIZE), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness*2),
       position=(-1, wall_height/2 - 0.5, GRID_SIZE/2 - 0.5), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness*2),
       position=(GRID_SIZE, wall_height/2 - 0.5, GRID_SIZE/2 - 0.5), color=WALL_COLOR)

# Camera
camera.position = (GRID_SIZE/2 - 0.5, 22, GRID_SIZE/2 + 12)
camera.rotation = (50, 0, 0)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), anchor='center')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

# Snake and food entities
snake_entities = []
food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=FOOD_COLOR)


def get_random_free_position():
    """Get a random position that is not occupied by the snake."""
    occupied = set((int(s.x), int(s.z)) for s in snake_body)
    free_positions = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_positions.append(Vec3(x, 0, z))
    if free_positions:
        return random.choice(free_positions)
    return None


def spawn_food():
    global food_position
    pos = get_random_free_position()
    if pos:
        food_position = pos
        food_entity.position = (pos.x, 0.4, pos.z)
        food_entity.enabled = True
    else:
        # Player wins - all cells filled
        game_over_state('You Win!')


def create_snake_entity(position, is_head=False):
    ent = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=(position.x, 0.45, position.z),
                 color=SNAKE_HEAD_COLOR if is_head else SNAKE_BODY_COLOR)
    return ent


def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, food_position

    # Clear existing snake entities
    for ent in snake_entities:
        destroy(ent)
    snake_entities.clear()

    # Reset game state
    snake_body = []
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(SNAKE_START_LEN):
        snake_body.append(Vec3(start_x - i, 0, start_z))

    snake_direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = BASE_SPEED

    # Create snake entities
    for i, seg in enumerate(snake_body):
        ent = create_snake_entity(seg, is_head=(i == 0))
        snake_entities.append(ent)

    # Spawn food
    spawn_food()

    # Update UI
    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    speed_text.text = ''


def game_over_state(msg='Game Over!'):
    global game_over
    game_over = True
    game_over_text.text = f'{msg}\nScore: {score}\nPress R to restart'


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    # Arrow keys and WASD
    if key in ('up arrow', 'w'):
        if snake_direction != Vec3(0, 0, 1):  # Can't reverse
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input_time):
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed

    if game_over:
        return

    move_timer += input_time

    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0

        # Update direction
        snake_direction = next_direction

        # Calculate new head position
        new_head = Vec3(
            snake_body[0].x + snake_direction.x,
            0,
            snake_body[0].z + snake_direction.z
        )

        # Check wall collision
        if (new_head.x < 0 or new_head.x >= GRID_SIZE or
                new_head.z < 0 or new_head.z >= GRID_SIZE):
            game_over_state('Hit the wall!')
            return

        # Check self collision (exclude tail since it will move)
        for i in range(len(snake_body) - 1):
            if new_head.x == snake_body[i].x and new_head.z == snake_body[i].z:
                game_over_state('Hit yourself!')
                return

        # Check food collision
        ate_food = (new_head.x == food_position.x and new_head.z == food_position.z)

        # Move snake
        snake_body.insert(0, new_head)

        if ate_food:
            score += 1
            score_text.text = f'Score: {score}'
            # Increase speed
            current_speed = min(BASE_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
            speed_text.text = f'Speed: {current_speed:.1f}'
            # Spawn new food
            spawn_food()
            # Food animation - brief scale up
            food_entity.scale = (1.2, 1.2, 1.2)
            invoke(setattr, food_entity, 'scale', (0.8, 0.8, 0.8), delay=0.1)
        else:
            # Remove tail
            snake_body.pop()

        # Update snake entities
        # Remove excess entities if needed
        while len(snake_entities) < len(snake_body):
            ent = create_snake_entity(snake_body[-1])
            snake_entities.append(ent)

        # Update positions and colors
        for i, ent in enumerate(snake_entities):
            if i < len(snake_body):
                ent.enabled = True
                ent.position = (snake_body[i].x, 0.45, snake_body[i].z)
                if i == 0:
                    ent.color = SNAKE_HEAD_COLOR
                    ent.scale = (0.95, 0.95, 0.95)
                else:
                    ent.color = SNAKE_BODY_COLOR
                    ent.scale = (0.85, 0.85, 0.85)
            else:
                ent.enabled = False

        # Rotate food for visual effect
        food_entity.rotation_y += 5


# Initialize and run
init_game()
app.run()
