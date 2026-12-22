from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)
window.fps_counter.enabled = False

CAM_POS = Vec3(0, 24, 20)
camera.position = CAM_POS
camera.rotation = (48, 0, 0)
camera.fov = 60

# ground
Entity(model='plane', scale=(200, 1, 200), color=color.rgb(15, 15, 25), position=(0, -0.51, 0))
# board
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(40, 90, 50), position=(0, 0, 0))

# walls
wall_c = color.rgb(90, 90, 110)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, -HALF - 1), color=wall_c)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, HALF + 1), color=wall_c)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-HALF - 1, 0.5, 0), color=wall_c)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(HALF + 1, 0.5, 0), color=wall_c)

score_text = Text(text='Score: 0', x=-0.85, y=0.42, scale=1.5,
                  color=color.gold, origin=(-0.5, 0.5))
over_text = Text(text='GAME OVER\nPress R to restart', x=0, y=0, scale=2,
                 origin=(0, 0), color=color.red, enabled=False)


def cell_to_world(x, z):
    return Vec3(x - HALF, 0.5, z - HALF)


snake = []
segments = []
direction = Vec2(0, -1)
turn_queue = []
score = 0
game_over = False
move_interval = 0.18
move_timer = 0
food = None
food_pos = None


def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, color=color.red,
                  position=cell_to_world(*food_pos))
    food.y = 0.6


def reset_game():
    global snake, segments, direction, turn_queue, score
    global game_over, move_interval, move_timer
    for s in segments:
        destroy(s)
    if food:
        destroy(food)
    segments = []
    snake = [(5, 10), (4, 10), (3, 10)]
    direction = Vec2(0, -1)
    turn_queue = []
    score = 0
    game_over = False
    move_interval = 0.18
    move_timer = 0
    for i, (x, z) in enumerate(snake):
        t = i / max(1, len(snake) - 1)
        c = color.lerp(color.lerp(color.green, color.white, 0.4), color.dark_green, t)
        segments.append(Entity(model='cube', scale=0.9,
                               position=cell_to_world(x, z), color=c))
    score_text.text = 'Score: 0'
    over_text.enabled = False
    spawn_food()


def step():
    global game_over
    if turn_queue:
        d = turn_queue.pop(0)
        if not (d.x == -direction.x and d.y == -direction.y):
            direction = d
    hx = snake[0][0] + int(direction.x)
    hz = snake[0][1] + int(direction.y)
    if not (0 <= hx < GRID and 0 <= hz < GRID) or (hx, hz) in snake:
        game_over = True
        over_text.enabled = True
        return
    snake.insert(0, (hx, hz))
    head = Entity(model='cube', scale=0.95, position=cell_to_world(hx, hz),
                  color=color.lerp(color.green, color.white, 0.35))
    segments.insert(0, head)
    if (hx, hz) == food_pos:
        global score, move_interval
        score += 1
        score_text.text = 'Score: {}'.format(score)
        move_interval = max(0.06, 0.18 - score * 0.006)
        spawn_food()
    else:
        destroy(segments.pop())
        snake.pop()


DIRS = {
    'up arrow': Vec2(0, -1), 'w': Vec2(0, -1),
    'down arrow': Vec2(0, 1), 's': Vec2(0, 1),
    'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
    'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
}


def input(key):
    if key in DIRS and not game_over:
        if len(turn_queue) < 3:
            turn_queue.append(DIRS[key])
    if key == 'r':
        reset_game()


def update():
    camera.position = CAM_POS
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + abs(sin(time.time() * 4)) * 0.3
    if not game_over:
        move_timer += time.dt
        if move_timer >= move_interval:
            move_timer = 0
            step()


reset_game()
app.run()
