from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray(0.3)
FLOOR_COLOR = color.gray(0.15)
GRID_LINE_COLOR = color.gray(0.3)

base_speed = 0.15
speed_increase = 0.002
min_speed = 0.05

game_over = False
score = 0
move_timer = 0
current_speed = base_speed

snake = []
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food_position = None

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receive_shadow=True
)

grid_lines = []
offset = (GRID_SIZE * CELL_SIZE) / 2 - CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos = -offset - CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
        color=GRID_LINE_COLOR
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
        color=GRID_LINE_COLOR
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', position=(0, wall_height/2, half + wall_thickness/2),
       scale=(GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_height, wall_thickness),
       color=WALL_COLOR, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height/2, -half - wall_thickness/2),
       scale=(GRID_SIZE * CELL_SIZE + wall_thickness*2, wall_height, wall_thickness),
       color=WALL_COLOR, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half + wall_thickness/2, wall_height/2, 0),
       scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       color=WALL_COLOR, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half - wall_thickness/2, wall_height/2, 0),
       scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       color=WALL_COLOR, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.3)

snake_entities = []
food_entity = None


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.5, z)


def create_snake_segment(gx, gz):
    world_pos = grid_to_world(gx, gz)
    e = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader,
        cast_shadow=True
    )
    snake_entities.append(e)
    return e


def spawn_food():
    global food_position, food_entity
    occupied = set((s[0], s[1]) for s in snake)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(food_position[0], food_position[1])
    food_entity = Entity(
        model='cube',
        position=world_pos,
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader,
        cast_shadow=True
    )


def init_game():
    global snake, direction, next_direction, game_over, score, current_speed, move_timer
    global food_position, food_entity

    snake = []
    snake_entities.clear()
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    game_over = False
    score = 0
    current_speed = base_speed
    move_timer = 0

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        snake.append((start_x - i, start_z))

    for seg in snake:
        create_snake_segment(seg[0], seg[1])

    score_text.text = 'Score: 0'
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update():
    global direction, next_direction, game_over, score, current_speed, move_timer

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0
        direction = next_direction
        move_snake()


def move_snake():
    global snake, direction, score, current_speed

    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.z))

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    if new_head in snake:
        end_game()
        return

    snake.insert(0, new_head)
    create_snake_segment(new_head[0], new_head[1])

    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(min_speed, base_speed - score * speed_increase)
        spawn_food()
    else:
        old = snake.pop()
        if snake_entities:
            destroy(snake_entities.pop())

    for i, seg in enumerate(snake):
        if i < len(snake_entities):
            world_pos = grid_to_world(seg[0], seg[1])
            snake_entities[i].position = world_pos
            if i == 0:
                snake_entities[i].color = color.green
            else:
                t = i / len(snake)
                snake_entities[i].color = color.lerp(color.green, color.dark_green, t)


init_game()
app.run()
