from ursina import *
import random

GRID = 20
OFF = GRID / 2 - 0.5


def cell_pos(x, y):
    return Vec3(x - OFF, 0.5, y - OFF)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 32)

EditorCamera.active = False
camera.position = (0, 26, 20)
camera.rotation = (55, 0, 0)

# Board
ground = Entity(model='cube', color=color.rgb(35, 70, 35),
                scale=(GRID, 0.2, GRID), y=-0.1)
grid_lines = Entity(model='cube', color=color.rgb(45, 90, 45),
                    scale=(GRID - 2, 0.21, GRID - 2), y=-0.09)

# Walls
wall_color = color.rgb(120, 120, 140)
wall_h = 0.8
walls = [
    Entity(model='cube', color=wall_color, origin=(0, 0), scale=(GRID + 1.6, wall_h, 0.8), y=wall_h / 2 - 0.2, z=-GRID / 2 - 0.4),
    Entity(model='cube', color=wall_color, origin=(0, 0), scale=(GRID + 1.6, wall_h, 0.8), y=wall_h / 2 - 0.2, z=GRID / 2 + 0.4),
    Entity(model='cube', color=wall_color, origin=(0, 0), scale=(0.8, wall_h, GRID + 1.6), x=-GRID / 2 - 0.4, y=wall_h / 2 - 0.2),
    Entity(model='cube', color=wall_color, origin=(0, 0), scale=(0.8, wall_h, GRID + 1.6), x=GRID / 2 + 0.4, y=wall_h / 2 - 0.2),
]

# Food
food = Entity(model='cube', color=color.red, scale=0.8,
              texture='white_cube')

# Snake entities
snake_entities = []
head_mat = color.rgb(0, 230, 118)
body_mat = color.rgb(0, 180, 90)


def make_segment():
    return Entity(model='cube', scale=0.9, color=body_mat, y=0.5)


# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0), scale=1.8, color=color.white)
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0),
                 scale=3, color=color.red, visible=False)

DIRS = {
    'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
    'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
    'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
    'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
}

snake = []
direction = Vec2(1, 0)
pending = []
score = 0
move_timer = 0.0
game_over = False


def speed():
    return max(0.08, 0.28 - score * 0.008)


def spawn_food():
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()
        return
    fx, fy = random.choice(free)
    food.position = cell_pos(fx, fy)


def reset():
    global snake, direction, pending, score, move_timer, game_over
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    for (x, y) in snake:
        e = make_segment()
        e.position = cell_pos(x, y)
        snake_entities.append(e)
    snake_entities[0].color = head_mat
    direction = Vec2(1, 0)
    pending = []
    score = 0
    move_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    over_text.visible = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    over_text.visible = True
    food.color = color.gray


def step():
    global snake, direction, score, game_over

    while pending and pending[0] == direction * -1:
        pending.pop(0)
    if pending:
        direction = pending.pop(0)

    head = snake[0] + Vec2(direction.x, direction.y)

    # wall collision
    if head.x < 0 or head.x >= GRID or head.y < 0 or head.y >= GRID:
        end_game()
        return

    eating = (head.x == int(food.position.x + OFF)) and (head.y == int(food.position.z + OFF))

    # self collision (tail moves away unless eating)
    body = snake if eating else snake[:-1]
    if head in body:
        end_game()
        return

    if eating:
        snake = [head] + snake
        score += 1
        score_text.text = f'Score: {score}'
        e = make_segment()
        e.position = cell_pos(*snake[-1])
        snake_entities.append(e)
        spawn_food()
    else:
        snake = [head] + snake[:-1]

    for i, (x, y) in enumerate(snake):
        snake_entities[i].position = cell_pos(x, y)


def input(key):
    if key in DIRS and not game_over:
        last = pending[-1] if pending else direction
        d = DIRS[key]
        if d != last * -1 and d != last:
            pending.append(d)
    if key == 'r' and game_over:
        reset()


def update():
    global move_timer
    food.rotation_y += time.time() * 90 * time.dt
    food.rotation_x += time.time() * 60 * time.dt

    if game_over:
        return
    move_timer -= time.dt
    if move_timer <= 0:
        move_timer = speed()
        step()


reset()
app.run()
