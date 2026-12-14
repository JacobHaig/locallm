from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=2, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        x=pos,
        y=0.01,
        color=color.hex('#3a7a33'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        z=pos,
        y=0.01,
        color=color.hex('#3a7a33'),
        parent=grid_lines
    )

for x_sign in [-1, 1]:
    Entity(
        model='cube',
        scale=(0.3, 0.5, GRID_SIZE * CELL_SIZE + 0.6),
        x=x_sign * (GRID_SIZE * CELL_SIZE / 2 + 0.15),
        y=0.25,
        color=color.hex('#8B4513'),
        shader=lit_with_shadows_shader
    )
for z_sign in [-1, 1]:
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 0.6, 0.5, 0.3),
        z=z_sign * (GRID_SIZE * CELL_SIZE / 2 + 0.15),
        y=0.25,
        color=color.hex('#8B4513'),
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.gray,
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    origin=(0, 0),
    font='Consolas'
)

restart_text = Text(
    text='',
    position=(0, -0.08),
    scale=2,
    color=color.yellow,
    origin=(0, 0),
    font='Consolas'
)

title_text = Text(
    text='3D SNAKE',
    position=(0, 0.45),
    scale=2.5,
    color=color.hex('#44ff44'),
    origin=(0, 0),
    font='Consolas'
)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
head_entity = None


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [
        (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
        if (x, z) not in occupied
    ]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    wx, wz = grid_to_world(*food_position)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=color.hex('#ff3333'),
        shader=lit_with_shadows_shader
    )
    food_entity.y = CELL_SIZE * 0.4


def create_snake():
    global snake_segments, head_entity
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [
        (start_x, start_z),
        (start_x, start_z - 1),
        (start_x, start_z - 2),
    ]
    for i, seg in enumerate(snake_segments):
        wx, wz = grid_to_world(*seg)
        if i == 0:
            head_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=color.hex('#00cc44'),
                shader=lit_with_shadows_shader
            )
        else:
            shade = max(0.3, 1.0 - i * 0.03)
            c = color.rgb(
                int(0 * shade),
                int(180 * shade),
                int(60 * shade)
            )
            Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=(wx, CELL_SIZE * 0.4, wz),
                color=c,
                shader=lit_with_shadows_shader,
                name=f'snake_{i}'
            )


def clear_snake_visuals():
    global head_entity
    if head_entity:
        destroy(head_entity)
        head_entity = None
    for e in scene.entities:
        if e.name and e.name.startswith('snake_'):
            destroy(e)


def update_snake_visuals():
    global head_entity
    for e in list(scene.entities):
        if e.name and e.name.startswith('snake_'):
            destroy(e)

    for i in range(len(snake_segments) - 1, 0, -1):
        seg = snake_segments[i]
        wx, wz = grid_to_world(*seg)
        shade = max(0.3, 1.0 - i * 0.02)
        c = color.rgb(
            int(0 * shade),
            int(180 * shade),
            int(60 * shade)
        )
        Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.4, wz),
            color=c,
            shader=lit_with_shadows_shader,
            name=f'snake_{i}'
        )

    head_seg = snake_segments[0]
    hx, hz = grid_to_world(*head_seg)
    if head_entity:
        head_entity.position = (hx, CELL_SIZE * 0.45, hz)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'
    if head_entity:
        head_entity.color = color.hex('#ff0000')


def restart_game():
    global score, game_over, current_speed, move_timer
    global snake_direction, next_direction
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    snake_direction = (0, 1)
    next_direction = (0, 1)
    game_over_text.text = ''
    restart_text.text = ''
    score_text.text = 'Score: 0'
    clear_snake_visuals()
    create_snake()
    spawn_food()
    update_snake_visuals()


def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer, score, game_over, current_speed
    global snake_direction, next_direction

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        end_game()
        return

    if new_head in snake_segments:
        end_game()
        return

    snake_segments.insert(0, new_head)

    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {current_speed:.1f}'
        spawn_food()
    else:
        snake_segments.pop()

    update_snake_visuals()

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = CELL_SIZE * 0.4 + 0.1 * abs(sin(time.time * 3))


create_snake()
spawn_food()
update_snake_visuals()

app.run()
