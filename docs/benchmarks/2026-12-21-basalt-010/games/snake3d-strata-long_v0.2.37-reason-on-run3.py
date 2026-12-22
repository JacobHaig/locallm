from ursina import *
import random

GRID = 20

app = Ursina()
window.color = color.rgb(18, 18, 32)
window.title = '3D Snake'

camera.position = (0, 22, -18)
camera.rotation_x = 55

AmbientLight(color=color.rgb(120, 120, 140))
DirectionalLight(shadows=True)

floor = Entity(model='plane', scale=GRID, y=0,
               color=color.rgb(45, 50, 70), collider='box')

# walls around the board
wall_color = color.rgb(90, 90, 120)
for pos, sc in [((0, 0.5, -GRID/2 - 0.25), (GRID + 1, 1, 0.5)),
                ((0, 0.5,  GRID/2 + 0.25), (GRID + 1, 1, 0.5)),
                ((-GRID/2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
                (( GRID/2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1))]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white)
game_over_text = None

snake_cells = []
snake_entities = []
food = None
food_cell = None
direction = Vec2(0, 1)
score = 0
move_timer = 0.0
game_over = False


def cell_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


def spawn_food():
    global food, food_cell
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if (x, z) not in snake_cells]
    if not free:
        end_game()
        return
    food_cell = random.choice(free)
    if food:
        food.position = cell_world(*food_cell)
        food.enabled = True
    else:
        food = Entity(model='cube', scale=0.8, color=color.rgb(220, 60, 60),
                      position=cell_world(*food_cell))


def base_interval():
    return max(0.07, 0.22 - score * 0.006)


def end_game():
    global game_over, game_over_text
    game_over = True
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(
        text=f'GAME OVER\nScore: {score}\nPress R to restart',
        position=(0, 0), scale=2, origin=(0, 0),
        color=color.rgb(255, 80, 80))


def reset_game():
    global snake_cells, snake_entities, direction, score, move_timer
    global game_over, food_cell, game_over_text
    for e in snake_entities:
        destroy(e)
    snake_cells = [(GRID // 2, GRID // 2),
                   (GRID // 2, GRID // 2 - 1),
                   (GRID // 2, GRID // 2 - 2)]
    snake_entities = [Entity(model='cube', scale=0.9,
                             color=color.green,
                             position=cell_world(*c)) for c in snake_cells]
    direction = Vec2(0, 1)
    score = 0
    move_timer = 0.0
    game_over = False
    food_cell = None
    score_text.text = 'Score: 0'
    if game_over_text:
        destroy(game_over_text)
        game_over_text = None
    spawn_food()


def step():
    global score
    head = snake_cells[0]
    new_head = (head[0] + int(direction.x), head[1] + int(direction.y))
    nx, nz = new_head
    if not (0 <= nx < GRID and 0 <= nz < GRID):
        end_game()
        return
    eating = (new_head == food_cell)
    body_to_check = snake_cells if eating else snake_cells[:-1]
    if new_head in body_to_check:
        end_game()
        return
    snake_cells.insert(0, new_head)
    e = Entity(model='cube', scale=0.9, color=color.green,
               position=cell_world(*new_head))
    snake_entities.insert(0, e)
    if eating:
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
    else:
        snake_cells.pop()
        destroy(snake_entities.pop())


def update():
    global direction, move_timer
    if game_over:
        if held_keys['r']:
            reset_game()
        return

    want = None
    if held_keys['up arrow'] or held_keys['w']:
        want = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        want = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        want = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        want = (1, 0)

    if want and want != (-int(direction.x), -int(direction.y)):
        direction = Vec2(*want)

    move_timer += time.dt
    if move_timer >= base_interval():
        move_timer = 0.0
        step()


reset_game()
app.run()
