from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.28
MIN_INTERVAL = 0.07


def world(c):
    return Vec3(c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(22, 24, 34)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Entity(model=Camera(fov=60), position=(0, 27, -23), rotation_x=50)

floor = Entity(model='plane', texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(45, 70, 45), scale=(GRID, 1, GRID))

WALL_H = 1.0
wall_color = color.rgb(120, 70, 70)
for pos, scl in [
    ((0, WALL_H / 2, GRID / 2 + 0.25), (GRID + 1, WALL_H, 0.5)),
    ((0, WALL_H / 2, -GRID / 2 - 0.25), (GRID + 1, WALL_H, 0.5)),
    ((GRID / 2 + 0.25, WALL_H / 2, 0), (0.5, WALL_H, GRID + 1)),
    ((-GRID / 2 - 0.25, WALL_H / 2, 0), (0.5, WALL_H, GRID + 1)),
]:
    Entity(model='cube', position=pos, scale=scl, color=wall_color)

food = Entity(model='cube', scale=0.9, color=color.yellow)

score_text = Text(parent=camera, text='Score: 0', position=(-0.85, 0.42),
                  scale=1.6, color=color.white)
center_text = Text(parent=camera, origin=(0, 0), scale=3, color=color.red)
center_text.enabled = False

snake = []
segments = []
direction = (1, 0)
food_cell = (0, 0)
score = 0
game_over = False
move_timer = 0.0


def spawn_food():
    global food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        center_text.text = 'YOU WIN!\nPress R to restart'
        center_text.enabled = True
        end_game()
        return
    food_cell = random.choice(free)
    food.position = world(food_cell)


def sync_visuals():
    while len(segments) < len(snake):
        i = len(segments)
        if i == 0:
            segments.append(Entity(model='cube', scale=0.95, color=color.green))
        else:
            segments.append(Entity(model='cube', scale=0.85,
                                   color=color.rgb(60, 160, 60)))
    while len(segments) > len(snake):
        destroy(segments.pop())
    for e, cell in zip(segments, snake):
        e.position = world(cell)


def end_game():
    global game_over
    game_over = True
    if center_text.text == '':
        center_text.text = 'GAME OVER\nPress R to restart'
    center_text.enabled = True


def reset_game():
    global snake, segments, direction, score, game_over, move_timer
    for e in segments:
        destroy(e)
    segments = []
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0.0
    center_text.enabled = False
    center_text.text = ''
    score_text.text = 'Score: 0'
    spawn_food()
    sync_visuals()


def step():
    global score
    head = snake[0]
    new = (head[0] + direction[0], head[1] + direction[1])
    if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
        end_game()
        return
    eating = (new == food_cell)
    body = snake if eating else snake[:-1]
    if new in body:
        end_game()
        return
    snake.insert(0, new)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake.pop()
    sync_visuals()


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    interval = max(MIN_INTERVAL, BASE_INTERVAL - score * 0.01)
    if move_timer >= interval:
        move_timer = 0.0
        step()


def input(key):
    global direction
    if game_over:
        if key == 'r':
            reset_game()
        return
    if key in ('up arrow', 'w') and direction != (0, -1):
        direction = (0, 1)
    elif key in ('down arrow', 's') and direction != (0, 1):
        direction = (0, -1)
    elif key in ('left arrow', 'a') and direction != (1, 0):
        direction = (-1, 0)
    elif key in ('right arrow', 'd') and direction != (-1, 0):
        direction = (1, 0)


reset_game()
app.run()
