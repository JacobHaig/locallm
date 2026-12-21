from ursina import *
import random

GRID = 20
HALF = GRID / 2

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

camera.position = (0, 20, -17)
camera.rotation = (50, 0, 0)

# board (checkerboard)
Entity(model='plane', scale=(GRID, 1, GRID), y=0,
       texture='white_cube', texture_scale=(GRID, GRID),
       color=color.hex('3a7d44'), double_sided=True)

# walls
wall_color = color.hex('8b5a2b')
wall_specs = [
    ((0, 0.5, -HALF - 0.2), (GRID + 0.8, 1, 0.4)),
    ((0, 0.5,  HALF + 0.2), (GRID + 0.8, 1, 0.4)),
    ((-HALF - 0.2, 0.5, 0), (0.4, 1, GRID + 0.8)),
    (( HALF + 0.2, 0.5, 0), (0.4, 1, GRID + 0.8)),
]
for pos, sc in wall_specs:
    Entity(model='cube', position=pos, scale=sc, color=wall_color, collider='box')

score_text = Text('Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
go_text = Text('GAME OVER\npress R to restart', origin=(0, 0),
               position=(0, 0), scale=2, color=color.red)
go_text.enabled = False

def cell_pos(x, z):
    return (x - HALF + 0.5, 0.5, z - HALF + 0.5)

snake = []
snake_ents = []
food = None
dir_vec = (1, 0)
pending_dir = (1, 0)
score = 0
food_eaten = 0
game_over = False

def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake]
    if not free:
        end_game()
        return
    c = random.choice(free)
    food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                  position=cell_pos(*c), color=color.red, collider='box')

def make_head_entity():
    return Entity(model='cube', scale=(0.95, 0.95, 0.95),
                  color=color.hex('7CFC00'))

def reset_game():
    global snake, snake_ents, food, dir_vec, pending_dir, score, food_eaten, game_over
    for e in snake_ents:
        destroy(e)
    if food:
        destroy(food)
    snake = [(5, 10), (4, 10), (3, 10)]
    snake_ents = []
    head = make_head_entity()
    head.position = cell_pos(*snake[0])
    snake_ents.append(head)
    for c in snake[1:]:
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                   position=cell_pos(*c), color=color.hex('228B22'))
        snake_ents.append(e)
    dir_vec = (1, 0)
    pending_dir = (1, 0)
    score = 0
    food_eaten = 0
    game_over = False
    score_text.text = 'Score: 0'
    go_text.enabled = False
    spawn_food()
    unschedule(tick)
    schedule(tick, current_delay())

def current_delay():
    return max(0.07, 0.25 - food_eaten * 0.012)

def end_game():
    global game_over
    game_over = True
    unschedule(tick)
    go_text.enabled = True

def tick():
    global snake, snake_ents, dir_vec, score, food_eaten, game_over

    if not (pending_dir[0] == -dir_vec[0] and pending_dir[1] == -dir_vec[1]):
        dir_vec = pending_dir

    hx, hz = snake[0]
    nx, nz = hx + dir_vec[0], hz + dir_vec[1]

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    eating = (food is not None and (nx, nz) == (food.x and round(food.x + HALF - 0.5),
                                                        round(food.z + HALF - 0.5)))
    # check against food cell properly
    eating = False
    if food is not None:
        fx, fz = round(food.x + HALF - 0.5), round(food.z + HALF - 0.5)
        eating = (nx, fz if False else nz) == (nx, nz) and (nx, nz) == (fx, fz)

    # self collision (tail moves away unless growing)
    body_to_check = snake if eating else snake[:-1]
    if (nx, nz) in body_to_check:
        end_game()
        return

    new_snake = [(nx, nz)] + snake
    if eating:
        food_eaten += 1
        score += 10
        score_text.text = 'Score: %d' % score
        destroy(food)
        spawn_food()
    else:
        destroy(snake_ents[-1])
        snake_ents.pop()

    head = make_head_entity()
    head.position = cell_pos(nx, nz)
    snake_ents.insert(0, head)
    snake = new_snake

    # reposition remaining body segments
    for i in range(1, len(snake)):
        snake_ents[i].position = cell_pos(*snake[i])

    # speed up gradually
    unschedule(tick)
    schedule(tick, current_delay())

def input(key):
    global dir_vec, pending_dir, game_over
    if game_over:
        if key == 'r':
            reset_game()
        return
    mapping = {
        'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in mapping:
        d = mapping[key]
        if not (d[0] == -dir_vec[0] and d[1] == -dir_vec[1]):
            pending_dir = d

reset_game()
app.run()
