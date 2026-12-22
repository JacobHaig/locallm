from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

Direction3 = Entity(
    model='cube', scale=(GRID_SIZE + 2, 0.3, 0.3),
    color=color.rgb(60, 60, 80), y=0.15, z=-(HALF + 0.65)
)
Direction3 = Entity(
    model='cube', scale=(GRID_SIZE + 2, 0.3, 0.3),
    color=color.rgb(60, 60, 80), y=0.15, z=HALF + 0.65
)
Direction3 = Entity(
    model='cube', scale=(0.3, 0.3, GRID_SIZE + 2),
    color=color.rgb(60, 60, 80), y=0.15, x=-(HALF + 0.65)
)
Direction3 = Entity(
    model='cube', scale=(0.3, 0.3, GRID_SIZE + 2),
    color=color.rgb(60, 60, 80), y=0.15, x=HALF + 0.65
)

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    color=color.rgb(34, 85, 34), y=-0.05
)

for i in range(GRID_SIZE + 1):
    pos = -HALF + i
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02),
           color=color.rgb(50, 110, 50), y=0.01, z=pos)
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE),
           color=color.rgb(50, 110, 50), y=0.01, x=pos)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  scale=1.0, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    scale=1.2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = (0, 0)
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.25
current_speed = base_speed
speed_increment = 0.008
min_speed = 0.08

snake_head_color = color.rgb(0, 200, 50)
snake_body_color = color.rgb(0, 160, 40)
food_color = color.rgb(255, 50, 50)


def grid_to_world(gx, gy):
    wx = gx - HALF + 0.5
    wz = gy - HALF + 0.5
    return wx, wz


def create_snake_segment(gx, gy, is_head=False):
    wx, wz = grid_to_world(gx, gy)
    seg = Entity(
        model='cube',
        scale=(0.9, 0.9, 0.9),
        position=(wx, 0.45, wz),
        color=snake_head_color if is_head else snake_body_color
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set(snake_positions)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    wx, wz = grid_to_world(*food_pos)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.8, 0.8, 0.8),
        position=(wx, 0.5, wz), color=food_color
    )


def init_game():
    global snake_segments, snake_direction, next_direction
    global score, game_over, move_timer, current_speed
    global food_entity, food_pos, snake_positions

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = base_speed

    start_x = GRID_SIZE // 4
    start_y = GRID_SIZE // 2
    snake_positions = [(start_x, start_y)]

    for i, (gx, gy) in enumerate(snake_positions):
        seg = create_snake_segment(gx, gy, is_head=(i == 0))
        snake_segments.append(seg)

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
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


def update(input):
    global move_timer, snake_direction, next_direction
    global score, current_speed, snake_positions

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head_gx, head_gy = snake_positions[0]
    dx, dy = snake_direction
    new_gx = head_gx + dx
    new_gy = head_gy + dy

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    if (new_gx, new_gy) in snake_positions:
        end_game()
        return

    ate = (new_gx == food_pos[0] and new_gy == food_pos[1])

    if not ate:
        old_tail = snake_positions.pop()
        old_tail_seg = snake_segments.pop()
        destroy(old_tail_seg)

    snake_positions.insert(0, (new_gx, new_gy))

    new_seg = create_snake_segment(new_gx, new_gy, is_head=True)
    snake_segments.insert(0, new_seg)

    if len(snake_segments) > 1:
        snake_segments[1].color = snake_body_color

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, base_speed - score * speed_increment)
        speed_level = int((base_speed - current_speed) / speed_increment) + 1
        speed_text.text = f'Speed: {speed_level}'
        spawn_food()


init_game()
app.run()
