from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_DECREMENT = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)
camera.fov = 50

Direction = Entity()
Direction.direction = (1, 0)
Direction.next_direction = (1, 0)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None
board_entities = []
snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader


def create_board():
    for entity in board_entities:
        destroy(entity)
    board_entities.clear()

    floor = Entity(
        model='cube',
        position=(0, -0.5, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#2d5a27'),
        shader=lit_with_shadows_shader,
        parent=scene
    )
    board_entities.append(floor)

    for x in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
        px = x * CELL_SIZE
        line = Entity(
            model='cube',
            position=(px, -0.44, 0),
            scale=(0.04, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.from_hex('#3a7a33'),
            parent=scene
        )
        board_entities.append(line)

    for z in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
        pz = z * CELL_SIZE
        line = Entity(
            model='cube',
            position=(0, -0.44, pz),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.04),
            color=color.from_hex('#3a7a33'),
            parent=scene
        )
        board_entities.append(line)

    wall_color = color.from_hex('#8B4513')
    wall_height = 0.8
    half = GRID_SIZE * CELL_SIZE / 2

    walls = [
        ((0, wall_height / 2 - 0.5, half), (GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3)),
        ((0, wall_height / 2 - 0.5, -half), (GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3)),
        ((half, wall_height / 2 - 0.5, 0), (0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4)),
        ((-half, wall_height / 2 - 0.5, 0), (0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4)),
    ]

    for pos, scale in walls:
        w = Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=wall_color,
            shader=lit_with_shadows_shader,
            parent=scene
        )
        board_entities.append(w)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.0, wz)


def world_to_grid(wx, wz):
    gx = int(wx / CELL_SIZE + GRID_SIZE // 2)
    gz = int(wz / CELL_SIZE + GRID_SIZE // 2)
    return (gx, gz)


def spawn_food():
    global food, food_pos
    if food:
        destroy(food)
        food = None

    occupied = set()
    for seg in snake_segments:
        occupied.add((seg.grid_x, seg.grid_z))

    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))

    if not free_cells:
        end_game()
        return

    food_pos = random.choice(free_cells)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])

    food = Entity(
        model='cube',
        position=(wx, wy + 0.3, wz),
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        shader=food_material,
        parent=scene
    )
    food.animation_offset = random.random()


def create_snake():
    global snake_segments
    for seg in snake_segments:
        destroy(seg.entity)
    snake_segments.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        gz = start_z
        wx, wy, wz = grid_to_world(gx, gz)

        head_color = color.from_hex('#00cc00')
        body_color = color.from_hex('#009900')

        seg_entity = Entity(
            model='cube',
            position=(wx, wy + 0.3, wz),
            scale=(0.85, 0.85, 0.85),
            color=head_color if i == 0 else body_color,
            shader=snake_material,
            parent=scene
        )

        snake_segments.append({
            'entity': seg_entity,
            'grid_x': gx,
            'grid_z': gz
        })


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=1.5,
        color=color.white,
        parent=camera.ui
    )


def show_game_over():
    global game_over_text, restart_text
    game_over_text = Text(
        text='GAME OVER',
        position=(0, 0.05),
        origin=(0, 0),
        scale=3,
        color=color.red,
        parent=camera.ui
    )
    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.05),
        origin=(0, 0),
        scale=1.5,
        color=color.white,
        parent=camera.ui
    )


def hide_game_over():
    global game_over_text, restart_text
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    if restart_text:
        destroy(restart_text)
        restart_text = None


def end_game():
    global game_over
    game_over = True
    show_game_over()


def restart_game():
    global score, game_over, current_speed, move_timer
    global snake_direction, next_direction

    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0
    snake_direction = (1, 0)
    next_direction = (1, 0)

    hide_game_over()
    create_snake()
    spawn_food()
    update_score_text()


def input(key):
    global next_direction, game_over

    if key == 'r':
        restart_game()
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


def move_snake():
    global snake_direction, next_direction, score, current_speed, game_over

    snake_direction = next_direction
    dx, dz = snake_direction

    head = snake_segments[0]
    new_gx = head['grid_x'] + dx
    new_gz = head['grid_z'] + dz

    # Wall collision
    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    # Self collision (check against all except the tail which will move)
    for i in range(len(snake_segments) - 1):
        if snake_segments[i]['grid_x'] == new_gx and snake_segments[i]['grid_z'] == new_gz:
            end_game()
            return

    # Check food
    ate_food = (new_gx == food_pos[0] and new_gz == food_pos[1])

    # Move body segments
    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i]['grid_x'] = snake_segments[i - 1]['grid_x']
        snake_segments[i]['grid_z'] = snake_segments[i - 1]['grid_z']

    # Move head
    snake_segments[0]['grid_x'] = new_gx
    snake_segments[0]['grid_z'] = new_gz

    # Add new segment if ate food
    if ate_food:
        tail = snake_segments[-1]
        dx_tail = tail['grid_x'] - snake_segments[-2]['grid_x']
        dz_tail = tail['grid_z'] - snake_segments[-2]['grid_z']
        new_gx_tail = tail['grid_x'] + dx_tail
        new_gz_tail = tail['grid_z'] + dz_tail

        wx, wy, wz = grid_to_world(new_gx_tail, new_gz_tail)
        new_seg = Entity(
            model='cube',
            position=(wx, wy + 0.3, wz),
            scale=(0.85, 0.85, 0.85),
            color=color.from_hex('#009900'),
            shader=snake_material,
            parent=scene
        )
        snake_segments.append({
            'entity': new_seg,
            'grid_x': new_gx_tail,
            'grid_z': new_gz_tail
        })

        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_DECREMENT)
        update_score_text()
        spawn_food()

    # Update entity positions
    for i, seg in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(seg['grid_x'], seg['grid_z'])
        seg['entity'].position = (wx, wy + 0.3, wz)

        if i == 0:
            seg['entity'].color = color.from_hex('#00cc00')
            seg['entity'].scale = (0.9, 0.9, 0.9)
        else:
            # Gradient green for body
            ratio = i / max(len(snake_segments) - 1, 1)
            g = int(180 - ratio * 80)
            seg['entity'].color = color.rgb(0, g, 0)
            seg['entity'].scale = (0.85 - ratio * 0.15, 0.85 - ratio * 0.15, 0.85 - ratio * 0.15)


def update(time):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        move_snake()

    # Animate food
    if food:
        food.rotation_y += time.dt * 90
        food.y = 0.3 + 0.15 * abs(sin(time.time * 3))


create_board()
create_snake()
spawn_food()
update_score_text()

Direction.direction = (1, 0)

app.run()
