from ursina import *
from math import sin, cos
import random

# Initialize the game world
app = Ursina()

# Color definitions
BG_COLOR = color.rgb(18, 24, 36)
GRID_COLOR = color.rgb(30, 38, 50)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 100)
SNAKE_BODY_COLOR = color.rgb(0, 160, 80)
FOOD_COLOR = color.rgb(255, 80, 80)
GRID_LINE_COLOR = color.rgb(40, 50, 70)
TEXT_COLOR = color.rgb(255, 255, 255)
TEXT_BG_COLOR = color.rgb(0, 0, 0, 0.7)

# Board configuration
BOARD_SIZE = 20
GRID_SIZE = 0.5  # world units per cell

# Game state
snake = [(BOARD_SIZE / 2, BOARD_SIZE / 2)]  # initial head at center
direction = (1, 0)  # movement direction (dx, dy)
next_direction = direction  # pending direction for smooth step-by-step steering
food = None
score = 0
speed = 1.0  # multiplier controlling movement speed (increases gradually)
game_over = False
step_timer = 0.0
step_interval = 0.12  # seconds per step

# Create the 20x20 grid board
grid_entities = []
for row in range(BOARD_SIZE):
    for col in range(BOARD_SIZE):
        grid_entities.append(
            Entity(
                position=(col * GRID_SIZE, row * GRID_SIZE, 0),
                color=GRID_COLOR,
                scale=(GRID_SIZE, GRID_SIZE, GRID_SIZE * 0.02),
                render_mode=RenderMode.DoubleSided,
            )
        )

# Spawn initial food at a random free cell
def spawn_food():
    global food
    occupied = {tuple(seg.pos) for seg in snake}
    while True:
        cell = random.choice([(c, r) for r in range(BOARD_SIZE) for c in range(BOARD_SIZE) if (c, r) not in occupied])
        food = Entity(
            position=cell[0] * GRID_SIZE, cell[1] * GRID_SIZE, 0,
            color=FOOD_COLOR,
            scale=(GRID_SIZE * 0.75, GRID_SIZE * 0.75, GRID_SIZE * 0.75),
        )
        break

spawn_food()

# Create snake segments as entities (head + body)
snake_entities = []
for i, seg in enumerate(snake):
    color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
    snake_entities.append(
        Entity(
            position=seg[0] * GRID_SIZE, seg[1] * GRID_SIZE, 0,
            color=color,
            scale=(GRID_SIZE * 0.72, GRID_SIZE * 0.72, GRID_SIZE * 0.72),
        )
    )

# UI: Score display
score_text = Text(
    text=f"Score: {score}",
    position=(BOARD_SIZE * GRID_SIZE / 2, BOARD_SIZE * GRID_SIZE / 2 + 1.2, 0),
    size=24,
    color=TEXT_COLOR,
    max_size=200,
    transparent=True,
)

# UI: Game Over / Restart prompt
game_over_text = Text(
    text="",
    position=(BOARD_SIZE * GRID_SIZE / 2, BOARD_SIZE * GRID_SIZE / 2 + 1.2, 0),
    size=32,
    color=color.rgb(255, 0, 0),
    max_size=300,
    transparent=True,
)

# Camera: angled downward view
camera = Camera(
    position=(BOARD_SIZE * GRID_SIZE / 2, BOARD_SIZE * GRID_SIZE / 2, BOARD_SIZE * GRID_SIZE / 2),
    target=(BOARD_SIZE * GRID_SIZE / 2, BOARD_SIZE * GRID_SIZE / 2, 0),
    rotation=(0, 0, -0.6),  # slight downward tilt
)

# Input handling
def update():
    global snake, direction, next_direction, score, speed, game_over, step_timer, step_interval

    if game_over:
        return

    # --- Keyboard input: Arrow keys & WASD ---
    if keys[UP_ARROW] or keys[w] or keys[WASD_UP]:
        next_direction = (0, 1)
    elif keys[DOWN_ARROW] or keys[s] or keys[WASD_DOWN]:
        next_direction = (0, -1)
    elif keys[LEFT_ARROW] or keys[a] or keys[WASD_LEFT]:
        next_direction = (-1, 0)
    elif keys[RIGHT_ARROW] or keys[d] or keys[WASD_RIGHT]:
        next_direction = (1, 0)

    # Prevent reversing into itself
    if next_direction != direction and not (
        (next_direction[0] * direction[0] < 0 and next_direction[1] * direction[1] < 0)
    ):
        direction = next_direction

    # --- Step-by-step movement ---
    step_timer += time.dt
    if step_timer >= step_interval:
        step_timer = 0.0

        # Compute next head position
        new_head = (snake[-1][0] + direction[0], snake[-1][1] + direction[1])

        # --- Collision checks ---
        # Wall collision
        if not (0 <= new_head[0] < BOARD_SIZE and 0 <= new_head[1] < BOARD_SIZE):
            game_over = True
            game_over_text.text = "GAME OVER! Press R to Restart"
            return

        # Self collision (skip checking the very next segment since it will be the new head)
        for body_seg in snake[:-1]:
            if new_head == body_seg:
                game_over = True
                game_over_text.text = "GAME OVER! Press R to Restart"
                return

        # --- Eat food check ---
        if food is not None and new_head == food.pos:
            score += 10
            spawn_food()  # new food spawns at random free cell
            # Snake grows: append new body segment at old head position
            snake.insert(0, new_head)
            # gradually increase speed
            speed = min(speed + 0.02, 3.0)
            step_interval = max(step_interval - 0.006, 0.04)
        else:
            snake.pop()  # normal movement: remove tail

        # Update visual entities
        for i, seg in enumerate(snake):
            snake_entities[i].position = seg[0] * GRID_SIZE, seg[1] * GRID_SIZE, 0

    # --- Update UI ---
    score_text.text = f"Score: {score}"

# Restart handler
def restart():
    global snake, direction, next_direction, food, score, speed, game_over, step_timer, step_interval
    snake = [(BOARD_SIZE / 2, BOARD_SIZE / 2)]
    direction = (1, 0)
    next_direction = direction
    score = 0
    speed = 1.0
    step_interval = 0.12
    step_timer = 0.0
    game_over = False
    game_over_text.text = ""
    spawn_food()
    # Rebuild snake entities
    for ent in snake_entities:
        ent.visible = False
    for i, seg in enumerate(snake):
        color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
        snake_entities[i].position = seg[0] * GRID_SIZE, seg[1] * GRID_SIZE, 0
        snake_entities[i].color = color
        snake_entities[i].visible = True

# Event listeners
@window.window_closed
def on_close():
    pass

# Bind R key to restart
@app.window.input
def _(key):
    if key == 'r':
        restart()

# Begin the simulation loop
app.run()
