import random
from ursina import Ursina, Entity, Text, color, camera, window, AmbientLight, destroy

GRID = 20
app = Ursina()
window.title = 'Snake'

camera.position = (0, 17, -12)
camera.rotation_x = 50

AmbientLight(color=color.white)

ground = Entity(model='plane', scale=(GRID, 1, GRID), color=color.gray, position=(0, -0.05, 0))

wall_color = color.black
for pos, scale in [
    ((0, 0.5, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5)),
    ((0, 0.5, GRID / 2 + 0.25), (GRID + 1, 1, 0.5)),
    ((-GRID / 2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
    ((GRID / 2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
]:
    Entity(model='cube', scale=scale, position=pos, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.85), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER - Press R', position=(0, 0), scale=3, color=color.red, visible=False)

snake = []
direction = (1, 0)
next_direction = (1, 0)
food = (0, 0)
score = 0
step_interval = 0.16
timer = 0
game_over = False
snake_entities = []
food_entity = None


def world_pos(x, z):
    return (x - (GRID - 1) / 2, 0.5, z - (GRID - 1) / 2)


def update_score():
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_entity
    snake_set = set(snake)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_set]
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red)
    food_entity.position = world_pos(food[0], food[1])


def sync_entities():
    global snake_entities
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85))
        snake_entities.append(e)
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, (x, z) in enumerate(snake):
        e = snake_entities[i]
        e.position = world_pos(x, z)
        e.color = color.yellow if i == 0 else color.green


def end_game():
    global game_over
    game_over = True
    game_over_text.visible = True


def reset():
    global snake, direction, next_direction, food, score, step_interval, timer, game_over
    snake = [(9, 9), (8, 9), (7, 9)]
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    step_interval = 0.16
    timer = 0
    game_over = False
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    spawn_food()
    sync_entities()
    update_score()
    game_over_text.visible = False


def step():
    global snake, direction, food, score, step_interval, game_over
    if next_direction != (-direction[0], -direction[1]):
        direction = next_direction
    head = snake[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])
    if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
        end_game()
        return
    will_eat = new_head == food
    if will_eat:
        snake.insert(0, new_head)
        score += 1
        step_interval = max(0.05, step_interval - 0.008)
        spawn_food()
    else:
        body = snake[:-1] if len(snake) > 1 else []
        if new_head in body:
            end_game()
            return
        snake.insert(0, new_head)
        snake.pop()
    sync_entities()
    update_score()


def set_dir(dx, dz):
    global next_direction
    if (dx, dz) == (-direction[0], -direction[1]):
        return
    next_direction = (dx, dz)


def on_key_down(key):
    if key == 'r':
        reset()
        return
    if game_over:
        return
    if key in ('up', 'w'):
        set_dir(0, 1)
    elif key in ('down', 's'):
        set_dir(0, -1)
    elif key in ('left', 'a'):
        set_dir(-1, 0)
    elif key in ('right', 'd'):
        set_dir(1, 0)


def update(dt):
    global timer
    if game_over:
        return
    timer += dt
    if timer >= step_interval:
        timer = 0
        step()
    if food_entity is not None:
        food_entity.rotation_y += dt * 3


reset()
app.run()
