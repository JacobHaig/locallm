from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.008

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
    color=color.from_hex('#2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE), shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE),
           position=(i - 0.5, 0.01, GRID_SIZE / 2 - 0.5),
           color=color.from_hex('#1a3a1a'), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02),
           position=(GRID_SIZE / 2 - 0.5, 0.01, i - 0.5),
           color=color.from_hex('#1a3a1a'), parent=grid_lines)

wall_color = color.from_hex('#8B4513')
wall_height = 1.0
wall_thickness = 0.3
walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(GRID_SIZE / 2 - 0.5, wall_height / 2, -wall_thickness / 2), color=wall_color))
walls.append(Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(GRID_SIZE / 2 - 0.5, wall_height / 2, GRID_SIZE - 0.5 + wall_thickness / 2), color=wall_color))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
                    position=(-wall_thickness / 2, wall_height / 2, GRID_SIZE / 2 - 0.5), color=wall_color))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE),
                    position=(GRID_SIZE - 0.5 + wall_thickness / 2, wall_height / 2, GRID_SIZE / 2 - 0.5), color=wall_color))

snake_segments = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
current_speed = BASE_SPEED
move_timer = 0.0
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)


def grid_to_world(x, z):
    return Vec3(x * CELL_SIZE, 0.5, z * CELL_SIZE)


def create_snake_segment(pos):
    return Entity(model='cube', scale=(0.9, 0.9, 0.9), position=grid_to_world(pos[0], pos[1]),
                  color=color.from_hex('#00cc44'), shader=lit_with_shadows_shader)


def create_food(pos):
    e = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=grid_to_world(pos[0], pos[1]),
               color=color.red, shader=lit_with_shadows_shader)
    return e


def spawn_food():
    global food_entity, food_position
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = create_food(food_position)


def init_game():
    global snake_segments, snake_direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity, food_position

    for s in snake_segments:
        destroy(s)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = create_snake_segment((start_x - i, start_z))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True
    score_text.text = f'Score: {score}'


def update(dt):
    global move_timer, snake_direction, next_direction, score, current_speed, game_over

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0.0

    snake_direction = next_direction

    head = snake_segments[-1]
    new_x = int(head.x) + snake_direction[0]
    new_z = int(head.z) + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for i, seg in enumerate(snake_segments):
        if i < len(snake_segments) - 1:
            if int(seg.x) == new_x and int(seg.z) == new_z:
                end_game()
                return

    ate = (new_x == int(food_entity.x) and new_z == int(food_entity.z))

    if not ate:
        old_seg = snake_segments.pop(0)
        destroy(old_seg)

    new_seg = create_snake_segment((new_x, new_z))
    snake_segments.append(new_seg)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()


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


init_game()
app.run()
