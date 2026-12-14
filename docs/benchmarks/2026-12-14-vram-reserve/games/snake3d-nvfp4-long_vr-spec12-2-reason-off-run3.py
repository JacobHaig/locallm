from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.rgb(34, 85, 34), texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader
)

wall_mat = color.rgb(80, 80, 80)
for i in range(GRID_SIZE):
    p = i - HALF + 0.5
    Entity(model='cube', scale=(CELL_SIZE, 0.5, 0.15), position=(p, 0.25, -HALF), color=wall_mat)
    Entity(model='cube', scale=(CELL_SIZE, 0.5, 0.15), position=(p, 0.25, HALF - 1), color=wall_mat)
    Entity(model='cube', scale=(0.15, 0.5, CELL_SIZE), position=(-HALF, 0.25, p), color=wall_mat)
    Entity(model='cube', scale=(0.15, 0.5, CELL_SIZE), position=(HALF - 1, 0.25, p), color=wall_mat)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

SNAKE_COLOR = color.rgb(0, 200, 0)
HEAD_COLOR = color.rgb(0, 255, 80)
FOOD_COLOR = color.rgb(255, 50, 50)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food = None
score = 0
game_over = False
move_timer = 0.0
base_speed = 0.18
speed = base_speed


def grid_to_world(gx, gy):
    return Vec3(gx - HALF + 0.5, 0.5, gy - HALF + 0.5)


def spawn_food():
    global food
    occupied = set((s.grid_x, s.grid_y) for s in snake_segments)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if free:
        fx, fy = random.choice(free)
        if food:
            food.position = grid_to_world(fx, fy)
        else:
            food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=FOOD_COLOR,
                          position=grid_to_world(fx, fy), shader=lit_with_shadows_shader)


def init_game():
    global snake_segments, direction, next_direction, score, game_over, speed, move_timer, food
    for s in snake_segments:
        destroy(s)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    start_x, start_y = 5, 10
    for i in range(3):
        seg = Entity(
            model='cube', scale=(0.9, 0.9, 0.9),
            color=SNAKE_COLOR, position=grid_to_world(start_x - i, start_y),
            shader=lit_with_shadows_shader
        )
        seg.grid_x = start_x - i
        seg.grid_y = start_y
        snake_segments.append(seg)

    snake_segments[0].color = HEAD_COLOR
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0.0
    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}\n\nPress R to restart'
    game_over_text.enabled = True


def step():
    global direction, next_direction, score, speed, food

    direction = next_direction
    head = snake_segments[0]
    dx, dy = direction
    new_x = head.grid_x + dx
    new_y = head.grid_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    for s in snake_segments:
        if s.grid_x == new_x and s.grid_y == new_y:
            end_game()
            return

    snake_segments.insert(0, Entity(
        model='cube', scale=(0.9, 0.9, 0.9),
        color=SNAKE_COLOR, position=grid_to_world(new_x, new_y),
        shader=lit_with_shadows_shader
    ))
    snake_segments[0].grid_x = new_x
    snake_segments[0].grid_y = new_y

    if food and new_x == food.grid_x and new_y == food.grid_y:
        score += 10
        score_text.text = f'Score: {score}'
        speed = max(0.05, base_speed - score * 0.003)
        speed_text.text = f'Speed: {1.0/speed:.1f} steps/s'
        destroy(food)
        food = None
        spawn_food()
    else:
        tail = snake_segments.pop()
        destroy(tail)

    for i, s in enumerate(snake_segments):
        s.position = grid_to_world(s.grid_x, s.grid_y)
        s.color = HEAD_COLOR if i == 0 else SNAKE_COLOR


def input(key):
    global next_direction, game_over
    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, game_over
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= speed:
        move_timer -= speed
        step()


init_game()
app.run()
