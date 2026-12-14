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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', position=(pos, 0.06, 0),
           scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE), color=color.hex('3a7a33'))
    Entity(parent=grid_lines, model='cube', position=(0, 0.06, pos),
           scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03), color=color.hex('3a7a33'))

wall_color = color.hex('8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', position=(0, wall_height / 2, half),
       scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height / 2, -half),
       scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half, wall_height / 2, 0),
       scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half, wall_height / 2, 0),
       scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.8, color=color.white, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.2, color=color.orange, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=3, color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin=(0.5, 0.5),
                    scale=1.5, color=color.yellow, font='Consolas', enabled=False)

snake_segments = []
snake_material = lit_with_shadows_shader
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
move_interval = BASE_SPEED


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_y) for s in snake_segments)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fy = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(fx, fy),
        scale=(0.7, 0.7, 0.7),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.grid_x = fx
    food_entity.grid_y = fy


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x
        gy = start_y - i
        seg = Entity(
            model='cube',
            position=grid_to_world(gx, gy),
            scale=(0.85, 0.85, 0.85),
            color=color.hex('00cc44') if i == 0 else color.hex('009933'),
            shader=lit_with_shadows_shader
        )
        seg.grid_x = gx
        seg.grid_y = gy
        snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    for seg in snake_segments:
        seg.color = color.hex('660000')
    if food_entity:
        food_entity.color = color.hex('660000')


def restart_game():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, move_interval
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_interval = BASE_SPEED
    game_over_text.enabled = False
    restart_text.enabled = False
    score_text.text = 'Score: 0'
    speed_text.text = ''
    create_snake()
    spawn_food()


def update_speed():
    global current_speed, move_interval
    current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
    move_interval = current_speed
    speed_text.text = f'Speed: {((BASE_SPEED - current_speed) / BASE_SPEED * 100):.0f}% faster'


def input(key):
    global direction, next_direction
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


def move_snake():
    global direction, next_direction, score, game_over

    direction = next_direction
    head = snake_segments[0]
    new_gx = head.grid_x + direction[0]
    new_gy = head.grid_y + direction[1]

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_gx and seg.grid_y == new_gy:
            end_game()
            return

    ate = False
    if food_entity and new_gx == food_entity.grid_x and new_gy == food_entity.grid_y:
        ate = True

    new_head = Entity(
        model='cube',
        position=grid_to_world(new_gx, new_gy),
        scale=(0.85, 0.85, 0.85),
        color=color.hex('00ff55'),
        shader=lit_with_shadows_shader
    )
    new_head.grid_x = new_gx
    new_head.grid_y = new_gy

    old_head_color = snake_segments[0].color
    snake_segments[0].color = color.hex('00cc44')

    snake_segments.insert(0, new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        update_speed()
        spawn_food()
        new_head.scale = (0.95, 0.95, 0.95)
        invoke(setattr, new_head, 'scale', (0.85, 0.85, 0.85), duration=0.15)
    else:
        tail = snake_segments.pop()
        destroy(tail)


def update():
    global move_timer
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()

    if food_entity and not game_over:
        food_entity.y = 0.4 + abs(sin(time.time() * 3)) * 0.2
        food_entity.rotation_y += time.dt * 90


create_snake()
spawn_food()

app.run()
