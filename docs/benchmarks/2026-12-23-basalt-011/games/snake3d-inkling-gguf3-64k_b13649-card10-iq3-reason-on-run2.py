from ursina import Ursina, Vec3, Entity, color, Text, keys, time
import math
import random

# ---------------- setup ----------------
app = Ursina(title='3D Snake', borderless=False)
app.window.size = (960, 720)

GRID = 20
HALF = GRID / 2.0
BASE_STEP = 0.22      # seconds per move (start)
MIN_STEP = 0.07       # fastest speed
SPEED_UP = 0.012      # seconds shaved off per food eaten

# Camera looking down at an angle
app.camera.position = (0, 17, -13)
app.camera.look_at(Vec3(0, 0, 1))

# ---------------- board ----------------
board = Entity(model='cube', scale=(GRID, 0.2, GRID),
               color=color.rgb(0.10, 0.12, 0.16), position=(0, -0.1, 0))

for i in range(GRID + 1):
    offset = -HALF + i
    Entity(model='cube', scale=(GRID, 0.02, 0.04),
           color=color.rgb(0.20, 0.25, 0.32), position=(0, 0.01, offset))
    Entity(model='cube', scale=(0.04, 0.02, GRID),
           color=color.rgb(0.20, 0.25, 0.32), position=(offset, 0.01, 0))

wall_color = color.rgb(0.9, 0.5, 0.1)
Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.4), color=wall_color, position=(0, 0.3, -HALF - 0.2))
Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.4), color=wall_color, position=(0, 0.3,  HALF + 0.2))
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.4), color=wall_color, position=(-HALF - 0.2, 0.3, 0))
Entity(model='cube', scale=(0.4, 0.6, GRID + 0.4), color=wall_color, position=( HALF + 0.2, 0.3, 0))

# ---------------- HUD ----------------
score_text = Text(text='Score: 0', position=(0, 0.45), scale=2.0, color=color.white)
hint_text = Text(text='Arrows / WASD: steer   |   R: restart', position=(0, -0.45),
                 scale=1.2, color=color.rgb(0.75, 0.75, 0.75))
gameover_text = Text(text='', position=(0, -0.05), scale=4.0, color=color.red)

# ---------------- entities ----------------
food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), color=color.orange)
snake_entities = []

def grid_to_world(gx, gz):
    return (gx - (GRID - 1) / 2.0, gz - (GRID - 1) / 2.0)

# ---------------- game state ----------------
state = {
    'snake': [],
    'direction': (0, -1),
    'pending': None,
    'food': None,
    'score': 0,
    'step_time': BASE_STEP,
    'timer': 0.0,
    'alive': True,
}

def free_cell_count():
    return GRID * GRID - len(state['snake'])

def spawn_food():
    occupied = set(state['snake'])
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        state['alive'] = False
        gameover_text.text = 'You win!\nPress R to restart'
        return
    state['food'] = random.choice(free)
    wx, wz = grid_to_world(*state['food'])
    food_entity.position = (wx, 0.35, wz)

def sync_snake_entities():
    snake = state['snake']
    while len(snake_entities) > len(snake):
        snake_entities.pop().destroy()
    while len(snake_entities) < len(snake):
        snake_entities.append(Entity(model='cube'))

    n = max(1, len(snake) - 1)
    for i, (gx, gz) in enumerate(snake):
        e = snake_entities[i]
        wx, wz = grid_to_world(gx, gz)
        t = i / n
        if i == 0:
            e.scale = (0.9, 0.65, 0.9)
            e.color = color.lime
        else:
            e.scale = (0.78, 0.55, 0.78)
            e.color = color.rgb(0.15, 0.62 - 0.35 * t, 0.28)
        e.position = (wx, 0.3, wz)

def update_score_text():
    score_text.text = f'Score: {state[\'score\']}'

def reset_game():
    state['snake'] = [(9, 9), (9, 10), (9, 11)]
    state['direction'] = (0, -1)
    state['pending'] = None
    state['score'] = 0
    state['step_time'] = BASE_STEP
    state['timer'] = 0.0
    state['alive'] = True
    gameover_text.text = ''
    spawn_food()
    sync_snake_entities()
    update_score_text()

def game_over(message):
    state['alive'] = False
    gameover_text.text = message

def set_direction(dx, dz):
    cur = state['direction']
    if (dx, dz) == (-cur[0], -cur[1]):
        return  # cannot reverse into the body
    state['pending'] = (dx, dz)

def step():
    if state['pending'] is not None:
        state['direction'] = state['pending']
        state['pending'] = None

    d = state['direction']
    head = state['snake'][0]
    new_head = (head[0] + d[0], head[1] + d[1])

    # wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        game_over('GAME OVER\nPress R to restart')
        return

    eating = new_head == state['food']

    if eating:
        # tail stays in place; new head must not collide with any cell
        if new_head in set(state['snake']):
            game_over('GAME OVER\nPress R to restart')
            return
    else:
        # tail will vacate its cell, so only collide with the rest of the body
        body_after = set(state['snake'][:-1])
        if new_head in body_after:
            game_over('GAME OVER\nPress R to restart')
            return

    new_snake = [new_head] + state['snake']
    if not eating:
        new_snake.pop()  # tail moves
    state['snake'] = new_snake

    if eating:
        state['score'] += 1
        state['step_time'] = max(MIN_STEP, BASE_STEP - state['score'] * SPEED_UP)
        spawn_food()

    sync_snake_entities()
    update_score_text()

# ---------------- input / update ----------------
def update():
    if keys.r:
        reset_game()
        return

    if state['alive']:
        if keys.left  or keys.a: set_direction(-1, 0)
        if keys.right or keys.d: set_direction(1, 0)
        if keys.up    or keys.w: set_direction(0, -1)
        if keys.down  or keys.s: set_direction(0, 1)

        state['timer'] += time.dt
        if state['timer'] >= state['step_time']:
            state['timer'] = 0.0
            step()

    # animate food
    food_entity.rotation_y += time.dt * 2.0
    s = 0.7 + 0.08 * math.sin(time.time * 5.0)
    food_entity.scale = (s, s, s)

# ---------------- run ----------------
reset_game()
app.run()
