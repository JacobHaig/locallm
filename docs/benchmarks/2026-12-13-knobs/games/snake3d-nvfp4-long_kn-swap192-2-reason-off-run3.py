from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.color = color.rgb(20, 20, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
       y=-0.05, color=color.rgb(40, 80, 40), shader=lit_with_shadows_shader)

grid_line_color = color.rgb(50, 100, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(100, 60, 30)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.5), origin=(0, 0), scale=3,
                      color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.35), origin=(0, 0),
                    scale=2, color=color.yellow, enabled=False)

snake_segments = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.35, z)


def spawn_food():
    global food_entity
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=grid_to_world(fx, fz),
                         color=color.rgb(255, 50, 50),
                         shader=lit_with_shadows_shader)
    food_entity.grid_x = fx
    food_entity.grid_z = fz


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                     position=grid_to_world(start_x, start_z - i),
                     color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
                     shader=lit_with_shadows_shader)
        seg.grid_x = start_x
        seg.grid_z = start_z - i
        snake_segments.append(seg)


def reset_game():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, speed_level, food_entity

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        reset_game()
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


def update():
    global direction, next_direction, score, move_timer, current_speed, speed_level

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_x = head.grid_x + direction[0]
    new_z = head.grid_z + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_z == new_z:
            end_game()
            return

    ate = False
    if food_entity and new_x == food_entity.grid_x and new_z == food_entity.grid_z:
        ate = True

    if not ate:
        tail = snake_segments[-1]
        tail_pos = Vec3(tail.position)
        for seg in snake_segments[:-1]:
            new_seg = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                             position=Vec3(seg.position),
                             color=seg.color,
                             shader=lit_with_shadows_shader)
            new_seg.grid_x = seg.grid_x
            new_seg.grid_z = seg.grid_z
            snake_segments.insert(snake_segments.index(seg) + 1, new_seg)
        destroy(tail)

    head.position = grid_to_world(new_x, new_z)
    head.grid_x = new_x
    head.grid_z = new_z

    if ate:
        score += 1
        score_text.text = f'Score: {score}'

        tail = snake_segments[-1]
        new_seg = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                         position=Vec3(tail.position),
                         color=color.rgb(0, 160, 0),
                         shader=lit_with_shadows_shader)
        new_seg.grid_x = tail.grid_x
        new_seg.grid_z = tail.grid_z
        snake_segments.append(new_seg)

        speed_level = score // 3 + 1
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {speed_level}'

        spawn_food()


create_snake()
spawn_food()

app.run()
