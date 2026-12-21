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
GRID_LINE_COLOR = color.gray(0.25)

base_speed = 0.15
speed_increment = 0.002
min_speed = 0.05

move_time = base_speed
score = 0
game_over = False
snake = []
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
food = None
food_entity = None
snake_entities = []
move_timer = 0.0

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=GRID_LINE_COLOR
    )
    v_line = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=GRID_LINE_COLOR
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0))
instructions_text = Text(text='Arrow Keys / WASD to move | R to restart',
                         position=(-0.85, -0.45), scale=1.2, color=color.gray(0.7))


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, CELL_SIZE / 2, z)


def spawn_food():
    global food, food_entity
    occupied = set((s[0], s[1]) for s in snake)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food = random.choice(free_cells)
    if food_entity is None:
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )
    pos = grid_to_world(*food)
    food_entity.position = pos
    food_entity.y = CELL_SIZE * 0.5


def create_snake_segment(gx, gz):
    ent = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        color=SNAKE_COLOR,
        shader=lit_with_shadows_shader
    )
    pos = grid_to_world(gx, gz)
    ent.position = pos
    return ent


def init_game():
    global snake, direction, next_direction, score, game_over, move_time, snake_entities, move_timer
    snake = []
    snake_entities = []
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_time = base_speed
    move_timer = 0.0
    game_over_text.text = ''
    score_text.text = 'Score: 0'

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake.append((gx, start_z))
        ent = create_snake_segment(gx, start_z)
        snake_entities.append(ent)

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'


def update():
    global direction, next_direction, score, game_over, move_time, move_timer

    if game_over:
        if held_keys['r']:
            for ent in snake_entities:
                destroy(ent)
            init_game()
        return

    if held_keys['r']:
        for ent in snake_entities:
            destroy(ent)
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
    if move_timer >= move_time:
        move_timer = 0.0
        direction = next_direction

        head = snake[-1]
        new_x = head[0] + int(direction.x)
        new_z = head[1] + int(direction.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            end_game()
            return

        if (new_x, new_z) in snake:
            end_game()
            return

        snake.append((new_x, new_z))
        ent = create_snake_segment(new_x, new_z)
        snake_entities.append(ent)

        if (new_x, new_z) == food:
            score += 1
            score_text.text = f'Score: {score}'
            move_time = max(min_speed, base_speed - score * speed_increment)
            tail = snake.pop(0)
            if snake_entities:
                destroy(snake_entities.pop(0))
            spawn_food()
        else:
            snake.pop(0)
            if snake_entities:
                destroy(snake_entities.pop(0))

    if food_entity and not game_over:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.5 + abs(sin(time.time() * 3)) * 0.2

    for i, ent in enumerate(snake_entities):
        if i < len(snake):
            target = grid_to_world(snake[i][0], snake[i][1])
            ent.position = lerp(ent.position, target, time.dt * 15)


init_game()
app.run()
