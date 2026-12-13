from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.003

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (45, 0, 0)

Direction = Entity()
Direction.value = (1, 0)
NextDirection = (1, 0)

snake_positions = []
snake_entities = []
food_entity = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
board_entity = None
wall_entities = []


def create_board():
    global board_entity
    board_entity = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, -0.05, 0),
        color=color.Color(34, 80, 34),
        texture='white_cube',
    )
    for e in wall_entities:
        destroy(e)
    wall_entities.clear()

    half = GRID_SIZE * CELL_SIZE / 2
    wall_color = color.Color(60, 60, 60)
    wall_h = 0.5
    wall_t = 0.3

    for i in range(GRID_SIZE):
        pos_x = -half + CELL_SIZE / 2 + i * CELL_SIZE
        wall_entities.append(Entity(
            model='cube', scale=(CELL_SIZE, wall_h, wall_t),
            position=(pos_x, wall_h / 2, -half), color=wall_color))
        wall_entities.append(Entity(
            model='cube', scale=(CELL_SIZE, wall_h, wall_t),
            position=(pos_x, wall_h / 2, half), color=wall_color))
        wall_entities.append(Entity(
            model='cube', scale=(wall_t, wall_h, CELL_SIZE),
            position=(-half, wall_h / 2, pos_x), color=wall_color))
        wall_entities.append(Entity(
            model='cube', scale=(wall_t, wall_h, CELL_SIZE),
            position=(half, wall_h / 2, pos_x), color=wall_color))

    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                px = -half + CELL_SIZE / 2 + i * CELL_SIZE
                pz = -half + CELL_SIZE / 2 + j * CELL_SIZE
                Entity(
                    model='cube', scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    position=(px, 0.01, pz), color=color.Color(40, 90, 40))


def grid_to_world(gx, gz):
    half = GRID_SIZE * CELL_SIZE / 2
    wx = -half + CELL_SIZE / 2 + gx * CELL_SIZE
    wz = -half + CELL_SIZE / 2 + gz * CELL_SIZE
    return (wx, 0.5, wz)


def spawn_snake():
    global snake_positions, snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_positions = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]

    for idx, (gx, gz) in enumerate(snake_positions):
        wx, wy, wz = grid_to_world(gx, gz)
        c = color.Color(0, 180, 0) if idx == 0 else color.Color(0, 140, 0)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(wx, wy, wz), color=c)
        snake_entities.append(e)


def get_free_cells():
    occupied = set(snake_positions)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    return free


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None

    free = get_free_cells()
    if not free:
        return
    pos = random.choice(free)
    wx, wy, wz = grid_to_world(pos[0], pos[1])
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(wx, wy, wz), color=color.red)


def update_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(text=f'Score: {score}', position=(-0.85, 0.45),
                      scale=2, color=color.white, origin=(-0.5, 0.5))


def show_game_over():
    global game_over_text
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(text=f'GAME OVER\nScore: {score}\nPress R to restart',
                          position=(0, 0), scale=3, color=color.yellow,
                          origin=(0, 0), background=True)


def restart():
    global score, game_over, current_speed, move_timer, game_over_text
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    Direction.value = (1, 0)
    NextDirection = (1, 0)

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    spawn_snake()
    spawn_food()
    update_score_text()


def input(key):
    global NextDirection, game_over

    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if Direction.value != (0, 1):
            NextDirection = (0, -1)
    elif key in ('down arrow', 's'):
        if Direction.value != (0, -1):
            NextDirection = (0, 1)
    elif key in ('left arrow', 'a'):
        if Direction.value != (1, 0):
            NextDirection = (-1, 0)
    elif key in ('right arrow', 'd'):
        if Direction.value != (-1, 0):
            NextDirection = (1, 0)


def move_snake():
    global score, game_over, current_speed

    Direction.value = NextDirection
    dx, dz = Direction.value

    head = snake_positions[0]
    new_head = (head[0] + dx, head[1] + dz)

    # Wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        show_game_over()
        return

    # Self collision
    if new_head in snake_positions:
        game_over = True
        show_game_over()
        return

    # Insert new head
    snake_positions.insert(0, new_head)

    # Check food
    ate = False
    if food_entity and new_head == (int(round((food_entity.x + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE)),
                                     int(round((food_entity.z + GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2) / CELL_SIZE))):
        ate = True

    if not ate:
        snake_positions.pop()

    # Rebuild visuals
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()

    for idx, (gx, gz) in enumerate(snake_positions):
        wx, wy, wz = grid_to_world(gx, gz)
        if idx == 0:
            c = color.Color(50, 220, 50)
        else:
            t = idx / max(len(snake_positions), 1)
            g = int(180 - t * 80)
            c = color.Color(0, max(g, 60), 0)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                   position=(wx, wy, wz), color=c)
        snake_entities.append(e)

    if ate:
        score += 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        update_score_text()


def update(dt):
    global move_timer, game_over

    if game_over:
        return

    move_timer += dt
    if move_timer >= current_speed:
        move_timer = 0.0
        move_snake()

    # Rotate food for visual flair
    if food_entity:
        food_entity.rotation_y += 90 * dt


create_board()
spawn_snake()
spawn_food()
update_score_text()

app.run()
