from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.from_hex('#2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, double_sided=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', position=(pos, 0.01, 0),
        scale=(0.03, 0.01, GRID_SIZE), color=color.rgba(255, 255, 255, 40)
    ))
    grid_lines.append(Entity(
        model='cube', position=(0, 0.01, pos),
        scale=(GRID_SIZE, 0.01, 0.03), color=color.rgba(255, 255, 255, 40)
    ))

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            wx = x - HALF + 0.5
            wz = z - HALF + 0.5
            Entity(
                model='cube', position=(wx, 0.005, wz),
                scale=(CELL_SIZE, 0.005, CELL_SIZE),
                color=color.from_hex('#3a6b33')
            )

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', position=(0, wall_h / 2, -HALF - wall_t / 2),
       scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_h / 2, HALF + wall_t / 2),
       scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', position=(-HALF - wall_t / 2, wall_h / 2, 0),
       scale=(wall_t, wall_h, GRID_SIZE), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', position=(HALF + wall_t / 2, wall_h / 2, 0),
       scale=(wall_t, wall_h, GRID_SIZE), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.12), origin='center',
                    scale=1.8, color=color.yellow, font='VeraMono.ttf')

SNAKE_HEAD_COLOR = color.from_hex('#00cc44')
SNAKE_BODY_COLOR = color.from_hex('#009933')
FOOD_COLOR = color.from_hex('#ff2200')

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
base_speed = 0.22
min_speed = 0.07
speed_level = 1
occupied = set()


def grid_to_world(gx, gz):
    return Vec3(gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def create_snake():
    global snake_segments, snake_body, occupied
    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    snake_body = [(start_x, start_z)]
    occupied = set(snake_body)
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    for i, (gx, gz) in enumerate(snake_body):
        w = grid_to_world(gx, gz)
        c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_BODY_COLOR
        e = Entity(model='cube', position=w, scale=(0.9, 0.9, 0.9),
                   color=c, shader=lit_with_shadows_shader)
        snake_segments.append(e)


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    w = grid_to_world(pos[0], pos[1])
    food_entity = Entity(model='cube', position=(w.x, 0.5, w.z),
                         scale=(0.7, 0.7, 0.7), color=FOOD_COLOR,
                         shader=lit_with_shadows_shader)
    food_entity.rotation_y = 45


def animate_food():
    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = 0.5 + 0.15 * abs(sin(time.time * 3))


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    for seg in snake_segments:
        seg.color = color.red


def get_speed():
    global speed_level
    speed_level = 1 + score // 5
    return max(min_speed, base_speed - (speed_level - 1) * 0.015)


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return
    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def restart_game():
    global score, game_over, direction, next_direction, move_timer, occupied
    score = 0
    game_over = False
    direction = (0, 1)
    next_direction = (0, 1)
    move_timer = 0
    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    create_snake()
    spawn_food()


def update():
    global direction, next_direction, score, move_timer, occupied

    animate_food()

    if game_over:
        return

    move_timer += time.dt
    speed = get_speed()
    speed_text.text = f'Speed: {speed_level}'

    if move_timer < speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_body[-1]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in occupied:
        end_game()
        return

    ate = False
    if food_entity and new_head == (
            int(food_entity.x + HALF), int(food_entity.z + HALF)):
        ate = True

    if not ate:
        old = snake_body.pop(0)
        occupied.discard(old)
        if snake_segments:
            destroy(snake_segments.pop(0))

    snake_body.append(new_head)
    occupied.add(new_head)

    w = grid_to_world(new_head[0], new_head[1])
    head_entity = Entity(model='cube', position=w, scale=(0.9, 0.9, 0.9),
                         color=SNAKE_HEAD_COLOR, shader=lit_with_shadows_shader)
    snake_segments.append(head_entity)

    if len(snake_segments) > 1:
        snake_segments[0].color = SNAKE_HEAD_COLOR
        for i in range(1, len(snake_segments)):
            snake_segments[i].color = SNAKE_BODY_COLOR

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()

    for i, seg in enumerate(snake_segments):
        target = grid_to_world(snake_body[i][0], snake_body[i][1])
        seg.y = 0.5 + 0.05 * sin(time.time * 5 + i * 0.3)


create_snake()
spawn_food()

app.run()
