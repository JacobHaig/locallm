from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

Entity.model = Mesh()
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.02, GRID_SIZE * CELL_SIZE),
    position=(0, 0.01, 0),
    color=color.rgb(50, 140, 50),
    wireframe=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 70, 40)
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    cell = random.choice(free_cells)
    pos = grid_to_world(cell[0], cell[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=pos,
        color=color.red,
        texture='white_cube'
    )


def init_game():
    global snake_segments, snake_body, direction, pending_direction, score
    global game_over, move_timer, current_speed, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        pos = grid_to_world(gx, start_y)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=pos,
            color=color.green,
            texture='white_cube'
        )
        snake_segments.append(seg)
        snake_body.append((gx, start_y))

    score_text.text = f'Score: {score}'
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, pending_direction, score, game_over, move_timer, current_speed

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if direction != (0, 1):
            pending_direction = (0, -1)
    if held_keys['down'] or held_keys['s']:
        if direction != (0, -1):
            pending_direction = (0, 1)
    if held_keys['left'] or held_keys['a']:
        if direction != (-1, 0):
            pending_direction = (1, 0)
    if held_keys['right'] or held_keys['d']:
        if direction != (1, 0):
            pending_direction = (-1, 0)

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = pending_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + direction[0]
    new_y = head_y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_y))

    new_pos = grid_to_world(new_x, new_y)
    new_seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=new_pos,
        color=color.green,
        texture='white_cube'
    )
    snake_segments.insert(0, new_seg)

    if (new_x, new_y) == (int((food_entity.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                           int((food_entity.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        old_seg = snake_segments.pop()
        snake_body.pop()
        destroy(old_seg)

    for i, seg in enumerate(snake_segments):
        gx, gy = snake_body[i]
        seg.position = grid_to_world(gx, gy)
        if i == 0:
            seg.color = color.rgb(0, 200, 0)
        else:
            shade = max(80, 200 - i * 5)
            seg.color = color.rgb(0, shade, 0)


init_game()
app.run()
