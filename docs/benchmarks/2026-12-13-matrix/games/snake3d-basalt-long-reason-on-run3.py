from ursina import *
import random

GRID = 20  # 20x20 board

app = Ursina(application_width=1280, application_height=720, title='3D Snake')
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- Scene setup ---
floor = Entity(
    model='plane',
    scale=(GRID, 1, GRID),
    texture='checker',
    texture_scale=(GRID, GRID),
    color=color.dark_gray,
    double_sided=True,
)

# Border walls so the edges are visible
wall_color = color.rgb(60, 60, 90)
half = GRID / 2
walls = [
    Entity(model='cube', position=(0, 0.5, -half), scale=(GRID + 1, 1, 0.5), color=wall_color),
    Entity(model='cube', position=(0, 0.5, half), scale=(GRID + 1, 1, 0.5), color=wall_color),
    Entity(model='cube', position=(-half, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color),
    Entity(model='cube', position=(half, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color),
]

# Camera looking down at an angle
camera.position = (0, -22, 20)
camera.look_at(Vec3(0, 0, 0))

# --- UI ---
score_text = Text(text='Score: 0', position=screen_top_left(-0.45, -0.06),
                  scale=2, color=color.white, origin=(0, 0))
message_text = Text(text='', position=center, scale=3, color=color.red)


def cell_to_world(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)


# --- Game state ---
snake = []            # list of grid cells, head is snake[0]
snake_entities = []   # matching visual cubes
food = None
food_entity = None
direction = Vec2(0, 1)
pending_direction = Vec2(0, 1)
score = 0
tick_timer = 0.0
alive = True


def base_interval():
    # speed increases gradually with score
    return max(0.06, 0.22 - score * 0.004)


def spawn_food():
    global food, food_entity
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        win_game()
        return
    food = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=0.7, position=cell_to_world(food),
                         color=color.red, collider=None)


def add_segment(cell, is_head=False):
    snake.insert(0, cell)
    e = Entity(model='cube', scale=0.9, position=cell_to_world(cell),
               color=color.lime if is_head else color.green, collider=None)
    snake_entities.insert(0, e)


def clear_game():
    global food_entity
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    snake.clear()
    if food_entity:
        destroy(food_entity)
        food_entity = None


def reset():
    global direction, pending_direction, score, tick_timer, alive
    clear_game()
    direction = Vec2(0, 1)
    pending_direction = Vec2(0, 1)
    score = 0
    tick_timer = 0.0
    alive = True
    message_text.text = ''
    score_text.text = 'Score: 0'
    start = (GRID // 2, GRID // 2)
    add_segment(start, is_head=True)
    add_segment((start[0], start[1] - 1))
    add_segment((start[0], start[1] - 2))
    spawn_food()


def end_game():
    global alive
    alive = False
    message_text.text = 'GAME OVER — press R to restart'
    if snake_entities:
        snake_entities[0].color = color.orange


def win_game():
    global alive
    alive = False
    message_text.text = 'YOU WIN! — press R to restart'


def step():
    global direction, pending_direction, score

    direction = pending_direction
    head = snake[0]
    new_cell = (head[0] + int(direction.x), head[1] + int(direction.y))

    # wall collision
    if not (0 <= new_cell[0] < GRID and 0 <= new_cell[1] < GRID):
        end_game()
        return
    # self collision
    if new_cell in snake:
        end_game()
        return

    ate = (new_cell == food)
    add_segment(new_cell, is_head=True)
    snake_entities[0].color = color.lime
    if len(snake_entities) > 1:
        snake_entities[1].color = color.green

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        tail_entity = snake_entities.pop()
        snake.pop()
        destroy(tail_entity)


def update():
    global pending_direction, tick_timer

    # steering (arrow keys + WASD)
    if held_keys['up arrow'] or held_keys['w']:
        pending_direction = Vec2(0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        pending_direction = Vec2(0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        pending_direction = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        pending_direction = Vec2(1, 0)

    # disallow reversing into yourself
    if pending_direction == -direction and len(snake) > 1:
        pending_direction = direction

    if not alive:
        return

    tick_timer += time.dt
    if tick_timer >= base_interval():
        tick_timer = 0.0
        step()

    # spin the food a bit
    if food_entity:
        food_entity.rotation_y += time.dt * 90


def input(key):
    if key == 'r':
        reset()


reset()
app.run()
