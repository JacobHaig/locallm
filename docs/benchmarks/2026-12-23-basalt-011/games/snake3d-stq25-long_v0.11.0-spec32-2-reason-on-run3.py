from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'

camera.position = (0, 26, -18)
camera.rotation = (55, 0, 0)

Entity(model='plane', scale=(GRID, GRID), texture='grid',
       color=color.gray.darken(0.4))

# walls
def make_walls():
    o = GRID / 2 + 0.5
    Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -o), color=color.maroon)
    Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, o), color=color.maroon)
    Entity(model='cube', scale=(1, 1, GRID), position=(-o, 0.5, 0), color=color.maroon)
    Entity(model='cube', scale=(1, 1, GRID), position=(o, 0.5, 0), color=color.maroon)

make_walls()

food_entity = Entity(model='cube', scale=0.8, color=color.red, position=(0, 0.5, 0))

score_text = Text('Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text('GAME OVER\nPress R to restart', origin=(0, 0),
                      position=(0, 0.05), scale=2.5, color=color.orange)
game_over_text.enabled = False

snake = []
direction = (0, 1)
food = (0, 0)
score = 0
alive = True
step_timer = 0.0


def cell_pos(cell):
    return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


def snake_cells():
    return [(s.x, s.z) for s in snake]


def spawn_food():
    global food
    occupied = snake_cells()
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    if not free:
        alive = False
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True
        return
    food = random.choice(free)
    food_entity.position = cell_pos(food)


def reset():
    global snake, direction, score, alive, step_timer
    for s in snake:
        destroy(s)
    snake = []
    mid = GRID // 2
    for p in [(mid, mid), (mid, mid - 1), (mid, mid - 2)]:
        snake.append(Entity(model='cube', scale=0.9,
                            color=color.green, position=cell_pos(p)))
    direction = (0, 1)
    score = 0
    alive = True
    step_timer = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def interval():
    return max(0.07, 0.28 - score * 0.01)


def try_dir(d):
    if d == (-direction[0], -direction[1]):
        return
    global direction
    direction = d


def step():
    global score, alive
    head = snake[0]
    nxt = (head.x + direction[0], head.z + direction[1])

    eating = (nxt == food)
    body = snake_cells()
    if not eating:
        body = body[:-1]  # tail cell will be free

    if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID) or nxt in body:
        global alive
        alive = False
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        return

    seg = Entity(model='cube', scale=0.9, color=color.green, position=cell_pos(nxt))
    snake.insert(0, seg)
    for i, s in enumerate(snake):
        s.color = color.lime if i == 0 else color.green

    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        destroy(snake.pop())


def update():
    if alive:
        if held_keys['up arrow'] or held_keys['w']:
            try_dir((0, 1))
        if held_keys['down arrow'] or held_keys['s']:
            try_dir((0, -1))
        if held_keys['left arrow'] or held_keys['a']:
            try_dir((-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            try_dir((1, 0))

        step_timer += time.dt
        if step_timer >= interval():
            step_timer = 0
            step()

    if held_keys['r']:
        reset()


reset()
app.run()
