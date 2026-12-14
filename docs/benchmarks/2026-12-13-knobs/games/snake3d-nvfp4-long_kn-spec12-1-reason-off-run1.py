from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_DECREASE = 0.004

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=floor, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(28, 100, 28))
    Entity(parent=floor, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(28, 100, 28))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='', position=(0, -0.15), scale=1.5,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
snake_material = lit_with_shadows_shader
food_entity = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
grow_pending = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube', scale=(0.7, 0.7, 0.7),
        position=grid_to_world(fx, fz),
        color=color.red, shader=snake_material
    )
    food_entity.grid_x = fx
    food_entity.grid_z = fz


def create_snake():
    global snake_segments
    start_x, start_z = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube', scale=(0.85, 0.85, 0.85),
            position=grid_to_world(gx, start_z),
            color=color.lime if i == 0 else color.green,
            shader=snake_material
        )
        seg.grid_x = gx
        seg.grid_z = start_z
        snake_segments.append(seg)


def reset_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, grow_pending, food_entity

    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    grow_pending = 0

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.text = 'Press R to restart'
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        if game_over:
            reset_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def update(input):
    global direction, next_direction, score, game_over
    global move_timer, current_speed, grow_pending

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_x = head.grid_x + int(direction.x)
    new_z = head.grid_z + int(direction.z)

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_z == new_z:
            end_game()
            return

    snake_segments.insert(0, Entity(
        model='cube', scale=(0.85, 0.85, 0.85),
        position=grid_to_world(new_x, new_z),
        color=color.lime, shader=snake_material
    ))
    snake_segments[0].grid_x = new_x
    snake_segments[0].grid_z = new_z

    if len(snake_segments) > 1:
        snake_segments[1].color = color.lime

    ate = False
    if food_entity and new_x == food_entity.grid_x and new_z == food_entity.grid_z:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        grow_pending += 1
        current_speed = max(SPEED_MIN, current_speed - SPEED_DECREASE)
        spawn_food()

    if not ate:
        for seg in snake_segments[1:-1]:
            seg.color = color.green
        destroy(snake_segments[-1])
        snake_segments.pop()
    else:
        for seg in snake_segments[1:-1]:
            seg.color = color.green


reset_game()
app.run()
