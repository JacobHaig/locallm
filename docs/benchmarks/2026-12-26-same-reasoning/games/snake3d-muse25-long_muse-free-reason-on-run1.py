from ursina import *
import random

GRID_SIZE = 20

app = Ursina()
camera.position = Vector3(0, 19, 13)
camera.look_at(Vector3(0, 0, 0))
camera.fov = 55


def grid_to_world(pos):
    return Vector3(pos[0] - 9.5, 0, pos[1] - 9.5)


# Floor base
Entity(model='cube', scale=(21, 0.2, 21), position=(0, -0.6, 0),
       color=Color(0.12, 0.18, 0.12))

# Checkerboard tiles
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        col = Color(0.24, 0.33, 0.24) if (x + y) % 2 == 0 else Color(0.32, 0.42, 0.32)
        Entity(model='cube', scale=(0.96, 0.2, 0.96),
               position=(x - 9.5, -0.1, y - 9.5), color=col)

# Walls
Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, -10.5), color=color.orange)
Entity(model='cube', scale=(22, 1, 1), position=(0, 0.5, 10.5), color=color.orange)
Entity(model='cube', scale=(1, 1, 22), position=(-10.5, 0.5, 0), color=color.orange)
Entity(model='cube', scale=(1, 1, 22), position=(10.5, 0.5, 0), color=color.orange)

score_text = Text(text='Score: 0', position=(-0.9, 0.92, 0),
                  origin=(-1, 1), scale=1.5, color=color.white)
hint_text = Text(text='Arrows / WASD to move - R to restart', position=(0.9, 0.92, 0),
                 origin=(1, 1), scale=1.0, color=color.white)
game_over_text = Text(text='GAME OVER - Press R to Restart', position=(0, 0, 0),
                      origin=(0, 0), scale=2.5, color=color.red, visible=False)

food_entity = Entity(model='cube', scale=0.7, color=color.red, position=Vector3(0, 0, 0))

snake = [(9, 10), (8, 10), (7, 10)]
desired_direction = (1, 0)
score = 0
move_interval = 0.22
move_timer = 0.0
game_over = False
food_pos = (0, 0)
snake_entities = []


def spawn_food():
    global food_pos
    while True:
        candidate = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if candidate not in snake:
            food_pos = candidate
            break
    food_entity.position = grid_to_world(food_pos)
    food_entity.visible = True


def update_snake_visuals():
    while len(snake_entities) < len(snake):
        e = Entity(model='cube', scale=0.9, color=color.green,
                   position=Vector3(0, 0, 0), visible=False)
        snake_entities.append(e)
    for i, seg in enumerate(snake):
        e = snake_entities[i]
        e.position = grid_to_world(seg)
        e.visible = True
        if i == 0:
            e.color = Color(0.6, 1.0, 0.4)
            e.scale = 1.0
        else:
            e.color = color.green
            e.scale = 0.9
    for e in snake_entities[len(snake):]:
        e.visible = False


def set_game_over():
    global game_over
    game_over = True
    game_over_text.visible = True
    if snake_entities:
        snake_entities[0].color = color.red


def set_direction(new_dir):
    global desired_direction
    if new_dir == desired_direction:
        return
    if new_dir[0] == -desired_direction[0] and new_dir[1] == -desired_direction[1]:
        return
    desired_direction = new_dir


def move_snake():
    global score, move_interval
    if game_over:
        return
    new_head = (snake[0][0] + desired_direction[0],
                snake[0][1] + desired_direction[1])
    if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
        set_game_over()
        return
    will_eat = (new_head == food_pos)
    body_to_check = snake if will_eat else snake[:-1]
    if new_head in body_to_check:
        set_game_over()
        return
    snake.insert(0, new_head)
    if will_eat:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(0.07, move_interval - 0.008)
        spawn_food()
    else:
        snake.pop()
    update_snake_visuals()


def reset_game():
    global snake, desired_direction, score, move_interval, move_timer, game_over
    snake = [(9, 10), (8, 10), (7, 10)]
    desired_direction = (1, 0)
    score = 0
    move_interval = 0.22
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()
    update_snake_visuals()


def input(key):
    if key == 'r':
        reset_game()
        return
    if game_over:
        return
    if key in ('up arrow', 'w'):
        set_direction((0, -1))
    elif key in ('down arrow', 's'):
        set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        set_direction((1, 0))


def update():
    global move_timer
    if game_over:
        return
    food_entity.rotation.y += 120 * time.dt
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        move_snake()


reset_game()
app.run()
