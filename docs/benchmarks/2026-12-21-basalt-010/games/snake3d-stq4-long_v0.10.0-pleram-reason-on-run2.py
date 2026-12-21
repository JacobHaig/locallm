from ursina import *
import random
import math

GRID = 20
HALF = GRID / 2

def world(x, z):
    return Vec3(x - HALF + 0.5, 0.5, z - HALF + 0.5)

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (0, 26, 22)
camera.rotation = (52, 0, 0)

# board
Entity(model='plane', scale=(GRID, 1, GRID), color=color.from_hex('#223322'), y=0)

# border walls
wall_c = color.from_hex('#556655')
Entity(model='cube', position=(0, 0.25, -HALF - 0.5), scale=(GRID + 2, 0.5, 1), color=wall_c)
Entity(model='cube', position=(0, 0.25, HALF + 0.5), scale=(GRID + 2, 0.5, 1), color=wall_c)
Entity(model='cube', position=(-HALF - 0.5, 0.25, 0), scale=(1, 0.5, GRID + 2), color=wall_c)
Entity(model='cube', position=(HALF + 0.5, 0.25, 0), scale=(1, 0.5, GRID + 2), color=wall_c)

food_ent = Entity(model='cube', scale=0.8, color=color.red)

score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
gameover_text = Text(text='', position=(0, 0), scale=4, color=color.red, origin=(0, 0), enabled=False)

snake = []
snake_entities = []
direction = Vec3(1, 0)
pending_dir = Vec3(1, 0)
food = (0, 0)
score = 0
game_over = False
move_interval = 0.22
timer = 0.0


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    food = random.choice(free)


def rebuild_snake_visuals():
    global snake_entities
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube', scale=0.95))
    while len(snake_entities) > len(snake):
        destroy(snake_entities.pop())
    for i, e in enumerate(snake_entities):
        e.position = world(*snake[i])
        e.color = color.lime if i == 0 else color.dark_green


def reset():
    global snake, direction, pending_dir, score, game_over
    global move_interval, timer, food_ent
    snake = [(5, 10), (4, 10), (3, 10), (2, 10)]
    direction = Vec3(1, 0)
    pending_dir = Vec3(1, 0)
    score = 0
    game_over = False
    move_interval = 0.22
    timer = 0.0
    gameover_text.enabled = False
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    spawn_food()
    food_ent.enabled = True
    rebuild_snake_visuals()
    food_ent.position = world(*food)


def game_over_now():
    global game_over
    game_over = True
    gameover_text.enabled = True
    gameover_text.text = 'GAME OVER\nScore: %d\nPress R to restart' % score


def move():
    global snake, food, score, move_interval
    head = (snake[0][0] + int(direction.x), snake[0][1] + int(direction.y))

    # wall collision
    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
        game_over_now()
        return

    growing = (head == food)
    body_to_check = snake if growing else snake[:-1]
    if head in body_to_check:
        game_over_now()
        return

    snake.insert(0, head)
    if growing:
        score += 1
        move_interval = max(0.07, 0.22 - score * 0.005)
        spawn_food()
    else:
        snake.pop()

    rebuild_snake_visuals()
    food_ent.position = world(*food)


def update():
    global timer, game_over
    score_text.text = 'Score: %d' % score
    if game_over:
        return
    # animate food
    food_ent.y = 0.5 + 0.15 * math.sin(time.real_time * 4)
    food_ent.rotation_y += 90 * time.dt

    timer += time.dt
    if timer >= move_interval:
        timer = 0.0
        direction = pending_dir
        move()


def input(key):
    global pending_dir, game_over
    if key == 'r' and game_over:
        reset()
        return
    dirs = {
        'w': Vec3(0, -1), 'arrow up': Vec3(0, -1),
        's': Vec3(0, 1), 'arrow down': Vec3(0, 1),
        'a': Vec3(-1, 0), 'arrow left': Vec3(-1, 0),
        'd': Vec3(1, 0), 'arrow right': Vec3(1, 0),
    }
    if key in dirs and not game_over:
        d = dirs[key]
        # prevent reversing (compare with pending direction)
        if abs(d.x + pending_dir.x) > 0.1 or abs(d.y + pending_dir.y) > 0.1:
            pending_dir = d


reset()
app.run()
