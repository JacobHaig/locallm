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

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

board_parent = Entity()

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        color = color.gray if (x + z) % 2 == 0 else color.dark_gray
        Entity(
            model='cube',
            position=(x * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2,
                      -0.05,
                      z * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2),
            scale=(CELL_SIZE, 0.1, CELL_SIZE),
            color=color,
            parent=board_parent,
            shader=lit_with_shadows_shader
        )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, sc in wall_positions:
    Entity(model='cube', position=pos, scale=sc, color=color.brown,
           collider='box', shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=2, color=color.red)
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=1.2, color=color.yellow)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = None
game_active = True
move_timer = 0
current_speed = BASE_SPEED
score = 0


def grid_to_world(gx, gz):
    wx = gx * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    wz = gz * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    return (wx, CELL_SIZE / 2, wz)


def spawn_food():
    global food_entity, food_position
    occupied = set((s.grid_x, s.grid_z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', position=grid_to_world(*food_position),
                         scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                         color=color.red, shader=lit_with_shadows_shader)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gz = start_z - i
        seg = Entity(model='cube', position=grid_to_world(start_x, gz),
                     scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     color=color.green if i == 0 else color.dark_green,
                     shader=lit_with_shadows_shader)
        seg.grid_x = start_x
        seg.grid_z = gz
        snake_segments.append(seg)


def end_game():
    global game_active
    game_active = False
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def restart_game():
    global game_active, score, current_speed, move_timer
    global snake_direction, next_direction
    game_active = True
    score = 0
    current_speed = BASE_SPEED
    move_timer = 0
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''
    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_active
    if not game_active:
        if key == 'r':
            restart_game()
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
    global move_timer, snake_direction, next_direction
    global score, current_speed, game_active

    if not game_active:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]
    new_x = head.grid_x + snake_direction[0]
    new_z = head.grid_z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_z == new_z:
            end_game()
            return

    ate = (new_x == food_position[0] and new_z == food_position[1])

    new_seg = Entity(model='cube', position=grid_to_world(new_x, new_z),
                     scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                     color=color.dark_green, shader=lit_with_shadows_shader)
    new_seg.grid_x = new_x
    new_seg.grid_z = new_z

    snake_segments.insert(0, new_seg)

    if not ate:
        old = snake_segments.pop()
        destroy(old)
    else:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()

    for i, seg in enumerate(snake_segments):
        if i == 0:
            seg.color = color.green
        else:
            seg.color = color.dark_green


create_snake()
spawn_food()

app.run()
