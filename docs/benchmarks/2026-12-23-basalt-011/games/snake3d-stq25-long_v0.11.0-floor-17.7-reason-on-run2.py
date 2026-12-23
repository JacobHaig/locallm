from ursina import *
import random
import math

# =====================================================================
# 3D SNAKE  -  single file, Ursina engine
# pip install ursina   ->   python snake3d.py
# =====================================================================

GRID = 20                     # board is GRID x GRID cells
CELL = 1.0                    # size of one cell

START_INTERVAL = 0.22         # seconds per step at the beginning
MIN_INTERVAL = 0.07           # fastest speed
SPEEDUP_PER_FOOD = 0.008      # how much faster each food makes it

# ----------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.color = Color(0.06, 0.08, 0.13)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -24)
camera.rotation_x = 45
camera.fov = 60

# ---------------------------------------------------------- coordinates
def cx(c):
    return (c - GRID / 2 + 0.5) * CELL

def cz(r):
    return (r - GRID / 2 + 0.5) * CELL

def move_towards(pos, target, dist):
    d = target - pos
    if d.length() <= dist or d.length_squared() < 1e-9:
        return target
    return pos + d.normalized() * dist

# ------------------------------------------------------------- visuals
board_parent = Entity()
wall_parent = Entity()
snake_parent = Entity()
food_parent = Entity()

TILE_A = Color(0.26, 0.29, 0.36)
TILE_B = Color(0.34, 0.38, 0.46)
WALL_COLOR = Color(0.75, 0.27, 0.32)
HEAD_COLOR = color.lime
BODY_COLOR = color.green

Entity('cube', parent=board_parent, position=(0, -0.62, 0),
       scale=(GRID * CELL + 2.4, 1.2, GRID * CELL + 2.4),
       color=Color(0.12, 0.15, 0.21))

for r in range(GRID):
    for c in range(GRID):
        Entity('cube', parent=board_parent,
               position=(cx(c), -0.05, cz(r)),
               scale=(CELL, 0.1, CELL),
               color=(TILE_A if (c + r) % 2 == 0 else TILE_B))

edge_len = GRID * CELL + CELL
Entity('cube', parent=wall_parent, position=(0, 0.35, cz(GRID)),
       scale=(edge_len, 1.1, CELL), color=WALL_COLOR)
Entity('cube', parent=wall_parent, position=(0, 0.35, cz(-1)),
       scale=(edge_len, 1.1, CELL), color=WALL_COLOR)
Entity('cube', parent=wall_parent, position=(cx(GRID), 0.35, 0),
       scale=(CELL, 1.1, edge_len), color=WALL_COLOR)
Entity('cube', parent=wall_parent, position=(cx(-1), 0.35, 0),
       scale=(CELL, 1.1, edge_len), color=WALL_COLOR)

# ----------------------------------------------------------------- HUD
hud_text = Text(text='', position=(-0.86, 0.45), scale=1.35, color=color.white)
title_text = Text(text='3D SNAKE   arrows / WASD to move   R to restart',
                  position=(-0.86, 0.40), scale=1.0, color=color.gray)
message_text = Text(text='', position=(0, 0), scale=2.6, color=color.orange_red)
message_text.enabled = False

# ------------------------------------------------------------ game state
snake = []            # list of (col, row), head first
snake_objs = []       # meshes matching snake cells
targets = []          # target positions for smooth interpolation
direction = (1, 0)    # (dc, dr)
pending_direction = (1, 0)
food_cell = None
food_obj = None
score = 0
interval = START_INTERVAL
move_timer = 0.0
game_over = False
won = False


def make_segment(col, row, is_head):
    return Entity('cube', parent=snake_parent,
                  position=(cx(col), 0.5, cz(row)),
                  scale=(1.0, 1.0, 1.0) if is_head else (0.85, 0.85, 0.85),
                  color=(HEAD_COLOR if is_head else BODY_COLOR))


def spawn_food():
    global food_cell, food_obj
    free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in snake]
    if not free:
        food_cell = None
        if food_obj:
            destroy(food_obj)
            food_obj = None
        return False
    food_cell = random.choice(free)
    c, r = food_cell
    if food_obj is None:
        food_obj = Entity('cube', parent=food_parent,
                          position=(cx(c), 0.6, cz(r)),
                          scale=(0.8, 0.8, 0.8), color=color.orange_red)
    else:
        food_obj.position = (cx(c), 0.6, cz(r))
    return True


