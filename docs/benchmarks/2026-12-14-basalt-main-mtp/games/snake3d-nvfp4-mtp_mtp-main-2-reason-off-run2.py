from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(parent=camera, ui=True, position=(-0.85, 0.45), text='Score: 0',
                   scale=2, color=color.white, origin=(-0.5, 0.5))
GameOverText = Entity(parent=camera, ui=True, position=(0, 0), text='',
                      scale=3, color=color.red, origin='center', enabled=False)
RestartText = Entity(parent=camera, ui=True, position=(0, -0.1), text='Press R to restart',
                     scale=1.8, color=color.yellow, origin='center', enabled=False)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
              position=(0, -0.01, 0), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
              color=color.dark_gray, shader=lit_with_shadows_shader)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h_line = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
                    position=(0, 0.01, pos), color=color.gray)
    v_line = Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
                    position=(pos, 0.01, 0), color=color.gray)

wall_color = color.rgb(60, 60, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color, collider='box'),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color, collider='box'),
]

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
grow_pending = 0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def create_snake_segment(gx, gy, is_head=False):
    col = color.lime if is_head else color.green
    e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
               position=grid_to_world(gx, gy), color=col,
               shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=grid_to_world(fx, fy), color=color.red,
                         shader=lit_with_shadows_shader)
    food_entity.y = 0.35


def init_game():
    global snake_segments, snake_body, direction, pending_direction, score
    global game_over, move_timer, current_speed, grow_pending, food_entity

    for e in snake_segments:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_body = []
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED
    grow_pending = 0

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_y))
        seg = create_snake_segment(gx, start_y, is_head=(i == 0))
        snake_segments.append(seg)

    Direction.text = f'Score: {score}'
    GameOverText.enabled = False
    RestartText.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    GameOverText.text = 'GAME OVER'
    GameOverText.enabled = True
    RestartText.enabled = True


def update_snake_positions():
    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.position = grid_to_world(gx, gy)
        if i == 0:
            seg.color = color.lime
        else:
            t = i / max(len(snake_segments), 1)
            seg.color = color.lerp(color.green, color.dark_green, t)


def step():
    global direction, pending_direction, score, grow_pending, current_speed

    direction = pending_direction
    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    if grow_pending > 0:
        grow_pending -= 1
        seg = create_snake_segment(new_x, new_y)
        snake_segments.append(seg)
    else:
        removed = snake_body.pop()
        if snake_segments:
            destroy(snake_segments[-1])
            snake_segments.pop()

    new_head_seg = create_snake_segment(new_x, new_y, is_head=True)
    snake_segments.insert(0, new_head_seg)

    if len(snake_segments) > 1:
        snake_segments[1].color = color.lime

    food_pos = food_entity.position if food_entity else None
    if food_pos:
        new_world = grid_to_world(new_x, new_y)
        dist = ((new_world[0] - food_pos.x) ** 2 + (new_world[2] - food_pos.z) ** 2) ** 0.5
        if dist < CELL_SIZE * 0.5:
            score += 1
            grow_pending += 2
            Direction.text = f'Score: {score}'
            current_speed = min(INITIAL_SPEED + score * SPEED_INCREMENT, MAX_SPEED)
            spawn_food()

    update_snake_positions()


def input(key):
    global pending_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            pending_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            pending_direction = (-1, 0)


def update(input):
    global move_timer

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= 1.0 / current_speed:
        move_timer = 0.0
        step()

    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
