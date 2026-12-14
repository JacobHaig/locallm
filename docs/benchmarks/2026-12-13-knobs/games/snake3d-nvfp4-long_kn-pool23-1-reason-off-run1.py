from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.hex('2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, receive_shadows=True
)

wall_mat = color.hex('8b4513')
for i in range(GRID_SIZE):
    pos = i - HALF + 0.5
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.3), position=(pos, 0.3, -HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.3), position=(pos, 0.3, HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, CELL_SIZE), position=(-HALF, 0.3, pos), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, CELL_SIZE), position=(HALF, 0.3, pos), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin='center', enabled=False)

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
    occupied = set((s.x, s.y) for s in snake_segments)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if free:
        pos = random.choice(free)
        if food:
            food.destroy()
        food = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red,
                      position=grid_to_world(pos[0], pos[1]), shader=lit_with_shadows_shader)
        food.y = 0.5


def add_segment():
    head = snake_segments[-1]
    new_seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                     position=grid_to_world(head.x, head.y),
                     color=color.hex('00cc44'), shader=lit_with_shadows_shader)
    snake_segments.append(new_seg)


def init_game():
    global snake_segments, direction, next_direction, food, score, game_over, speed, move_timer
    for s in snake_segments:
        s.destroy()
    if food:
        food.destroy()
    snake_segments = []
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    speed = base_speed
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x, start_y = GRID_SIZE // 2, GRID_SIZE // 2
    for i in range(3):
        seg = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                     position=grid_to_world(start_x - i, start_y),
                     color=color.hex('00cc44'), shader=lit_with_shadows_shader)
        snake_segments.append(seg)

    spawn_food()


def update_colors():
    for i, s in enumerate(snake_segments):
        if i == 0:
            s.color = color.hex('00ff55')
            s.scale = (0.9, 0.9, 0.9)
        else:
            t = i / max(len(snake_segments) - 1, 1)
            g = int(180 - 80 * t)
            s.color = color.rgb(0, g, 30)
            s.scale = (0.85 - 0.1 * t, 0.85 - 0.1 * t, 0.85 - 0.1 * t)


def update(dt):
    global direction, next_direction, score, game_over, speed, move_timer

    if game_over:
        return

    if held_keys['up arrow'] or held_keys['w']:
        if direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down arrow'] or held_keys['s']:
        if direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left arrow'] or held_keys['a']:
        if direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if direction != (-1, 0):
            next_direction = (1, 0)

    direction = next_direction

    move_timer += dt
    if move_timer < speed:
        return
    move_timer = 0.0

    head = snake_segments[-1]
    new_x = head.x + direction[0]
    new_y = head.y + direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        trigger_game_over()
        return

    for s in snake_segments[:-1]:
        if s.x == new_x and s.y == new_y:
            trigger_game_over()
            return

    snake_segments.pop()
    if snake_segments:
        snake_segments[0].destroy()

    new_head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=grid_to_world(new_x, new_y),
                      color=color.hex('00ff55'), shader=lit_with_shadows_shader)
    snake_segments.insert(0, new_head)

    if new_x == food.x_grid and new_y == food.y_grid:
        score += 1
        score_text.text = f'Score: {score}'
        speed = max(0.06, base_speed - score * 0.008)
        add_segment()
        spawn_food()

    update_colors()


def trigger_game_over():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global direction, next_direction
    if game_over and key == 'r':
        init_game()


def on_food_spawn():
    pass


_orig_spawn = spawn_food
def spawn_food():
    global food
    occupied = set((s.x, s.y) for s in snake_segments)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
    if free:
        pos = random.choice(free)
        if food:
            food.destroy()
        food = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.red,
                      position=grid_to_world(pos[0], pos[1]), shader=lit_with_shadows_shader)
        food.x_grid = pos[0]
        food.y_grid = pos[1]

init_game()
app.run()
