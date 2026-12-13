from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.003

window.size = (900, 700)
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

Entity.default_shader = shader_find('Standard Shader')

board_parent = Entity()

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        color = color.white if (x + z) % 2 == 0 else color.light_gray
        Entity(
            parent=board_parent,
            model='cube',
            position=(x - GRID_SIZE // 2 + 0.5, -0.05, z - GRID_SIZE // 2 + 0.5),
            scale=(CELL_SIZE, 0.1, CELL_SIZE),
            color=color,
            collider=None
        )

wall_thickness = 0.3
wall_height = 0.6
half = GRID_SIZE // 2 * CELL_SIZE

for i in range(GRID_SIZE):
    pos_x = i - GRID_SIZE // 2 + 0.5
    pos_z = i - GRID_SIZE // 2 + 0.5
    Entity(parent=board_parent, model='cube', position=(pos_x, wall_height / 2, -half - wall_thickness / 2),
           scale=(CELL_SIZE, wall_height, wall_thickness), color=color.maroon, collider=None)
    Entity(parent=board_parent, model='cube', position=(pos_x, wall_height / 2, half + wall_thickness / 2),
           scale=(CELL_SIZE, wall_height, wall_thickness), color=color.maroon, collider=None)
    Entity(parent=board_parent, model='cube', position=(-half - wall_thickness / 2, wall_height / 2, pos_z),
           scale=(wall_thickness, wall_height, CELL_SIZE), color=color.maroon, collider=None)
    Entity(parent=board_parent, model='cube', position=(half + wall_thickness / 2, wall_height / 2, pos_z),
           scale=(wall_thickness, wall_height, CELL_SIZE), color=color.maroon, collider=None)

camera.position = (0, 22, 18)
camera.rotation = (35, 0, 0)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED
score_text = None
game_over_text = None
restart_text = None
speed_text = None


def grid_to_world(gx, gz):
    return (gx - GRID_SIZE // 2 + 0.5, 0.5, gz - GRID_SIZE // 2 + 0.5)


def create_snake():
    global snake_segments, snake_direction, next_direction, score, game_over, move_timer, current_speed
    for seg in snake_segments:
        destroy(seg)
    snake_segments.clear()
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gz = start_z
        seg = Entity(
            model='cube',
            position=grid_to_world(gx, gz),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.green,
            collider=None
        )
        snake_segments.append(seg)

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None

    spawn_food()
    update_score_text()


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)

    occupied = set()
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx + GRID_SIZE // 2 - 0.5))
        gz = int(round(wz + GRID_SIZE // 2 - 0.5))
        occupied.add((gx, gz))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_position = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(food_position[0], food_position[1]),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red,
        collider=None
    )


def get_snake_grid():
    grid = []
    for seg in snake_segments:
        wx, wy, wz = seg.position
        gx = int(round(wx + GRID_SIZE // 2 - 0.5))
        gz = int(round(wz + GRID_SIZE // 2 - 0.5))
        grid.append((gx, gz))
    return grid


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    game_over_text = Text(
        text='GAME OVER',
        position=(-0.15, 0.05),
        scale=4,
        color=color.red
    )
    restart_text = Text(
        text='Press R to restart',
        position=(-0.2, -0.05),
        scale=2,
        color=color.yellow
    )


def move_snake():
    global snake_direction, next_direction, score, current_speed

    snake_direction = next_direction

    snake_grid = get_snake_grid()
    head_gx, head_gz = snake_grid[0]

    new_gx = head_gx + snake_direction[0]
    new_gz = head_gz + snake_direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    if (new_gx, new_gz) in snake_grid:
        end_game()
        return

    new_world_pos = grid_to_world(new_gx, new_gz)

    for seg in snake_segments:
        seg.position += Vec3(0, 0, 0)

    new_head = Entity(
        model='cube',
        position=new_world_pos,
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=color.green,
        collider=None
    )

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.lime
        else:
            seg.color = color.green

    snake_segments.insert(0, new_head)

    ate = False
    if food_position and (new_gx, new_gz) == food_position:
        score += 10
        ate = True
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        update_score_text()
        spawn_food()

    if not ate:
        destroy(snake_segments[-1])
        snake_segments.pop()


def input(key):
    global next_direction, game_over

    if key == 'r':
        if game_over:
            create_snake()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, food_entity

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


create_snake()

app.run()
