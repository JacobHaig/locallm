from ursina import *
import random

GRID = 20

app = Ursina(title='3D Snake')
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- board ----------
ground = Entity(model='plane', scale=(GRID, 1, GRID), position=(GRID / 2, 0, GRID / 2),
                texture='white_cube', texture_scale=(GRID, GRID), color=color.rgb(46, 125, 50))

for i in range(GRID + 1):
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(i, 0.02, GRID / 2), color=color.rgba(0, 0, 0, 60), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(GRID / 2, 0.02, i), color=color.rgba(0, 0, 0, 60), unlit=True)

wall_color = color.rgb(90, 90, 90)
wall_h = 0.8
wall_t = 1.0
Entity(model='cube', scale=(GRID + 2 * wall_t, wall_h, wall_t), position=(GRID / 2, wall_h / 2, -wall_t / 2), color=wall_color)
Entity(model='cube', scale=(GRID + 2 * wall_t, wall_h, wall_t), position=(GRID / 2, wall_h / 2, GRID + wall_t / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID), position=(-wall_t / 2, wall_h / 2, GRID / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID), position=(GRID + wall_t / 2, wall_h / 2, GRID / 2), color=wall_color)

# ---------- camera ----------
camera.position = (GRID / 2, 22, GRID / 2 - 16)
camera.look_at(Vec3(GRID / 2, 0, GRID / 2))

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.4, color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)

# ---------- game state ----------
segments = []        # list of Entities, index 0 = head
snake_cells = []     # list of (x, z), index 0 = head
direction = Vec2(1, 0)
queued_direction = None
timer = 0
score = 0
game_over = False
food = None
food_pos = None


def world_pos(cell):
    return Vec3(cell[0] + 0.5, 0.5, cell[1] + 0.5)


def spawn_food():
    global food, food_pos, game_over
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake_cells]
    if not free:
        game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        return
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, position=world_pos(food_pos), color=color.red)


def reset():
    global segments, snake_cells, direction, queued_direction, timer, score, game_over, food
    for e in segments:
        destroy(e)
    segments = []
    snake_cells = []
    if food:
        destroy(food)
        food = None
    start = [(9, 10), (8, 10), (7, 10)]
    for i, cell in enumerate(start):
        c = color.lerp(color.green, color.dark_green, min(i / 8.0, 1.0))
        segments.append(Entity(model='cube', scale=0.9, position=world_pos(cell), color=c))
    snake_cells = list(start)
    direction = Vec2(1, 0)
    queued_direction = None
    timer = 0
    score = 0
    game_over = False
    game_over_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()


def try_set_direction(d):
    global queued_direction
    if d.x == -direction.x and d.y == -direction.y:
        return  # no 180-degree turns
    queued_direction = d


def step():
    global direction, queued_direction, game_over, score, snake_cells, segments
    if queued_direction is not None:
        direction = queued_direction
        queued_direction = None

    head = snake_cells[0]
    nx = head[0] + int(direction.x)
    nz = head[1] + int(direction.y)

    # wall or self collision
    if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in snake_cells:
        game_over = True
        game_over_text.text = 'GAME OVER\nScore: {}\nPress R to restart'.format(score)
        return

    ate = (nx, nz) == food_pos
    snake_cells.insert(0, (nx, nz))

    if ate:
        score += 1
        score_text.text = 'Score: {}'.format(score)
        c = color.lerp(color.green, color.dark_green, min(len(segments) / 8.0, 1.0))
        segments.insert(0, Entity(model='cube', scale=0.9, position=world_pos((nx, nz)), color=c))
        spawn_food()
    else:
        old = segments.pop()
        snake_cells.pop()
        destroy(old)
        new_seg = Entity(model='cube', scale=0.9, position=world_pos((nx, nz)), color=color.green)
        segments.insert(0, new_seg)


def update():
    global timer
    if game_over:
        if held_keys['r']:
            reset()
        return

    # steering (checked continuously, applied on next step)
    if held_keys['up'] or held_keys['w']:
        try_set_direction(Vec2(0, -1))
    elif held_keys['down'] or held_keys['s']:
        try_set_direction(Vec2(0, 1))
    elif held_keys['left'] or held_keys['a']:
        try_set_direction(Vec2(-1, 0))
    elif held_keys['right'] or held_keys['d']:
        try_set_direction(Vec2(1, 0))

    if food:
        food.rotation_y += time.dt * 120
        food.y = 0.5 + abs(sin(time.time * 4)) * 0.15

    timer += time.dt
    interval = max(0.07, 0.22 - score * 0.005)  # speed increases gradually
    if timer >= interval:
        timer = 0
        step()


reset()
app.run()
