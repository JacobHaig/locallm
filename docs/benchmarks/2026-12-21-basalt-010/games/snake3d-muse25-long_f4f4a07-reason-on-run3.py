from ursina import *
import random

GRID_SIZE = 20
OFFSET = -GRID_SIZE / 2 + 0.5

snake = []
snake_entities = []
direction = Vector2(1, 0)
direction_queue = []
food_pos = Vector2(10, 10)
score = 0
move_interval = 0.18
move_timer = 0.0
game_over = False

app = Ursina(title='3D Snake', borderless=False, vsync=True)
window.color = color.rgb(20, 20, 30)

camera.position = Vector3(0, 21, 13)
camera.look_at(Vector3(0, 0, 0))

# Board tiles
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.rgb(40, 70, 40) if (x + z) % 2 == 0 else color.rgb(55, 95, 55)
        Entity(
            model='cube',
            scale=(1, 0.4, 1),
            position=(x + OFFSET, 0, z + OFFSET),
            color=tile_color,
        )

# Walls
Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1), position=(0, 0.75, -GRID_SIZE / 2 - 1), color=color.gray)
Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1), position=(0, 0.75, GRID_SIZE / 2 + 1), color=color.gray)
Entity(model='cube', scale=(1, 1.5, GRID_SIZE + 2), position=(-GRID_SIZE / 2 - 1, 0.75, 0), color=color.gray)
Entity(model='cube', scale=(1, 1.5, GRID_SIZE + 2), position=(GRID_SIZE / 2 + 1, 0.75, 0), color=color.gray)

score_text = Text(text='Score: 0', x=-0.85, y=0.9, scale=2.5, origin=(-1, 0), color=color.white)
help_text = Text(text='Use Arrow Keys or WASD to move', x=0, y=-0.92, scale=1.5, origin=(0, 0), color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', x=0, y=0, scale=3.5, origin=(0, 0), color=color.red)
game_over_text.visible = False

food = Entity(model='cube', scale=0.7, color=color.red, position=Vector3(0, 0.55, 0))


def grid_to_world(pos):
    return Vector3(pos.x + OFFSET, 0.65, pos.y + OFFSET)


def spawn_food():
    global food_pos
    while True:
        pos = Vector2(random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if pos not in snake:
            food_pos = pos
            break
    food.position = Vector3(food_pos.x + OFFSET, 0.55, food_pos.y + OFFSET)


def set_direction(new_dir):
    last = direction_queue[-1] if direction_queue else direction
    if new_dir == last:
        return
    if new_dir.x == -last.x and new_dir.y == -last.y:
        return
    if len(direction_queue) < 2:
        direction_queue.append(new_dir)


def reset_game():
    global snake, snake_entities, direction, direction_queue
    global score, move_interval, move_timer, game_over

    for entity in snake_entities:
        destroy(entity)

    snake_entities = []
    snake = [Vector2(5, 10), Vector2(4, 10), Vector2(3, 10)]
    direction = Vector2(1, 0)
    direction_queue = []
    score = 0
    move_interval = 0.18
    move_timer = 0.0
    game_over = False

    score_text.text = 'Score: 0'
    game_over_text.visible = False

    for pos in snake:
        entity = Entity(model='cube', scale=0.9, position=grid_to_world(pos), color=color.green)
        snake_entities.append(entity)
    snake_entities[0].color = color.lime

    spawn_food()


def end_game():
    global game_over
    if game_over:
        return
    game_over = True
    game_over_text.visible = True
    score_text.text = f'Score: {score}'


def move_snake():
    global direction, score, move_interval
    if game_over:
        return

    if direction_queue:
        direction = direction_queue.pop(0)

    new_head = snake[0] + direction

    if new_head.x < 0 or new_head.x >= GRID_SIZE or new_head.y < 0 or new_head.y >= GRID_SIZE:
        end_game()
        return

    eating = (new_head == food_pos)

    if eating and new_head in snake:
        end_game()
        return
    if not eating and new_head in snake[:-1]:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        new_entity = Entity(model='cube', scale=0.9, position=grid_to_world(snake[-1]), color=color.green)
        snake_entities.append(new_entity)
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.07, move_interval - 0.008)
        spawn_food()
    else:
        snake.pop()

    for i, pos in enumerate(snake):
        snake_entities[i].position = grid_to_world(pos)
        snake_entities[i].color = color.lime if i == 0 else color.green


def input(key):
    if key == 'r' and game_over:
        reset_game()
        return
    if game_over:
        return
    if key in ('up', 'w'):
        set_direction(Vector2(0, -1))
    elif key in ('down', 's'):
        set_direction(Vector2(0, 1))
    elif key in ('left', 'a'):
        set_direction(Vector2(-1, 0))
    elif key in ('right', 'd'):
        set_direction(Vector2(1, 0))


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        move_snake()
    food.rotation.y += time.dt * 120


reset_game()
app.run()
