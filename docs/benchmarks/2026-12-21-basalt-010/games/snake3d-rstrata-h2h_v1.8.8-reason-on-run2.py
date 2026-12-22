from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False

# ---------- scene ----------
camera = Camera(position=(0, 24, 18), rotation_x=55)

board = Entity(model='plane', scale=(GRID, 1, GRID),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(35, 85, 45))

# subtle checker overlay
checker = Entity(model='plane', scale=(GRID, 1, GRID), y=0.01,
                 texture='white_cube', texture_scale=(GRID // 2, GRID // 2),
                 color=color.rgb(30, 75, 40), alpha=0.35)

# walls
wall_color = color.rgb(120, 120, 140)
half = GRID / 2 + 0.5
for pos, scale in [((0, 0.5, -half), (GRID + 2, 1, 1)),
                   ((0, 0.5, half), (GRID + 2, 1, 1)),
                   ((-half, 0.5, 0), (1, 1, GRID + 2)),
                   ((half, 0.5, 0), (1, 1, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color, collider=None)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0), scale=1.5, color=color.white)
hint_text = Text(text='Arrows / WASD to steer', position=(-0.85, -0.45), origin=(0, 0),
                 scale=1, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red)

# ---------- game state ----------
def cell_to_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

snake = []          # list of (x, z) grid cells, head first
snake_entities = []
direction = Vec2(0, -1)
pending_direction = Vec2(0, -1)
food_cell = None
food = Entity(model='cube', scale=0.8, color=color.rgb(230, 60, 60), collider=None)
score = 0
game_over = False
move_interval = 0.25
MIN_INTERVAL = 0.08
timer = 0.0


def spawn_food():
    global food_cell
    free = [c for c in ((x, z) for x in range(GRID) for z in range(GRID))
            if c not in snake]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    food.position = cell_to_pos(food_cell)
    food.y = 0.5


def reset_game():
    global snake, snake_entities, direction, pending_direction
    global score, game_over, move_interval, timer
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    snake = [(GRID // 2, GRID // 2),
             (GRID // 2, GRID // 2 + 1),
             (GRID // 2, GRID // 2 + 2)]
    direction = Vec2(0, -1)
    pending_direction = Vec2(0, -1)
    score = 0
    game_over = False
    move_interval = 0.25
    timer = 0.0
    score_text.text = 'Score: 0'
    game_over_text.text = ''
    for i, cell in enumerate(snake):
        e = Entity(model='cube', scale=0.9,
                   color=color.lerp(color.rgb(60, 220, 90), color.rgb(20, 120, 50),
                                    i / len(snake)),
                   position=cell_to_pos(cell), collider=None)
        snake_entities.append(e)
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    food.enabled = False


def step():
    global score, move_interval, direction
    direction = pending_direction
    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.y))

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        end_game()
        return

    eating = (new_head == food_cell)
    body_to_check = snake if eating else snake[:-1]
    if new_head in body_to_check:
        end_game()
        return

    snake.insert(0, new_head)

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_INTERVAL, 0.25 - score * 0.005)
        e = Entity(model='cube', scale=0.9,
                   color=color.lerp(color.rgb(60, 220, 90), color.rgb(20, 120, 50),
                                    min(1.0, (len(snake) - 1) / 20)),
                   position=cell_to_pos(snake[-1]), collider=None)
        snake_entities.append(e)
        spawn_food()
        food.enabled = True
    else:
        snake.pop()
        removed = snake_entities.pop()
        removed.position = cell_to_pos(snake[-1])

    for i, e in enumerate(snake_entities):
        e.position = cell_to_pos(snake[i])


def input(key):
    if key == 'r' and game_over:
        reset_game()


def update():
    global timer
    if game_over:
        return

    # steering
    if held_keys['up arrow'] or held_keys['w']:
        pending_direction = Vec2(0, -1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_direction = Vec2(0, 1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_direction = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_direction = Vec2(1, 0)

    # block 180-degree turns
    if pending_direction == -direction:
        pending_direction = direction

    timer += time.dt
    while timer >= move_interval and not game_over:
        timer -= move_interval
        step()

    # animate food
    food.rotation_y += 90 * time.dt
    food.y = 0.5 + abs(sin(time.time() * 4)) * 0.2


reset_game()
app.run()
