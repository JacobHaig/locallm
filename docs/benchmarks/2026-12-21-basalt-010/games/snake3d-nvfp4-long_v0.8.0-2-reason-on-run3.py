from ursina import *
import random

GRID = 20


def world_pos(x, y):
    return Vec3(x - (GRID - 1) / 2.0, 0.5, y - (GRID - 1) / 2.0)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

scene.background = color.rgb(20, 24, 34)

DirectionalLight(y=60, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(120, 120, 140), intensity=0.5)

camera.position = (0, 24, -22)
camera.look_at(Vec3(0, 0, 0))

# Board
floor = Entity(model='plane', scale=(GRID, 1, GRID), origin_y=0.5,
               color=color.rgb(46, 96, 56),
               shader=lit_with_shadows_shader, double_sided=True)

wall_color = color.rgb(90, 70, 50)
for i in range(GRID):
    # north / south walls
    Entity(model='cube', position=(i - (GRID - 1) / 2, 0.5, GRID / 2 + 0.5),
           scale=(1, 1.2, 1), color=wall_color, collider='box')
    Entity(model='cube', position=(i - (GRID - 1) / 2, 0.5, -GRID / 2 - 0.5),
           scale=(1, 1.2, 1), color=wall_color, collider='box')
    # east / west walls
    Entity(model='cube', position=(GRID / 2 + 0.5, 0.5, i - (GRID - 1) / 2),
           scale=(1, 1.2, 1), color=wall_color, collider='box')
    Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, i - (GRID - 1) / 2),
           scale=(1, 1.2, 1), color=wall_color, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=2.2,
                  color=color.white, origin=(-0.5, 0.5))
hint_text = Text(text='WASD / Arrows to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.6,
                 color=color.rgba(255, 255, 255, 160), origin=(-0.5, -0.5))
gameover_text = Text(text='', position=(0, 0.05), scale=4,
                     color=color.rgb(255, 60, 60), origin=('center', 'center'),
                     enabled=False)

# Game state
snake = []
cubes = []
targets = []
direction = Vec2(1, 0)
pending = []
food_pos = None
food = None
score = 0
step_time = 0.25
step_timer = 0.0
game_over = False


def spawn_food():
    global food_pos, food
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in snake]
    food_pos = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                  position=world_pos(*food_pos),
                  color=color.rgb(230, 60, 60),
                  shader=lit_with_shadows_shader)


def make_segment(grid_x, grid_y, is_head):
    c = Entity(model='cube', scale=(0.9, 1, 0.9),
               position=world_pos(grid_x, grid_y),
               color=color.rgb(80, 220, 90) if is_head else color.rgb(40, 160, 70),
               shader=lit_with_shadows_shader, collider='box')
    return c


def restart():
    global snake, cubes, targets, direction, pending, score, step_time
    global step_timer, game_over, food_pos, food
    for c in cubes:
        destroy(c)
    if food:
        destroy(food)
    snake = [(10, 10), (9, 10), (8, 10)]
    direction = Vec2(1, 0)
    pending = []
    score = 0
    step_time = 0.25
    step_timer = 0.0
    game_over = False
    score_text.text = 'Score: 0'
    gameover_text.enabled = False
    cubes = [make_segment(*snake[0], True)] + \
            [make_segment(*s, False) for s in snake[1:]]
    targets = [world_pos(*s) for s in snake]
    spawn_food()


def queue_dir(d):
    last = pending[-1] if pending else direction
    if d != last and d != -last and len(pending) < 2:
        pending.append(d)


def trigger_game_over():
    global game_over
    game_over = True
    cubes[0].color = color.rgb(200, 40, 40)
    gameover_text.text = 'GAME OVER\nPress R to restart'
    gameover_text.enabled = True


def do_step():
    global snake, cubes, targets, direction, food_pos, score, step_time
    if pending:
        direction = pending.pop(0)

    head = snake[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.y))
    grows = (new_head == food_pos)
    body_to_check = snake if grows else snake[:-1]

    if (new_head[0] < 0 or new_head[0] >= GRID or
            new_head[1] < 0 or new_head[1] >= GRID or
            new_head in body_to_check):
        trigger_game_over()
        return

    snake.insert(0, new_head)
    if grows:
        score += 1
        score_text.text = f'Score: {score}'
        step_time = max(0.08, 0.25 - score * 0.006)
        cubes.insert(0, make_segment(*snake[1], False))
        spawn_food()
    else:
        snake.pop()
        cubes.pop()

    for i, c in enumerate(cubes):
        c.color = (color.rgb(80, 220, 90) if i == 0
                   else color.rgb(40, 160, 70))
        targets[i] = world_pos(*snake[i])


def input(key):
    if game_over:
        if key == 'r':
            restart()
        return
    if key in ('up arrow', 'w'):
        queue_dir(Vec2(0, 1))
    elif key in ('down arrow', 's'):
        queue_dir(Vec2(0, -1))
    elif key in ('left arrow', 'a'):
        queue_dir(Vec2(-1, 0))
    elif key in ('right arrow', 'd'):
        queue_dir(Vec2(1, 0))


def update():
    global step_timer
    if food:
        food.rotation_y += 120 * time.dt
        food.position.y = 0.55 + 0.15 * abs(sin(time.time * 4))

    if game_over:
        return

    step_timer += time.dt
    if step_timer >= step_time:
        step_timer -= step_time
        do_step()

    # smooth movement toward target cells
    frac = min(1.0, time.dt / step_time)
    for c, t in zip(cubes, targets):
        c.position = Vec3(c.position.x + (t.x - c.position.x) * frac, 0.5,
                          c.position.z + (t.z - c.position.z) * frac)


restart()
app.run()
