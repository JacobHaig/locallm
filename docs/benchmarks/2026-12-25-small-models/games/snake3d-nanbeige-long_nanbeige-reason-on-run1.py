from ursina import *
import random

# Board / game constants
GRID_SIZE = 20
CELL_SIZE = 1.0
Z = 0.5
BASE_STEP = 0.30

app = Ursina()

# 20x20 board
board = Box(
    pos=(GRID_SIZE / 2 - CELL_SIZE / 2, GRID_SIZE / 2 - CELL_SIZE / 2, 0),
    size=(GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE, CELL_SIZE * 2),
    color=color.azure
)
scene.add(board)

# On-screen score and game over message
score_display = Text(
    "Score: 0",
    position=(0, 15, 15),
    scale=2.0,
    color=color.yellow
)
game_over_display = Text(
    "Game Over — Press R to Restart",
    position=(0, 22, 15),
    scale=2.0,
    color=color.red,
    visible=False
)
scene.add(score_display)
scene.add(game_over_display)

# Global game state
snake = []
snake_segments = []
snake_positions = set()
food_pos = Vec3(0, 0, Z)
food_entity = None
score = 0
game_over = False
current_direction = Vec3(0, 1, 0)
game_time = 0.0
step_delay = BASE_STEP


def spawn_food():
    """Spawn a new food cube at a random free cell."""
    global food_pos, food_entity

    # Remove any previous food entity
    if food_entity is not None:
        scene.remove(food_entity)
        food_entity = None

    free_cells = [
        (x, y)
        for x in range(GRID_SIZE)
        for y in range(GRID_SIZE)
        if (x, y) not in snake_positions
    ]

    if not free_cells:
        food_entity = None
        return

    x, y = random.choice(free_cells)
    food_pos = Vec3(x, y, Z)

    food_entity = Box(
        pos=food_pos,
        size=CELL_SIZE * 0.8,
        color=color.red,
        emissive=color.red * 0.2
    )
    scene.add(food_entity)


def reset_game():
    """Reset the snake, food, score, and movement state."""
    global snake, snake_segments, snake_positions, food_pos, food_entity, score, game_over, current_direction, game_time, step_delay

    # Remove old snake segments and food
    for mesh in snake_segments:
        scene.remove(mesh)
    if food_entity is not None:
        scene.remove(food_entity)
        food_entity = None

    # Initial snake
    snake = [
        Vec3(10, 10, Z),
        Vec3(9, 10, Z),
        Vec3(8, 10, Z),
        Vec3(7, 10, Z),
        Vec3(6, 10, Z)
    ]
    snake_positions = {(p.x, p.y) for p in snake}
    current_direction = Vec3(0, 1, 0)
    game_over = False
    score = 0
    game_time = 0.0
    step_delay = BASE_STEP

    # Create initial snake body segments
    for idx, pos in enumerate(snake):
        t = idx / max(len(snake) - 1, 1)
        c = color.rgb(0.95 - t * 0.25, 0.55 + t * 0.15, 0.25 + t * 0.1)
        mesh = Box(pos=pos, size=CELL_SIZE * 0.8, color=c)
        scene.add(mesh)
        snake_segments.append(mesh)

    # Initial food
    spawn_food()
    score_display.text = f"Score: {score}"
    game_over_display.visible = False


def move_snake():
    """Move the snake one grid cell and handle growth/collisions."""
    global game_over, snake, snake_positions, score, food_pos, snake_segments

    new_head = snake[0] + current_direction

    # Wall collision
    if (
        new_head.x < 0 or new_head.x >= GRID_SIZE or
        new_head.y < 0 or new_head.y >= GRID_SIZE
    ):
        game_over = True
        game_over_display.visible = True
        return

    # Self collision
    if (new_head.x, new_head.y) in snake_positions:
        game_over = True
        game_over_display.visible = True
        return

    old_tail = snake[-1]

    # Eat food
    if food_pos == new_head:
        score += 1
        snake.insert(0, new_head)

        # Add new head segment
        t = len(snake) - 1
        c = color.rgb(0.95 - t * 0.15, 0.55 + t * 0.15, 0.25 + t * 0.1)
        new_segment = Box(pos=new_head, size=CELL_SIZE * 0.8, color=c)
        scene.add(new_segment)
        snake_segments.insert(0, new_segment)
        snake_positions.add((new_head.x, new_head.y))

        spawn_food()
    else:
        # Normal movement: remove tail and add head
        snake.pop()
        snake_positions.remove((old_tail.x, old_tail.y))
        snake.insert(0, new_head)
        snake_positions.add((new_head.x, new_head.y))

    # Update rendered segment positions
    for seg, pos in zip(snake_segments, snake):
        seg.position = pos

    score_display.text = f"Score: {score}"


def update():
    """Main update logic for controls and game progression."""
    global game_over, current_direction, game_time, step_delay

    # Restart on R after game over
    if game_over:
        if Keyboard.pressed('r'):
            reset_game()
        return

    # Arrow keys and WASD steering
    if Keyboard.pressed('w') or Keyboard.pressed('up'):
        if current_direction.y <= 0:
            current_direction = Vec3(0, 1, 0)
    elif Keyboard.pressed('s') or Keyboard.pressed('down'):
        if current_direction.y >= 0:
            current_direction = Vec3(0, -1, 0)
    elif Keyboard.pressed('a') or Keyboard.pressed('left'):
        if current_direction.x >= 0:
            current_direction = Vec3(-1, 0, 0)
    elif Keyboard.pressed('d') or Keyboard.pressed('right'):
        if current_direction.x <= 0:
            current_direction = Vec3(1, 0, 0)

    # Gradually increase game speed based on score
    speed_factor = 1.0 + min(score, 300) * 0.015
    step_delay = max(0.08, BASE_STEP / speed_factor)

    game_time += time.delta_time
    if game_time >= step_delay:
        move_snake()
        game_time -= step_delay


# Initialize the game
reset_game()

# Camera looking down at an angle
camera.position.set(0, 45, 45)
camera.rotation = Euler(0.7, 0, 0)

app.run()
