from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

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
    position=(0, -0.05, 0),
    color=color.color(40, 60, 40),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
               position=(0, 0.01, pos), color=color.color(0, 0, 50))
    v = Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.01, 0), color=color.color(0, 0, 50))

wall_color = color.color(200, 180, 100)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(0, wall_h / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(0, wall_h / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(0, 0), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, visible=False)
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=1.8, color=color.white, visible=False)

snake_segments = []
food_entity = None
snake_body = []
direction = (0, 1)
next_direction = (0, 1)
score = 0
speed = BASE_SPEED
move_timer = 0.0
game_over = False
paused = False


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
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
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.food_pos = pos


def create_snake():
    global snake_segments, snake_body
    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    snake_body = [(start_x, start_z)]
    snake_segments = []
    for i, (gx, gz) in enumerate(snake_body):
        shade = max(60, 180 - i * 5)
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, gz),
            color=color.color(120, 70, shade // 3),
            shader=lit_with_shadows_shader
        )
        snake_segments.append(seg)


def add_segment():
    gx, gz = snake_body[-1]
    shade = max(60, 180 - len(snake_body) * 5)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=color.color(120, 70, shade // 3),
        shader=lit_with_shadows_shader
    )
    snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.visible = True
    restart_text.text = 'Press R to restart'
    restart_text.visible = True


def restart():
    global snake_segments, snake_body, direction, next_direction
    global score, speed, move_timer, game_over, food_entity

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_segments = []
    snake_body = []
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    speed = BASE_SPEED
    move_timer = 0.0
    game_over = False

    score_text.text = 'Score: 0'
    game_over_text.visible = False
    restart_text.visible = False

    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart()
        return

    if game_over:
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


def update(input_dt):
    global direction, next_direction, score, speed, move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    interval = 1.0 / speed

    if move_timer < interval:
        return

    move_timer -= interval

    direction = next_direction

    head_x, head_z = snake_body[-1]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_z))

    ate = False
    if food_entity and (new_x, new_z) == food_entity.food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)

    if not ate:
        old = snake_body.pop(0)
        if snake_segments:
            destroy(snake_segments[0])
            snake_segments.pop(0)

    if ate:
        add_segment()
        spawn_food()

    for i, (gx, gz) in enumerate(snake_body):
        if i < len(snake_segments):
            target = vec3(grid_to_world(gx, gz))
            snake_segments[i].x = target.x
            snake_segments[i].y = target.y
            snake_segments[i].z = target.z

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.4 + 0.15 * abs(sin(time.time * 3))


create_snake()
spawn_food()

app.run()
