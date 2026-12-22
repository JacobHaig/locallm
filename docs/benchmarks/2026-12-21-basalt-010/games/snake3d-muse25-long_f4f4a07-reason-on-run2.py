from ursina import *
import random

GRID_SIZE = 20

snake = []
snake_entities = []
direction = (1, 0)
next_direction = (1, 0)
food_pos = None
food = None
score = 0
game_over = False
move_timer = 0.0


def grid_to_world(x, y, height=0.5):
    return Vec3(x - GRID_SIZE / 2 + 0.5, height, y - GRID_SIZE / 2 + 0.5)


def get_move_interval():
    return max(0.08, 0.24 - score * 0.006)


def create_board():
    Entity(model='cube', position=Vec3(0, -0.5, 0), scale=(22, 1, 22), color=Vec4(0.15, 0.15, 0.18, 1))
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            tile_color = Vec4(0.22, 0.58, 0.28, 1) if (x + y) % 2 == 0 else Vec4(0.27, 0.68, 0.34, 1)
            Entity(
                model='cube',
                position=grid_to_world(x, y, 0.0),
                scale=(0.95, 0.2, 0.95),
                color=tile_color,
            )


def create_walls():
    wall_color = Vec4(0.4, 0.4, 0.45, 1)
    Entity(model='cube', position=Vec3(0, 0.5, -10.5), scale=(21, 1, 1), color=wall_color)
    Entity(model='cube', position=Vec3(0, 0.5, 10.5), scale=(21, 1, 1), color=wall_color)
    Entity(model='cube', position=Vec3(-10.5, 0.5, 0), scale=(1, 1, 21), color=wall_color)
    Entity(model='cube', position=Vec3(10.5, 0.5, 0), scale=(1, 1, 21), color=wall_color)


def spawn_food():
    global food_pos, food
    while True:
        candidate = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if candidate not in snake:
            food_pos = candidate
            break
    if food is None:
        food = Entity(
            model='cube',
            position=grid_to_world(food_pos[0], food_pos[1], 0.6),
            scale=0.7,
            color=Vec4(1, 0.25, 0.25, 1),
        )
    else:
        food.position = grid_to_world(food_pos[0], food_pos[1], 0.6)
        food.visible = True


def update_snake_entities():
    for entity, pos in zip(snake_entities, snake):
        entity.position = grid_to_world(pos[0], pos[1], 0.6)


def reset_game():
    global snake, direction, next_direction, score, game_over, move_timer
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    for entity in snake_entities:
        destroy(entity)
    snake_entities.clear()
    for i, pos in enumerate(snake):
        entity = Entity(
            model='cube',
            position=grid_to_world(pos[0], pos[1], 0.6),
            scale=0.9 if i == 0 else 0.85,
            color=Vec4(0.35, 0.95, 0.45, 1) if i == 0 else Vec4(0.2, 0.7, 0.32, 1),
        )
        snake_entities.append(entity)
    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.visible = False


def do_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = Vec4(1, 0.25, 0.25, 1)


def move_snake():
    global direction, next_direction, score
    if game_over:
        return
    direction = next_direction
    head_x, head_y = snake[0]
    new_head = (head_x + direction[0], head_y + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        do_game_over()
        return
    eating = new_head == food_pos
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        do_game_over()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        new_entity = Entity(
            model='cube',
            position=grid_to_world(snake[-1][0], snake[-1][1], 0.6),
            scale=0.85,
            color=Vec4(0.2, 0.7, 0.32, 1),
        )
        snake_entities.append(new_entity)
        spawn_food()
        score_text.text = f'Score: {score}'
    else:
        snake.pop()
    update_snake_entities()


def input(key):
    global next_direction
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('up', 'w'):
        if (0, 1) != (-direction[0], -direction[1]):
            next_direction = (0, 1)
    elif key in ('down', 's'):
        if (0, -1) != (-direction[0], -direction[1]):
            next_direction = (0, -1)
    elif key in ('left', 'a'):
        if (-1, 0) != (-direction[0], -direction[1]):
            next_direction = (-1, 0)
    elif key in ('right', 'd'):
        if (1, 0) != (-direction[0], -direction[1]):
            next_direction = (1, 0)


def update():
    global move_timer
    if food is not None:
        food.rotation_y += time.dt * 120
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= get_move_interval():
        move_timer = 0.0
        move_snake()


app = Ursina(title='3D Snake')
window.size = (1024, 768)
window.fps_counter = False
camera.position = Vec3(0, 22, -15)
camera.rotation_x = 55
camera.fov = 60

create_board()
create_walls()

score_text = Text(text='Score: 0', x=-0.85, y=0.45, scale=2, origin=Vec2(-1, 1), color=Vec4(1, 1, 1, 1))
game_over_text = Text(text='GAME OVER\nPress R to Restart', x=0, y=0, scale=3, origin=Vec2(0, 0), color=Vec4(1, 0.3, 0.3, 1))
hint_text = Text(text='Arrow Keys / WASD to Move', x=0, y=-0.9, scale=1.2, origin=Vec2(0, -1), color=Vec4(1, 1, 1, 0.8))

reset_game()
app.run()
