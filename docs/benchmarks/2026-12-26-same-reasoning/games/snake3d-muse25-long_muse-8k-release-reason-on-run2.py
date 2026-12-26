from ursina import *
import random

GRID_SIZE = 20

app = Ursina()
window.title = "3D Snake"

camera.position = vec3(0, 22, -16)
camera.look_at(vec3(0, 0, 0))

snake = []
snake_entities = []
direction = (1, 0)
pending_direction = None
food_pos = None
food = None
score = 0
playing = False
move_timer = 0.0
move_interval = 0.30


def world_pos(gx, gz):
    return vec3(gx - 9.5, 0.5, gz - 9.5)


for gx in range(GRID_SIZE):
    for gz in range(GRID_SIZE):
        tile_color = color.rgb(80, 80, 80) if (gx + gz) % 2 == 0 else color.rgb(60, 60, 60)
        Entity(model='cube', position=vec3(gx - 9.5, -0.05, gz - 9.5), scale=(1, 0.1, 1), color=tile_color)

Entity(model='cube', position=vec3(0, 0.5, -10.5), scale=(21, 1, 1), color=color.rgb(30, 30, 30))
Entity(model='cube', position=vec3(0, 0.5, 10.5), scale=(21, 1, 1), color=color.rgb(30, 30, 30))
Entity(model='cube', position=vec3(-10.5, 0.5, 0), scale=(1, 1, 21), color=color.rgb(30, 30, 30))
Entity(model='cube', position=vec3(10.5, 0.5, 0), scale=(1, 1, 21), color=color.rgb(30, 30, 30))

score_text = Text(text='Score: 0', position=(-0.87, 0.92), scale=2, origin=(-1, 1))
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0.1), scale=3, origin=(0, 0), color=color.red)
game_over_text.visible = False
Text(text='Arrow Keys / WASD to move', position=(0, -0.92), scale=1.2, origin=(0, -1))


def spawn_food():
    global food, food_pos
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in snake]
    if not free_cells:
        return
    food_pos = random.choice(free_cells)
    if food is None:
        food = Entity(model='cube', position=world_pos(*food_pos), scale=0.7, color=color.red)
    else:
        food.position = world_pos(*food_pos)
        food.visible = True


def game_over():
    global playing
    playing = False
    game_over_text.visible = True


def reset_game():
    global snake, snake_entities, direction, pending_direction, score, playing, move_timer, move_interval
    for entity in snake_entities:
        destroy(entity)
    snake = [(9, 10), (8, 10), (7, 10)]
    snake_entities = []
    for i, pos in enumerate(snake):
        entity_color = color.rgb(140, 255, 140) if i == 0 else color.rgb(40, 180, 40)
        snake_entities.append(Entity(model='cube', position=world_pos(*pos), scale=0.9, color=entity_color))
    direction = (1, 0)
    pending_direction = None
    score = 0
    playing = True
    move_timer = 0.0
    move_interval = 0.30
    score_text.text = f'Score: {score}'
    game_over_text.visible = False
    spawn_food()


def move_snake():
    global snake, snake_entities, direction, pending_direction, score, move_interval
    if not playing:
        return
    if pending_direction is not None:
        if pending_direction != (-direction[0], -direction[1]):
            direction = pending_direction
        pending_direction = None
    new_head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        game_over()
        return
    will_eat = (new_head == food_pos)
    body_to_check = snake if will_eat else snake[:-1]
    if new_head in body_to_check:
        game_over()
        return
    snake.insert(0, new_head)
    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.08, move_interval - 0.01)
        snake_entities.insert(0, Entity(model='cube', position=world_pos(*new_head), scale=0.9, color=color.rgb(140, 255, 140)))
        spawn_food()
    else:
        snake.pop()
        tail_entity = snake_entities.pop()
        destroy(tail_entity)
    for i, (entity, pos) in enumerate(zip(snake_entities, snake)):
        entity.position = world_pos(*pos)
        entity.color = color.rgb(140, 255, 140) if i == 0 else color.rgb(40, 180, 40)


def input(key, *args):
    global pending_direction
    if key == 'r':
        reset_game()
        return
    if not playing:
        return
    new_dir = None
    if key in ('up', 'w'):
        new_dir = (0, 1)
    elif key in ('down', 's'):
        new_dir = (0, -1)
    elif key in ('left', 'a'):
        new_dir = (-1, 0)
    elif key in ('right', 'd'):
        new_dir = (1, 0)
    if new_dir is not None and new_dir != direction and new_dir != (-direction[0], -direction[1]):
        pending_direction = new_dir


def update():
    global move_timer
    if food:
        food.rotation.y += 90 * time.dt
    if not playing:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()


reset_game()
app.run()
