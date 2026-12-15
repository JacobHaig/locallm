from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False

camera.position = (0, 20, -17)
camera.rotation_x = 55

# board
ground = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
                texture_scale=(GRID, GRID), color=color.rgb(30, 80, 40),
                position=(0, -0.05, 0), double_sided=True)

# walls
wall_color = color.rgb(90, 90, 110)
half = GRID / 2 + 0.25
Entity(model='cube', position=(0, 0.4, -half - 0.1), scale=(GRID + 1, 0.8, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.4, half + 0.1), scale=(GRID + 1, 0.8, 0.5), color=wall_color)
Entity(model='cube', position=(-half - 0.1, 0.4, 0), scale=(0.5, 0.8, GRID + 1), color=wall_color)
Entity(model='cube', position=(half + 0.1, 0.4, 0), scale=(0.5, 0.8, GRID + 1), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='GAME OVER — press R to restart', origin=(0, 0), position=(0, 0),
                      scale=2, color=color.red)
game_over_text.enabled = False

snake = []
segments = []
direction = Vec3(1, 0, 0)
next_dirs = []
food = None
food_pos = None
score = 0
alive = True


def to_world(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        game_over()
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=to_world(*food_pos),
                  color=color.rgb(230, 60, 60), rotation_y=45)


def make_segment(x, z, head=False):
    return Entity(model='cube', scale=0.92, position=to_world(x, z),
                  color=color.rgb(60, 220, 90) if head else color.rgb(40, 170, 70))


def speed_delay():
    return max(0.07, 0.22 - score * 0.008)


def reset():
    global snake, segments, direction, next_dirs, score, alive, food, food_pos
    for e in segments:
        destroy(e)
    if food:
        destroy(food)
    segments = []
    snake = [(10, 10), (9, 10), (8, 10)]
    for i, (x, z) in enumerate(snake):
        segments.append(make_segment(x, z, head=(i == 0)))
    direction = Vec3(1, 0, 0)
    next_dirs = []
    score = 0
    alive = True
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    food = None
    food_pos = None
    spawn_food()


def game_over():
    global alive
    alive = False
    game_over_text.enabled = True


def tick():
    global direction, score
    if not alive:
        return
    if next_dirs:
        d = next_dirs.pop(0)
        if d != -direction:
            direction = d
    head = snake[0]
    new = (head[0] + int(direction.x), head[2] + int(direction.z))
    if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID:
        game_over()
        return
    eating = (food_pos is not None and new == food_pos)
    body = snake if eating else snake[:-1]
    if new in body:
        game_over()
        return
    snake.insert(0, new)
    segments[0].position = to_world(*new)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        destroy(food)
        food = None
        food_pos = None
        make_segment(snake[-1][0], snake[-1][1])
        segments.append(make_segment(snake[-1][0], snake[-1][1]))
        spawn_food()
    else:
        snake.pop()
        destroy(segments.pop())
    invoke(tick, delay=speed_delay())


def update():
    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.6 + sin(time.real_time * 4) * 0.15


def input(key):
    global direction, next_dirs
    dirs = {
        'up arrow': Vec3(0, 0, 1), 'w': Vec3(0, 0, 1),
        'down arrow': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
        'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
        'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
    }
    if key in dirs:
        d = dirs[key]
        last = next_dirs[-1] if next_dirs else direction
        if d != -last and len(next_dirs) < 3:
            next_dirs.append(d)
    if key == 'r':
        reset()


reset()
invoke(tick, delay=speed_delay())

app.run()
