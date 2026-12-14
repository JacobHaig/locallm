from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_SIZE = GRID_SIZE * CELL_SIZE

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(BOARD_SIZE, 0.1, BOARD_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = -BOARD_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(BOARD_SIZE, 0.02, 0.02), y=0.01, position=(0, 0.01, pos), color=color.rgb(28, 100, 28))
    Entity(model='cube', scale=(0.02, 0.02, BOARD_SIZE), y=0.01, position=(pos, 0.01, 0), color=color.rgb(28, 100, 28))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
wall_t = 0.3
Entity(model='cube', scale=(BOARD_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-BOARD_SIZE / 2 - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(BOARD_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=BOARD_SIZE / 2 + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, BOARD_SIZE), y=wall_h / 2, x=-BOARD_SIZE / 2 - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, BOARD_SIZE), y=wall_h / 2, x=BOARD_SIZE / 2 + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

snake_segments = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
base_speed = 0.2
speed = base_speed
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.4, z)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_body)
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
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        position=grid_to_world(pos[0], pos[1]),
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def init_game():
    global snake_body, direction, next_direction, score, game_over, speed, move_timer
    global food_entity, game_over_text, snake_segments

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_body = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    speed_text.text = ''

    for i, (gx, gz) in enumerate(snake_body):
        c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 100, 0), i / len(snake_body))
        seg = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=grid_to_world(gx, gz),
            color=c,
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def update_snake():
    global snake_body, direction, next_direction, score, speed, move_timer

    direction = next_direction
    head = snake_body[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake_body:
        end_game()
        return

    snake_body.insert(0, new_head)

    if new_head == food_entity.food_pos:
        score += 10
        score_text.text = f'Score: {score}'
        speed = max(0.06, base_speed - score * 0.003)
        speed_text.text = f'Speed: {speed:.2f}s'
        spawn_food()
    else:
        snake_body.pop()

    for i, seg in enumerate(snake_segments):
        seg.animate_position(grid_to_world(snake_body[i][0], snake_body[i][1]), duration=speed * 0.8, curve=curve.linear)
        t = i / len(snake_body)
        seg.color = color.lerp(color.rgb(0, 220, 0), color.rgb(0, 80, 0), t)

    if food_entity:
        food_entity.y = 0.4 + abs(sin(time.real_time * 3)) * 0.2
        food_entity.rotation_y += 90 * time.dt


def input(key):
    global direction, next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed:
        move_timer = 0
        update_snake()


init_game()
app.run()
