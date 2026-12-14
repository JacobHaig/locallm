from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2

def cell_to_world(c):
    return Vec3(c[0] - OFF, 0.5, c[1] - OFF)

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Scene ----------------
floor = Entity(model='plane', scale=GRID + 2, color=color.rgb(34, 90, 50), double_sided=True)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.02, 0),
           color=color.rgba(255, 255, 255, 60), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, p),
           color=color.rgba(255, 255, 255, 60), unlit=True)

wall_color = color.rgb(70, 70, 110)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, -(GRID / 2 + 0.25)), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, (GRID / 2 + 0.25)), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-(GRID / 2 + 0.25), 0.6, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=((GRID / 2 + 0.25), 0.6, 0), color=wall_color)

camera.position = (0, 17, -14)
camera.look_at(Vec3(0, 0, 2))

# ---------------- HUD ----------------
score_text = Text(text='Score: 0', parent=camera, position=(-2.6, 1.7, 2),
                  scale=0.3, color=color.white)
hint_text = Text(text='Steer with WASD / Arrow keys', parent=camera,
                 position=(0, -1.85, 2), origin=(0, 0), scale=0.2,
                 color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='GAME OVER\nPress R to restart', parent=camera,
                      position=(0, 0.5, 2), origin=(0, 0), scale=0.4,
                      color=color.red, enabled=False)

# ---------------- Game state ----------------
snake = []
segments = []
food = None
food_cell = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0.0

def move_interval():
    return max(0.08, 0.22 - score * 0.004)

def update_score_text():
    score_text.text = 'Score: %s' % score

def spawn_food():
    global food, food_cell
    free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in snake]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.red,
                  position=cell_to_world(food_cell))

def add_segment():
    seg = Entity(model='cube', scale=0.9, color=color.green)
    segments.append(seg)
    return seg

def reset():
    global snake, segments, food, food_cell, direction, next_direction
    global score, game_over, move_timer
    for s in segments:
        destroy(s)
    segments.clear()
    snake.clear()
    if food:
        destroy(food)
    food = None
    food_cell = None

    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (0, 1)
    next_direction = direction
    score = 0
    game_over = False
    move_timer = 0.0

    game_over_text.enabled = False
    for c in snake:
        seg = add_segment()
        seg.position = cell_to_world(c)
    segments[0].color = color.lime
    spawn_food()
    update_score_text()

def end_game():
    global game_over
    game_over = True
    game_over_text.enabled = True
    if segments:
        segments[0].color = color.red

def step():
    global direction, next_direction, score, move_timer
    direction = next_direction
    head = snake[0]
    new = (head[0] + direction[0], head[1] + direction[1])

    hit_wall = not (0 <= new[0] < GRID and 0 <= new[1] < GRID)
    hit_self = new in snake
    if hit_wall or hit_self:
        end_game()
        return

    snake.insert(0, new)
    if new == food_cell:
        score += 1
        update_score_text()
        if food:
            destroy(food)
        food = None
        spawn_food()
        if game_over:
            return
    else:
        snake.pop()

    while len(segments) < len(snake):
        add_segment()
    for seg, c in zip(segments, snake):
        seg.position = cell_to_world(c)
    segments[0].color = color.lime

def get_input_direction():
    if held_keys['w'] or held_keys['up arrow']:
        return (0, 1)
    if held_keys['s'] or held_keys['down arrow']:
        return (0, -1)
    if held_keys['a'] or held_keys['left arrow']:
        return (-1, 0)
    if held_keys['d'] or held_keys['right arrow']:
        return (1, 0)
    return None

def update():
    global direction, next_direction, move_timer

    if game_over:
        if held_keys['r']:
            reset()
        return

    nd = get_input_direction()
    if nd is not None and nd != (-direction[0], -direction[1]):
        next_direction = nd

    move_timer += time.dt
    if move_timer >= move_interval():
        move_timer = 0.0
        step()

    if food:
        food.rotation_y += 120 * time.dt
        food.y = 0.5 + math.sin(time.time() * 4) * 0.15

reset()
app.run()
