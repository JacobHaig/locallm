from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (0, 26, 20)
camera.rotation = (52, 0, 0)
camera.fov = 55

# Board
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(40, 60, 40),
               position=(0, -0.01, 0))
grid = Entity(model='grid', scale=(GRID, 1, GRID), color=color.rgb(70, 110, 70),
              position=(0, 0, 0))

# Walls
wall_color = color.rgb(90, 90, 110)
wall_h = 1.0
Entity(model='cube', scale=(GRID + 1, wall_h, 1), color=wall_color,
       position=(0, wall_h / 2, -GRID / 2 - 0.5))
Entity(model='cube', scale=(GRID + 1, wall_h, 1), color=wall_color,
       position=(0, wall_h / 2, GRID / 2 + 0.5))
Entity(model='cube', scale=(1, wall_h, GRID + 1), color=wall_color,
       position=(-GRID / 2 - 0.5, wall_h / 2, 0))
Entity(model='cube', scale=(1, wall_h, GRID + 1), color=wall_color,
       position=(GRID / 2 + 0.5, wall_h / 2, 0))

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(0, 0))
gameover_text = Text(text='GAME OVER\n\nPress R to restart', position=(0, 0),
                     scale=2.2, color=color.red, origin=(0, 0), alignment='center',
                     enabled=False)

# Game state
snake = []          # list of (gx, gz) grid coords, head first
segments = []       # entities matching snake order
direction = Vec2(1, 0)
food = None
food_pos = None
score = 0
tick = 0.18
timer = 0.0
game_over = False


def cell_to_world(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


def add_segment(g, is_head):
    e = Entity(model='cube', scale=0.92,
               color=color.lime if is_head else color.green,
               position=cell_to_world(g[0], g[1]))
    segments.insert(0, e)


def update_score():
    global score_text
    score_text.text = f'Score: {score}'


def spawn_food():
    global food, food_pos
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake]
    if not free:
        trigger_game_over()
        return
    food_pos = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.orange,
                  position=cell_to_world(food_pos[0], food_pos[1]))


def reset():
    global snake, segments, direction, score, tick, timer, game_over, food, food_pos
    for e in segments:
        destroy(e)
    segments = []
    if food is not None:
        destroy(food)
    snake = []
    start_x = GRID // 2
    start_z = GRID // 2
    for gx in range(start_x, start_x - 3, -1):
        snake.append((gx, start_z))
        add_segment((gx, start_z), is_head=(gx == start_x))
    direction = Vec2(1, 0)
    score = 0
    tick = 0.18
    timer = 0.0
    game_over = False
    gameover_text.enabled = False
    update_score()
    spawn_food()


def trigger_game_over():
    global game_over
    game_over = True
    gameover_text.enabled = True


def step():
    global direction, snake, segments, score, tick, game_over
    new_head = (snake[0][0] + int(direction.x), snake[0][1] + int(direction.y))

    # Wall collision
    if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
        trigger_game_over()
        return

    eating = (new_head == food_pos)
    body = snake if eating else snake[:-1]
    if new_head in body:
        trigger_game_over()
        return

    if eating:
        score += 1
        tick = max(0.06, tick * 0.96)
        update_score()
        destroy(food)
        food = None
        snake.insert(0, new_head)
        # recolor old head
        if len(segments) > 0:
            segments[0].color = color.green
        add_segment(new_head, is_head=True)
        spawn_food()
    else:
        snake.insert(0, new_head)
        snake.pop()
        segments[-1].destroy()
        segments.pop()
        if len(segments) > 0:
            segments[0].color = color.green
        add_segment(new_head, is_head=True)

    # Snap entities to new grid positions
    for i, g in enumerate(snake):
        segments[i].position = cell_to_world(g[0], g[1])


def update():
    global timer
    if game_over:
        return
    if food is not None:
        food.rotation.y += time.dt * 120
        food.rotation.x += time.dt * 60
    timer += time.dt
    if timer >= tick:
        timer = 0.0
        step()


def input(key):
    global direction, game_over
    dirs = {
        'w': Vec2(0, -1), 'up arrow': Vec2(0, -1),
        's': Vec2(0, 1), 'down arrow': Vec2(0, 1),
        'a': Vec2(-1, 0), 'left arrow': Vec2(-1, 0),
        'd': Vec2(1, 0), 'right arrow': Vec2(1, 0),
    }
    if key in dirs and not game_over:
        new_dir = dirs[key]
        if new_dir.x == -direction.x and new_dir.y == -direction.y:
            return  # no 180-degree turns
        direction = new_dir
    if key == 'r':
        reset()


reset()
app.run()
