from ursina import *
import random

GRID = 20
HALF = GRID / 2.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 35)
window.exit_button.visible = False

# ---------- Camera ----------
camera.position = (0, 24, -20)
camera.rotation = (52, 0, 0)
camera.fov = 60

# ---------- Board ----------
board = Entity(
    model='cube',
    scale=(GRID, 0.4, GRID),
    y=-0.2,
    color=color.rgb(60, 110, 60),
    texture='white_cube',
    texture_scale=(GRID, GRID)
)

# border walls
for pos, scale in [((0, 0.3, -HALF - 0.5), (GRID + 2, 0.6, 1)),
                   ((0, 0.3, HALF + 0.5), (GRID + 2, 0.6, 1)),
                   ((-HALF - 0.5, 0.3, 0), (1, 0.6, GRID + 2)),
                   ((HALF + 0.5, 0.3, 0), (1, 0.6, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scale, color=color.rgb(90, 70, 50))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0.0), scale=2.2, origin=(0, 0), color=color.orange)

# ---------- Game state ----------
snake = []
body_entities = []
direction = Vec2(1, 0)
pending_direction = Vec2(1, 0)
food = None
food_entity = None
game_over = False
move_timer = 0.0
score = 0


def world_pos(cell):
    return (cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)


def spawn_food():
    global food, food_entity
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()
        return
    food = random.choice(free)
    if food_entity is None:
        food_entity = Entity(model='cube', scale=0.8, color=color.red)
    food_entity.position = world_pos(food)


def reset_game():
    global snake, body_entities, direction, pending_direction
    global game_over, move_timer, score
    for e in body_entities:
        destroy(e)
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    body_entities = []
    direction = Vec2(1, 0)
    pending_direction = Vec2(1, 0)
    game_over = False
    move_timer = 0.0
    score = 0
    score_text.text = 'Score: 0'
    msg_text.text = ''
    for i, cell in enumerate(snake):
        e = Entity(model='cube', scale=0.9, position=world_pos(cell),
                  color=color.lime if i == 0 else color.green)
        body_entities.append(e)
    spawn_food()


def end_game():
    global game_over
    game_over = True
    msg_text.text = 'GAME OVER — press R to restart'


def speed_interval():
    return max(0.07, 0.25 - score * 0.004)


def step():
    global direction, pending_direction, snake, score
    direction = pending_direction
    head = (snake[0][0] + int(direction.x), snake[0][1] + int(direction.y))

    # wall collision
    if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
        end_game()
        return

    ate = (head == food)
    # self collision (tail cell is freed if not eating)
    check_cells = snake if ate else snake[:-1]
    if head in check_cells:
        end_game()
        return

    snake.insert(0, head)
    head_entity = Entity(model='cube', scale=0.9, position=world_pos(head), color=color.lime)
    body_entities.insert(0, head_entity)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
        old = body_entities.pop()
        destroy(old)

    # subtle pulse on food
    food_entity.scale = (0.8, 0.8, 0.8)


def input(key):
    global pending_direction, game_over
    if game_over:
        if key == 'r':
            reset_game()
        return

    if key in ('up arrow', 'w'):
        if direction.y != -1:
            pending_direction = Vec2(0, 1)
    elif key in ('down arrow', 's'):
        if direction.y != 1:
            pending_direction = Vec2(0, -1)
    elif key in ('left arrow', 'a'):
        if direction.x != 1:
            pending_direction = Vec2(-1, 0)
    elif key in ('right arrow', 'd'):
        if direction.x != -1:
            pending_direction = Vec2(1, 0)


def update():
    global move_timer
    if food_entity is not None and not game_over:
        s = 0.8 + 0.1 * abs(sin(time.time() * 4))
        food_entity.scale = (s, s, s)

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= speed_interval():
        move_timer = 0.0
        step()


reset_game()
app.run()
