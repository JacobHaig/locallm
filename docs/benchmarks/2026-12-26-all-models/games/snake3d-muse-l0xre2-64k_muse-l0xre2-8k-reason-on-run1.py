from ursina import *
import random

window.title = '3D Snake'
window.size = (1280, 720)
window.exit_button.enabled = True
window.fps_counter.enabled = True

GRID_SIZE = 20

snake = []
snake_entities = []
food_entity = None
food_pos = None
direction = (1, 0)
pending_direction = (1, 0)
score = 0
game_over = False
move_interval = 0.28
move_timer = 0.0

camera.position = (0, 26, 18)
camera.look_at((0, 0, 0))
camera.fov = 55

score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2, color=color.white, background=True)
game_over_text = Text(text='', position=(0, 0), scale=4, color=color.red, background=True)


def grid_to_world(gx, gy):
    return (gx - (GRID_SIZE - 1) / 2, 0.5, gy - (GRID_SIZE - 1) / 2)


def make_board():
    for gx in range(GRID_SIZE):
        for gy in range(GRID_SIZE):
            x = gx - (GRID_SIZE - 1) / 2
            z = gy - (GRID_SIZE - 1) / 2
            tile_color = color.white if (gx + gy) % 2 == 0 else color.gray
            Cube(position=(x, -0.1, z), scale=(1, 0.2, 1), color=tile_color, texture='white_cube')
    for i in range(-1, GRID_SIZE + 1):
        Cube(position=(i - (GRID_SIZE - 1) / 2, 0.5, -(GRID_SIZE + 1) / 2), scale=(1.2, 1, 1.2), color=color.dark_gray, texture='white_cube')
        Cube(position=(i - (GRID_SIZE - 1) / 2, 0.5, (GRID_SIZE + 1) / 2), scale=(1.2, 1, 1.2), color=color.dark_gray, texture='white_cube')
    for i in range(GRID_SIZE):
        Cube(position=(-(GRID_SIZE + 1) / 2, 0.5, i - (GRID_SIZE - 1) / 2), scale=(1.2, 1, 1.2), color=color.dark_gray, texture='white_cube')
        Cube(position=((GRID_SIZE + 1) / 2, 0.5, i - (GRID_SIZE - 1) / 2), scale=(1.2, 1, 1.2), color=color.dark_gray, texture='white_cube')


def spawn_food():
    global food_entity, food_pos
    if food_entity:
        food_entity.destroy()
        food_entity = None
    while True:
        candidate = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if candidate not in snake:
            break
    food_pos = candidate
    food_entity = Cube(position=grid_to_world(food_pos), scale=0.6, color=color.red, texture='white_cube')


def reset_game():
    global snake, snake_entities, food_entity, direction, pending_direction
    global score, game_over, move_interval, move_timer
    for entity in snake_entities:
        entity.destroy()
    snake_entities = []
    if food_entity:
        food_entity.destroy()
        food_entity = None
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    game_over = False
    move_interval = 0.28
    move_timer = 0.0
    score_text.text = f'Score: {score}'
    game_over_text.text = ''
    for index, cell in enumerate(snake):
        snake_entities.append(Cube(
            position=grid_to_world(cell),
            scale=1.0 if index == 0 else 0.9,
            color=color.yellow if index == 0 else color.green,
            texture='white_cube'
        ))
    spawn_food()


def step_snake():
    global direction, score, game_over, move_interval
    if pending_direction != (-direction[0], -direction[1]):
        direction = pending_direction
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over = True
        game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
        return
    eating = new_head == food_pos
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        game_over = True
        game_over_text.text = f'GAME OVER\nScore: {score}\nPress R to restart'
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.08, move_interval - 0.005)
        spawn_food()
    else:
        snake.pop()
    while len(snake_entities) < len(snake):
        snake_entities.append(Cube(position=(0, 0.5, 0), scale=0.9, color=color.green, texture='white_cube'))
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    for index, cell in enumerate(snake):
        entity = snake_entities[index]
        entity.position = grid_to_world(cell)
        entity.scale = 1.0 if index == 0 else 0.9
        entity.color = color.yellow if index == 0 else color.green


def update():
    global move_timer
    if food_entity:
        food_entity.rotation_y += time.dt * 120
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()


def input(key):
    global pending_direction, game_over
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('right', 'd'):
        pending_direction = (1, 0)
    elif key in ('left', 'a'):
        pending_direction = (-1, 0)
    elif key in ('up', 'w'):
        pending_direction = (0, -1)
    elif key in ('down', 's'):
        pending_direction = (0, 1)


make_board()
reset_game()
application.run()
