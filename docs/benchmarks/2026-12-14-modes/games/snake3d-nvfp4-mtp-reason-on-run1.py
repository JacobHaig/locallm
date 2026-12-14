from ursina import *
import random

GRID = 20


def to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 20, -17)
camera.rotation_x = 50

DirectionalLight(y=10, shadows=True)
AmbientLight(255, 255, 255, intensity=0.4)

# Floor
Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
       color=color.rgb(45, 95, 55), collider='box')

# Walls
wall_color = color.rgb(90, 90, 110)
Entity(model='cube', scale=(GRID + 1, 1.5, 0.5), y=0.65, z=-GRID / 2 - 0.25, color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1.5, 0.5), y=0.65, z=GRID / 2 + 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1.5, GRID + 1), y=0.65, x=-GRID / 2 - 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1.5, GRID + 1), y=0.65, x=GRID / 2 + 0.25, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), scale=2.2, color=color.red, enabled=False)

snake = []
segments = []
direction = Vec2(1, 0)
food_cell = None
score = 0
alive = True
step_time = 0.2
move_timer = 0.0

food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red,
              position=(0, 0.5, 0))


def make_segment(cell, is_head):
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
               color=color.rgb(120, 255, 120) if is_head else color.green,
               position=to_world(cell))
    segments.append(e)
    snake.append(cell)


def place_food():
    global food_cell, alive
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake]
    if not free:
        game_over('YOU WIN!\nPress R to play again')
        return
    food_cell = random.choice(free)
    food.position = to_world(food_cell)


def game_over(msg='GAME OVER\nPress R to restart'):
    global alive
    alive = False
    game_over_text.text = msg
    game_over_text.enabled = True


def reset():
    global snake, segments, direction, score, alive, step_time, move_timer
    for e in segments:
        destroy(e)
    segments = []
    snake = []
    direction = Vec2(1, 0)
    score = 0
    step_time = 0.2
    move_timer = 0.0
    alive = True
    game_over_text.enabled = False
    make_segment((5, 10), True)
    make_segment((4, 10), False)
    make_segment((3, 10), False)
    score_text.text = 'Score: 0'
    place_food()


def step():
    global score, alive, step_time
    head = snake[0]
    new = (head[0] + int(direction.x), head[1] + int(direction.y))
    x, z = new

    if x < 0 or x >= GRID or z < 0 or z >= GRID or new in snake[:-1]:
        game_over()
        return

    eating = (new == food_cell)

    # new head
    e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
              color=color.rgb(120, 255, 120), position=to_world(new))
    segments.insert(0, e)
    snake.insert(0, new)

    if not eating:
        destroy(segments.pop())
        snake.pop()
    else:
        score += 1
        step_time = max(0.07, 0.2 - score * 0.004)
        score_text.text = f'Score: {score}'
        place_food()
        if not alive:
            return

    # recolor body
    for i, seg in enumerate(segments):
        seg.color = color.rgb(120, 255, 120) if i == 0 else color.green


def update():
    global direction, alive
    food.rotation_y += time.dt * 90

    if not alive:
        if held_keys['r']:
            reset()
        return

    new_dir = direction
    if held_keys['up arrow'] or held_keys['w']:
        new_dir = Vec2(0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = Vec2(0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = Vec2(-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = Vec2(1, 0)

    if new_dir != -direction:
        direction = new_dir

    move_timer += time.dt
    if move_timer >= step_time:
        move_timer = 0.0
        step()


reset()
app.run()
