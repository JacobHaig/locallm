from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5,
                    color=color.orange, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_body_material = lit_with_shadows_shader


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake_segment(gx, gz, is_head=False):
    if is_head:
        col = color.from_hex('#00cc44')
        scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
    else:
        col = color.from_hex('#009933')
        scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85)
    e = Entity(
        model='cube',
        position=grid_to_world(gx, gz),
        scale=scale,
        color=col,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_grid)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(pos[0], pos[1]),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35
    food_pos = pos


def init_game():
    global snake_segments, snake_grid, direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity, food_pos

    for s in snake_segments:
        if s and s.exists:
            destroy(s)
    if food_entity and food_entity.exists:
        destroy(food_entity)

    snake_segments = []
    snake_grid = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_grid.append((gx, start_z))
        snake_segments.append(create_snake_segment(gx, start_z, is_head=(i == 0)))

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, food_pos

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    head_x, head_z = snake_grid[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_grid:
        end_game()
        return

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if not ate:
        old_tail = snake_grid.pop()
        old_tail_entity = snake_segments.pop()
        if old_tail_entity and old_tail_entity.exists:
            destroy(old_tail_entity)

    snake_grid.insert(0, (new_x, new_z))

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        tail_gx, tail_gz = snake_grid[-1]
        snake_segments.append(create_snake_segment(tail_gx, tail_gz))
        spawn_food()

    for i, seg in enumerate(snake_segments):
        if seg and seg.exists:
            gx, gz = snake_grid[i]
            seg.position = grid_to_world(gx, gz)
            if i == 0:
                seg.color = color.from_hex('#00ff55')
            else:
                t = i / max(len(snake_grid) - 1, 1)
                r = int(0 * (1 - t))
                g = int(180 - 80 * t)
                b = int(50 * (1 - t))
                seg.color = color.rgb(r, g, b)

    if food_entity and food_entity.exists:
        food_entity.y = 0.35 + 0.1 * abs(sin(time.time() * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
