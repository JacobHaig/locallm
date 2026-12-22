from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02), y=0.01, z=pos, color=grid_line_color)
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE), y=0.01, x=pos, color=grid_line_color)

wall_mat = color.from_hex('#8B4513')
wall_h = 0.5
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF + wall_t / 2, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.light_gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

SNAKE_HEAD_COLOR = color.from_hex('#00cc44')
SNAKE_BODY_COLOR = color.from_hex('#009933')
FOOD_COLOR = color.from_hex('#ff2200')

snake_entities = []
food_entity = None
snake_body = []
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
base_speed = 4.0
speed_multiplier = 1.0
food_anim_timer = 0.0


def grid_to_world(gx, gz):
    return (gx - HALF + 0.5, 0.5, gz - HALF + 0.5)


def create_snake_segment(gx, gz, is_head=False):
    x, y, z = grid_to_world(gx, gz)
    e = Entity(
        model='cube',
        position=(x, y, z),
        scale=(0.9, 0.9, 0.9),
        color=SNAKE_HEAD_COLOR if is_head else SNAKE_BODY_COLOR,
        shader=lit_with_shadows_shader
    )
    return e


def spawn_food():
    global food_entity
    occupied = set(snake_body)
    free = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free.append((x, z))
    if not free:
        end_game()
        return
    pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    x, y, z = grid_to_world(pos[0], pos[1])
    food_entity = Entity(
        model='cube',
        position=(x, y, z),
        scale=(0.7, 0.7, 0.7),
        color=FOOD_COLOR,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_entities, snake_body, direction, next_direction, score
    global game_over, move_timer, speed_multiplier, food_entity

    for e in snake_entities:
        destroy(e)
    if food_entity:
        destroy(food_entity)

    snake_entities = []
    snake_body = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    speed_multiplier = 1.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_z))
        e = create_snake_segment(gx, start_z, is_head=(i == 0))
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global direction, next_direction, score, game_over, move_timer, speed_multiplier, food_anim_timer

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    interval = 1.0 / (base_speed * speed_multiplier)

    if move_timer >= interval:
        move_timer -= interval
        direction = next_direction

        head = snake_body[0]
        new_head = (head[0] + direction[0], head[1] + direction[1])

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            end_game()
            return

        if new_head in snake_body:
            end_game()
            return

        snake_body.insert(0, new_head)
        e = create_snake_segment(nx, nz, is_head=True)
        snake_entities.insert(0, e)

        if len(snake_entities) > 1:
            snake_entities[1].color = SNAKE_BODY_COLOR

        if new_head == (int((food_entity.x + HALF - 0.5)), int((food_entity.z + HALF - 0.5))):
            score += 1
            score_text.text = f'Score: {score}'
            speed_multiplier += 0.05
            speed_text.text = f'Speed: {speed_multiplier:.1f}'
            spawn_food()
        else:
            tail = snake_body.pop()
            if snake_entities:
                destroy(snake_entities.pop())

    if food_entity and not game_over:
        food_anim_timer += time.dt
        food_entity.y = 0.5 + 0.15 * abs(sin(food_anim_timer * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
