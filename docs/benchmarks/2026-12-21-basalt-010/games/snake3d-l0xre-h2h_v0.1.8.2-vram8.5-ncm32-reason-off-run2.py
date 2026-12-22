from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (10, 22, 28)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction = Entity()
Direction.value = Vec3(1, 0, 0)
NextDirection = Entity()
NextDirection.value = Vec3(1, 0, 0)

ground = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    texture='white_cube',
    color=color.rgb(34, 120, 34),
    collider='box'
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i * CELL_SIZE - CELL_SIZE / 2, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2)
    line = Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=pos,
        color=color.rgb(50, 150, 50)
    )
    grid_lines.append(line)
    pos2 = (GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, i * CELL_SIZE - CELL_SIZE / 2)
    line2 = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=pos2,
        color=color.rgb(50, 150, 50)
    )
    grid_lines.append(line2)

wall_entities = []
wall_color = color.rgb(100, 100, 100)
wall_height = 0.8

for i in range(GRID_SIZE):
    pos_x = i * CELL_SIZE
    pos_z = -CELL_SIZE
    w = Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.3), position=(pos_x, wall_height / 2, pos_z), color=wall_color)
    wall_entities.append(w)
    w = Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.3), position=(pos_x, wall_height / 2, GRID_SIZE * CELL_SIZE - CELL_SIZE + CELL_SIZE), color=wall_color)
    wall_entities.append(w)
    w = Entity(model='cube', scale=(0.3, wall_height, CELL_SIZE), position=(-CELL_SIZE, wall_height / 2, pos_x), color=wall_color)
    wall_entities.append(w)
    w = Entity(model='cube', scale=(0.3, wall_height, CELL_SIZE), position=(GRID_SIZE * CELL_SIZE, wall_height / 2, pos_x), color=wall_color)
    wall_entities.append(w)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_models = []
food = Entity()
game_over = False
score = 0
current_speed = INITIAL_SPEED
move_timer = 0.0
move_interval = 1.0 / INITIAL_SPEED


def grid_to_world(x, z):
    return Vec3(x * CELL_SIZE, 0.5, z * CELL_SIZE)


def spawn_food():
    global food
    occupied = set((seg.x, seg.z) for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if free_cells:
        pos = random.choice(free_cells)
        food.position = grid_to_world(pos[0], pos[1])
        food.y = 0.5
    else:
        trigger_game_over()


def create_snake():
    global snake_segments, snake_models
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for model in snake_models:
        destroy(model)
    snake_models.clear()
    snake_segments.clear()

    for i in range(3):
        x = start_x - i
        z = start_z
        seg = Entity()
        seg.x = x
        seg.z = z
        snake_segments.append(seg)

        model = Entity(
            model='cube',
            scale=(0.9, 0.9, 0.9),
            position=grid_to_world(x, z),
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
            texture='white_cube'
        )
        snake_models.append(model)

    Direction.value = Vec3(1, 0, 0)
    NextDirection.value = Vec3(1, 0, 0)


def create_food_visual():
    global food
    food = Entity(
        model='cube',
        scale=(0.8, 0.8, 0.8),
        color=color.rgb(255, 50, 50),
        texture='white_cube'
    )
    spawn_food()


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for model in snake_models:
        model.color = color.rgb(150, 50, 50)


def restart_game():
    global game_over, score, current_speed, move_interval, move_timer
    game_over = False
    score = 0
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / INITIAL_SPEED
    move_timer = 0.0
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1.0x'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global game_over
    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if Direction.value != Vec3(0, 0, 1):
            NextDirection.value = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if Direction.value != Vec3(0, 0, -1):
            NextDirection.value = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if Direction.value != Vec3(1, 0, 0):
            NextDirection.value = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if Direction.value != Vec3(-1, 0, 0):
            NextDirection.value = Vec3(1, 0, 0)


def move_snake():
    global score, current_speed, move_interval

    Direction.value = NextDirection.value

    head = snake_segments[0]
    new_x = head.x + int(Direction.value.x)
    new_z = head.z + int(Direction.value.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        trigger_game_over()
        return

    # Check self collision
    for seg in snake_segments:
        if seg.x == new_x and seg.z == new_z:
            trigger_game_over()
            return

    # Check food
    ate = False
    if new_x == int(food.position.x) and new_z == int(food.position.z):
        ate = True
        score += 1
        score_text.text = f'Score: {score}'

        # Increase speed
        current_speed = min(INITIAL_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
        move_interval = 1.0 / current_speed
        speed_text.text = f'Speed: {current_speed / INITIAL_SPEED:.1f}x'

    # Move snake: shift all segments
    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].x = snake_segments[i - 1].x
        snake_segments[i].z = snake_segments[i - 1].z

    snake_segments[0].x = new_x
    snake_segments[0].z = new_z

    # Grow if ate
    if ate:
        last = snake_segments[-1]
        new_seg = Entity()
        new_seg.x = last.x
        new_seg.z = last.z
        snake_segments.append(new_seg)

        new_model = Entity(
            model='cube',
            scale=(0.9, 0.9, 0.9),
            position=grid_to_world(last.x, last.z),
            color=color.rgb(0, 160, 0),
            texture='white_cube'
        )
        snake_models.append(new_model)

        spawn_food()

    # Update visual positions
    for i, seg in enumerate(snake_segments):
        if i < len(snake_models):
            snake_models[i].position = grid_to_world(seg.x, seg.z)
            if i == 0:
                snake_models[i].color = color.rgb(0, 255, 0)
            else:
                shade = max(80, 160 - i * 3)
                snake_models[i].color = color.rgb(0, shade, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        move_snake()

    # Rotate food for visual effect
    if food:
        food.rotation_y += 90 * time.dt


create_snake()
create_food_visual()

app.run()
