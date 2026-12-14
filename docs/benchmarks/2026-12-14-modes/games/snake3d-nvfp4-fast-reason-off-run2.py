from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
speed = BASE_SPEED
move_timer = 0.0
grow_pending = 0


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def create_snake():
    global snake_segments, snake_body
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_body = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        gy = start_y
        snake_body.append((gx, gy))
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gy),
            color=color.rgb(40, 180, 40),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)
    snake_segments[0].color = color.rgb(20, 140, 20)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global direction, next_direction, score, game_over, speed, move_timer, grow_pending
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = BASE_SPEED
    move_timer = 0.0
    grow_pending = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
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


def update(input):
    global direction, next_direction, score, game_over, speed, move_timer, grow_pending

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / speed:
        return
    move_timer = 0.0

    direction = next_direction

    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or \
       new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body[1:]:
        end_game()
        return

    snake_body.insert(0, new_head)

    ate = False
    if food_entity and new_head == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)

    if not ate:
        snake_body.pop()

    while len(snake_segments) < len(snake_body):
        tail_pos = snake_body[-1]
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(tail_pos[0], tail_pos[1]),
            color=color.rgb(40, 180, 40),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)

    for i, seg in enumerate(snake_segments):
        if i < len(snake_body):
            seg.position = grid_to_world(snake_body[i][0], snake_body[i][1])
            if i == 0:
                seg.color = color.rgb(20, 140, 20)
            else:
                t = i / max(len(snake_body) - 1, 1)
                g = int(180 - t * 80)
                seg.color = color.rgb(40, g, 40)

    if ate:
        spawn_food()


create_snake()
spawn_food()

app.run()