def update_hud():
    hud_text.text = f'Score: {score}    Length: {len(snake)}    Speed: {int(START_INTERVAL / interval * 100)}%'


def reset():
    global snake, snake_objs, targets, direction, pending_direction
    global score, interval, move_timer, game_over, won, food_cell, food_obj
    for e in snake_objs:
        destroy(e)
    snake_objs = []
    snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
    for i, (c, r) in enumerate(snake):
        snake_objs.append(make_segment(c, r, i == 0))
    targets = [Vec3(cx(c), 0.5, cz(r)) for c, r in snake]
    direction = (1, 0)
    pending_direction = (1, 0)
    score = 0
    interval = START_INTERVAL
    move_timer = 0.0
    game_over = False
    won = False
    food_cell = None
    if food_obj:
        destroy(food_obj)
        food_obj = None
    spawn_food()
    update_hud()
    message_text.text = ''
    message_text.enabled = False


def end_game(winner):
    global game_over, won
    game_over = True
    won = winner
    message_text.text = 'YOU WIN!   press R to play again' if winner else 'GAME OVER   press R to restart'
    message_text.enabled = True
    for i, e in enumerate(snake_objs):
        e.color = (color.lime if winner else color.orange_red) if i == 0 else (
            color.lime if winner else color.orange)
    # snap everything to the grid so it looks tidy
    for e, t in zip(snake_objs, targets):
        e.position = t


def try_turn(dc, dr):
    global pending_direction
    if (dc, dr) == (-direction[0], -direction[1]):   # no instant reversal
        return
    pending_direction = (dc, dr)


def step():
    global direction, score, interval, food_cell
    direction = pending_direction
    dc, dr = direction
    hc, hr = snake[0]
    nc, nr = hc + dc, hr + dr

    if not (0 <= nc < GRID and 0 <= nr < GRID):       # hit a wall
        end_game(False)
        return

    eating = ((nc, nr) == food_cell)
    body = snake if eating else snake[:-1]
    if (nc, nr) in body:                             # hit itself
        end_game(False)
        return

    snake.insert(0, (nc, nr))
    targets.insert(0, Vec3(cx(nc), 0.5, cz(nr)))
    snake_objs.insert(0, make_segment(nc, nr, True))

    if eating:
        score += 1
        interval = max(MIN_INTERVAL, interval - SPEEDUP_PER_FOOD)
        if not spawn_food():
            end_game(True)
    else:
        snake.pop()
        targets.pop()
        destroy(snake_objs.pop())

    for i, e in enumerate(snake_objs):
        e.color = HEAD_COLOR if i == 0 else BODY_COLOR
        e.scale = (1.0, 1.0, 1.0) if i == 0 else (0.85, 0.85, 0.85)

    update_hud()


reset()

# ---------------------------------------------------------------- update
def update():
    global move_timer

    if pressed('escape'):
        application.quit()

    if pressed('up') or pressed('up arrow') or pressed('w'):
        try_turn(0, 1)
    if pressed('down') or pressed('down arrow') or pressed('s'):
        try_turn(0, -1)
    if pressed('right') or pressed('right arrow') or pressed('d'):
        try_turn(1, 0)
    if pressed('left') or pressed('left arrow') or pressed('a'):
        try_turn(-1, 0)
    if pressed('r'):
        reset()

    # animate the food cube
    if food_obj:
        food_obj.rotation_y += time.dt * 130
        food_obj.rotation_x = math.sin(time.time() * 3.0) * 15
        food_obj.y = 0.62 + math.sin(time.time() * 4.0) * 0.14

    if not game_over:
        move_timer += time.dt
        while move_timer >= interval and not game_over:
            move_timer -= interval
            step()

        # smooth sliding of the segments between grid steps
        dist = CELL * time.dt / interval
        for e, t in zip(snake_objs, targets):
            if (e.position - t).length_squared() > 1e-6:
                e.position = move_towards(e.position, t, dist)
    else:
        move_timer = 0.0


app.run()
