from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE / 2

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

snake_segments = []
snake_direction = RIGHT
next_direction = RIGHT
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0.0
current_speed = BASE_SPEED
score_text = None
game_over_text = None
restart_text = None
snake_body_entities = []
snake_head_entity = None
food_entity = None
grid_lines = []


def grid_to_world(gx, gy):
    wx = gx - HALF + 0.5
    wz = gy - HALF + 0.5
    return Vec3(wx, 0.5, wz)


def world_to_grid(entity):
    gx = int(entity.x + HALF)
    gy = int(entity.z + HALF)
    return gx, gy


def is_valid_position(pos):
    gx, gy = pos
    if gx < 0 or gx >= GRID_SIZE or gy < 0 or gy >= GRID_SIZE:
        return False
    for seg in snake_segments:
        if seg[0] == gx and seg[1] == gy:
            return False
    return True


def spawn_food():
    global food_entity, food_position
    if food_entity:
        destroy(food_entity)
    free_cells = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if is_valid_position((x, y)):
                free_cells.append((x, y))
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    world_pos = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        color=color.red,
        scale=(0.8, 0.8, 0.8),
        position=world_pos,
        shader=lit_with_shadows_shader
    )


def create_board():
    floor = Entity(
        model='cube',
        color=color.rgb(34, 85, 34),
        scale=(GRID_SIZE, 0.1, GRID_SIZE),
        position=(0, -0.05, 0),
        shader=lit_with_shadows_shader
    )
    wall_color = color.rgb(80, 80, 80)
    wall_height = 0.5
    wall_thickness = 0.2
    for i in range(GRID_SIZE + 1):
        pos = i - HALF
        Entity(model='cube', color=wall_color, scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
               position=(0, wall_height / 2, pos), shader=lit_with_shadows_shader)
        Entity(model='cube', color=wall_color, scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness * 2),
               position=(pos, wall_height / 2, 0), shader=lit_with_shadows_shader)
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                world_pos = grid_to_world(i, j)
                Entity(model='cube', color=color.rgb(40, 100, 40), scale=(0.95, 0.02, 0.95),
                       position=(world_pos.x, 0.01, world_pos.z), shader=lit_with_shadows_shader)


def create_snake():
    global snake_segments, snake_head_entity, snake_body_entities, snake_direction, next_direction
    snake_segments = []
    snake_body_entities = []
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_segments.append((start_x - i, start_y))
    snake_direction = RIGHT
    next_direction = RIGHT
    for i, seg in enumerate(snake_segments):
        world_pos = grid_to_world(*seg)
        if i == 0:
            ent = Entity(model='cube', color=color.rgb(0, 200, 0), scale=(0.9, 0.9, 0.9),
                         position=world_pos, shader=lit_with_shadows_shader)
            snake_head_entity = ent
        else:
            shade = max(100, 200 - i * 15)
            ent = Entity(model='cube', color=color.rgb(0, shade, 0), scale=(0.85, 0.85, 0.85),
                         position=world_pos, shader=lit_with_shadows_shader)
            snake_body_entities.append(ent)


def update_snake_visuals():
    for i, ent in enumerate(snake_body_entities):
        if i < len(snake_segments) - 1:
            seg = snake_segments[i + 1]
            world_pos = grid_to_world(*seg)
            ent.position = world_pos
    if snake_head_entity and len(snake_segments) > 0:
        world_pos = grid_to_world(*snake_segments[0])
        snake_head_entity.position = world_pos


def add_segment():
    global snake_body_entities
    last_seg = snake_segments[-1]
    new_seg = (last_seg[0], last_seg[1])
    snake_segments.append(new_seg)
    world_pos = grid_to_world(*new_seg)
    shade = max(100, 200 - len(snake_body_entities) * 10)
    ent = Entity(model='cube', color=color.rgb(0, shade, 0), scale=(0.85, 0.85, 0.85),
                 position=world_pos, shader=lit_with_shadows_shader)
    snake_body_entities.append(ent)


def end_game():
    global game_over, game_over_text, restart_text
    game_over = True
    if snake_head_entity:
        snake_head_entity.color = color.rgb(150, 0, 0)
    game_over_text = Text(text='GAME OVER', position=(0, 0.15, 0), scale=3,
                          color=color.red, origin=(0, 0), font='Consolas')
    restart_text = Text(text='Press R to restart', position=(0, 0.05, 0), scale=1.5,
                        color=color.white, origin=(0, 0), font='Consolas')


def restart_game():
    global score, game_over, current_speed, move_timer, game_over_text, restart_text, score_text
    if game_over_text:
        destroy(game_over_text)
    if restart_text:
        destroy(restart_text)
    for ent in snake_body_entities:
        destroy(ent)
    if snake_head_entity:
        destroy(snake_head_entity)
    if food_entity:
        destroy(food_entity)
    score = 0
    game_over = False
    current_speed = BASE_SPEED
    move_timer = 0.0
    score_text.text = f'Score: {score}'
    create_snake()
    spawn_food()


def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            restart_game()
        return
    if key in ('up arrow', 'w'):
        if next_direction != DOWN:
            next_direction = UP
    elif key in ('down arrow', 's'):
        if next_direction != UP:
            next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if next_direction != RIGHT:
            next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if next_direction != LEFT:
            next_direction = RIGHT


def update(input):
    global snake_direction, next_direction, move_timer, current_speed, score, score_text, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < 1.0 / current_speed:
        return

    move_timer = 0.0
    snake_direction = next_direction
    head = snake_segments[0]
    new_head = (head[0] + int(snake_direction.x), head[1] + int(snake_direction.z))

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments[:-1]:
        if seg[0] == new_head[0] and seg[1] == new_head[1]:
            end_game()
            return

    snake_segments.insert(0, new_head)

    ate = False
    if food_position and new_head[0] == food_position[0] and new_head[1] == food_position[1]:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = min(MAX_SPEED, BASE_SPEED + score * SPEED_INCREMENT)

    if not ate:
        snake_segments.pop()

    if ate:
        add_segment()
        spawn_food()

    update_snake_visuals()


create_board()
create_snake()
spawn_food()

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, font='Consolas')

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))

app.run()
