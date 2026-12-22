from ursina import *
import random

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(22, 24, 34)
window.exit_button.visible = False

camera.position = (0, 25, -21)
camera.rotation_x = 52

# ---------- Board ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(45, 105, 50))
wall_color = color.rgb(85, 90, 115)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -HALF - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, HALF + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(-HALF - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(HALF + 0.5, 0.5, 0), color=wall_color)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.43), scale=1.6, color=color.gold)
game_over_text = Text(text='GAME OVER - Press R to restart',
                      position=(-0.55, 0.3), scale=2, color=color.red, visible=False)

# ---------- Game state ----------
snake = []
snake_entities = []
direction = Vec3(0, 0, 1)
pending_dir = Vec3(0, 0, 1)
food = None
food_cell = None
score = 0
alive = False
move_timer = 0.0


def cell_pos(c):
    return Vec3(c[0] - HALF + 0.5, 0.5, c[1] - HALF + 0.5)


def make_segment(cell, is_head):
    return Entity(model='cube', scale=0.92, position=cell_pos(cell),
                  color=color.rgb(90, 255, 120) if is_head else color.rgb(35, 170, 75))


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game('YOU WIN!')
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, position=cell_pos(food_cell), color=color.red)


def end_game(msg):
    global alive
    alive = False
    game_over_text.text = msg + ' - Press R to restart'
    game_over_text.visible = True


def reset_game():
    global snake, snake_entities, direction, pending_dir, food, food_cell
    global score, alive, move_timer
    for e in snake_entities:
        destroy(e)
    if food is not None:
        destroy(food)
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2, GRID // 2 - 1),
             (GRID // 2, GRID // 2 - 2)]
    snake_entities = [make_segment(snake[0], True),
                      make_segment(snake[1], False),
                      make_segment(snake[2], False)]
    direction = Vec3(0, 0, 1)
    pending_dir = Vec3(0, 0, 1)
    score = 0
    alive = True
    move_timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.visible = False
    spawn_food()


def step():
    global direction, pending_dir, snake, score
    # apply steering (block 180-degree reversals)
    if not (pending_dir.x == -direction.x and pending_dir.z == -direction.z):
        direction = pending_dir

    hx, hz = snake[0]
    nx, nz = hx + int(direction.x), hz + int(direction.z)

    # wall collision
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game('Hit the wall!')
        return

    new_cell = (nx, nz)

    # self collision (tail cell is safe because it moves away)
    if new_cell in snake[:-1]:
        end_game('Hit yourself!')
        return

    # recolor old head, add new head segment
    snake_entities[0].color = color.rgb(35, 170, 75)
    snake_entities.insert(0, make_segment(new_cell, True))
    snake.insert(0, new_cell)

    if new_cell == food_cell:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        destroy(food)
        food = None
        spawn_food()
    else:
        snake.pop()
        destroy(snake_entities.pop())


def update():
    global move_timer
    if food is not None:
        food.rotation_y += 90 * time.dt
    if not alive:
        return
    move_timer += time.dt
    interval = max(0.06, 0.22 - score * 0.007)  # speed increases with score
    if move_timer >= interval:
        move_timer = 0.0
        step()


def input(key):
    global pending_dir
    if key in ('up arrow', 'w'):
        pending_dir = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        pending_dir = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        pending_dir = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        pending_dir = Vec3(1, 0, 0)
    elif key == 'r':
        reset_game()
    elif key == 'escape':
        application.quit()


reset_game()
app.run()
