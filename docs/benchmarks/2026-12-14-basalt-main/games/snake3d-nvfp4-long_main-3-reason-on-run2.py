from ursina import *
import random

GRID = 20


def cell_to_world(col, row):
    return Vec3(col - GRID / 2 + 0.5, 0.5, row - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

# --- Scene ---
floor = Entity(model='plane', scale=GRID, texture='white_cube',
               texture_scale=(GRID, GRID), color=color.hex('#3a6b3a'),
               y=0, double_sided=True)

wall_color = color.hex('#555566')
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_color, texture='white_cube')
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wall_color, texture='white_cube')
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_color, texture='white_cube')
Entity(model='cube', scale=(1, 1, GRID + 1), position=(GRID / 2 + 0.5, 0.5, 0), color=wall_color, texture='white_cube')

camera.position = (0, 22, 20)
camera.look_at(Vec3(0, 0, 0))

score_text = Text(text='', position=(-0.87, 0.45), scale=2, color=color.white)
message_text = Text(text='', position=(0, 0.1), origin=(0, 0), scale=3, color=color.yellow)

# --- Game state ---
snake = []
snake_entities = []
direction = Vec3(1, 0, 0)
next_dir = Vec3(1, 0, 0)
food = None
food_entity = None
score = 0
game_over = False
move_timer = 0.0


def step_delay():
    return max(0.07, 0.22 - score * 0.004)


def make_body_entity(pos, is_head=False):
    return Entity(model='cube', scale=0.9, texture='white_cube',
                  color=color.lime if not is_head else color.hex('#00c853'),
                  position=cell_to_world(*pos))


def spawn_food():
    global food, food_entity
    free = [(c, r) for c in range(GRID) for r in range(GRID)
            if (c, r) not in snake]
    if not free:
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.75, texture='white_cube',
                             color=color.red, position=cell_to_world(*food))
    food_entity.position = cell_to_world(*food)


def reset_game():
    global snake, snake_entities, direction, next_dir, score, game_over, move_timer, food, food_entity
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = Vec3(1, 0, 0)
    next_dir = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    food = None
    for i, pos in enumerate(snake):
        snake_entities.append(make_body_entity(pos, is_head=(i == 0)))
    spawn_food()
    message_text.text = ''
    score_text.text = f'Score: {score}'


def game_over_step():
    global game_over
    game_over = True
    message_text.text = 'GAME OVER - press R to restart'


def step():
    global direction, next_dir, snake, score, food
    direction = next_dir
    new_head = (snake[0][0] + int(direction.x), snake[0][1] + int(direction.z))
    eating = (new_head == food)
    body_to_check = snake if eating else snake[:-1]
    c, r = new_head
    if not (0 <= c < GRID and 0 <= r < GRID) or new_head in body_to_check:
        game_over_step()
        return
    snake.insert(0, new_head)
    if eating:
        score += 1
        snake_entities.append(make_body_entity(snake[-1]))
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    for i, pos in enumerate(snake):
        snake_entities[i].position = cell_to_world(*pos)


def update():
    global move_timer
    if food_entity is not None:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.5 + abs(sin(time.time * 4)) * 0.15
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= step_delay():
        move_timer = 0.0
        step()


def input(key):
    global direction, next_dir
    if game_over:
        if key == 'r':
            reset_game()
        return
    if key in ('w', 'arrow up') and direction != Vec3(0, 0, 1):
        next_dir = Vec3(0, 0, -1)
    elif key in ('s', 'arrow down') and direction != Vec3(0, 0, -1):
        next_dir = Vec3(0, 0, 1)
    elif key in ('a', 'arrow left') and direction != Vec3(1, 0, 0):
        next_dir = Vec3(-1, 0, 0)
    elif key in ('d', 'arrow right') and direction != Vec3(-1, 0, 0):
        next_dir = Vec3(1, 0, 0)


reset_game()
app.run()
