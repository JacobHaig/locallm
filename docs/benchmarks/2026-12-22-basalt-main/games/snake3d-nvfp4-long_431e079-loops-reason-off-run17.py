from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.rgb(50, 120, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(100, 60, 30)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_body = []
snake_head = None
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def spawn_food():
    global food_entity
    occupied = set((s.x, s.y) for s in snake_body)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in occupied]
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(fx, fy),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    food_entity.grid_pos = (fx, fy)


def init_game():
    global snake_body, snake_head, direction, next_direction, score
    global game_over, move_timer, current_speed, food_entity

    for s in snake_body:
        destroy(s)
    snake_body = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_y),
            color=color.rgb(40, 180, 40),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        seg.grid_pos = (gx, start_y)
        snake_body.append(seg)

    snake_head = snake_body[0]
    snake_head.color = color.rgb(20, 140, 20)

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


def update(dt):
    global direction, next_direction, score, game_over, move_timer, current_speed

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = next_direction

    head = snake_body[0]
    new_gx = head.grid_pos[0] + direction[0]
    new_gy = head.grid_pos[1] + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    for i, seg in enumerate(snake_body):
        if seg.grid_pos == (new_gx, new_gy) and i < len(snake_body) - 1:
            end_game()
            return

    ate = False
    if food_entity and (new_gx, new_gy) == food_entity.grid_pos:
        ate = True

    new_head = Entity(
        model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
        position=grid_to_world(new_gx, new_gy),
        color=color.rgb(20, 140, 20),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    new_head.grid_pos = (new_gx, new_gy)

    old_head = snake_body[0]
    old_head.color = color.rgb(40, 180, 40)

    snake_body.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
    else:
        tail = snake_body.pop()
        destroy(tail)


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (-1, 0):
            next_direction = (1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (1, 0):
            next_direction = (-1, 0)


init_game()
app.run()
