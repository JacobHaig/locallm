from ursina import *
import random

GRID = 20
BASE_DELAY = 0.22
MIN_DELAY = 0.06
SPEEDUP = 0.004

app = Ursina()
window.color = color.rgb(20, 20, 35)

# ---------- World ----------
ground = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
                texture_scale=(GRID, GRID), color=color.rgb(45, 45, 70),
                position=(0, 0, 0))

# border walls
wall_color = color.rgb(90, 90, 140)
for pos, scale in [((GRID / 2 + 0.5, 0.4, 0), (1, 0.8, GRID + 2)),
                   ((-GRID / 2 - 0.5, 0.4, 0), (1, 0.8, GRID + 2)),
                   ((0, 0.4, GRID / 2 + 0.5), (GRID + 2, 0.8, 1)),
                   ((0, 0.4, -GRID / 2 - 0.5), (GRID + 2, 0.8, 1))]:
    Entity(model='cube', color=wall_color, position=pos, scale=scale)

# checkered cells (subtle)
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(0.95, 0.02, 0.95),
                   position=(x - GRID / 2 + 0.5, 0.01, z - GRID / 2 + 0.5),
                   color=color.rgb(55, 55, 85))

# ---------- Camera ----------
camera.position = (0, 22, -17)
camera.rotation_x = 52

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.rgb(255, 80, 80), origin=(0, 0), enabled=False)

# ---------- Snake / Food ----------
snake_mat = color.rgb(80, 220, 120)
head_mat = color.rgb(120, 255, 160)
food_mat = color.rgb(255, 120, 60)

snake = []
snake_entities = []
food = None
direction = Vec3(1, 0, 0)
pending_direction = direction
score = 0
game_over = False
move_timer = 0.0


def cell_to_world(cell):
    return Vec3(cell.x - GRID / 2 + 0.5, 0.5, cell.y - GRID / 2 + 0.5)


def spawn_food():
    global food
    free = [(x, z) for x in range(GRID) for z in range(GRID)
            if Vec3(x, z) not in snake]
    if not free:
        end_game()
        return
    cell = random.choice(free)
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.8, texture='white_cube',
                  color=food_mat, position=cell_to_world(cell))
    food.rotation_y = 45


def reset_game():
    global snake, snake_entities, food, direction, pending_direction
    global score, game_over, move_timer

    for e in snake_entities:
        destroy(e)
    if food:
        destroy(food)

    snake = [Vec3(10, 10), Vec3(9, 10), Vec3(8, 10)]
    direction = Vec3(1, 0, 0)
    pending_direction = direction
    score = 0
    game_over = False
    move_timer = 0.0

    for i, cell in enumerate(snake):
        e = Entity(model='cube', scale=0.9, texture='white_cube',
                   position=cell_to_world(cell),
                   color=head_mat if i == 0 else snake_mat)
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\n\nPress R to restart'
    game_over_text.enabled = True


def set_direction(new_dir):
    global pending_direction
    # block 180-degree turns
    if new_dir + pending_direction == Vec3(0, 0, 0):
        return
    pending_direction = new_dir


def input(key):
    if key in ('left arrow', 'a'):
        set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        set_direction(Vec3(1, 0, 0))
    elif key in ('up arrow', 'w'):
        set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        set_direction(Vec3(0, 0, -1))
    elif key == 'r' and game_over:
        reset_game()


def current_delay():
    return max(MIN_DELAY, BASE_DELAY - score * SPEEDUP)


def step():
    global food, score

    direction_new = pending_direction

    head = snake[0] + direction_new
    # wall collision
    if head.x < 0 or head.x >= GRID or head.y < 0 or head.y >= GRID:
        end_game()
        return
    # self collision (tail cell is fine if not growing, but keep it simple)
    if head in snake:
        end_game()
        return

    snake.insert(0, head)
    e = Entity(model='cube', scale=0.9, texture='white_cube',
               position=cell_to_world(head), color=head_mat)
    snake_entities.append(e)

    # recolor old head
    if len(snake_entities) > 1:
        snake_entities[1].color = snake_mat

    if head == Vec3(food.x if hasattr(food, 'x') else -1,
                    food.y if hasattr(food, 'y') else -1) or \
       (food and (head.x, head.y) == (int(food.x + GRID / 2 - 0.5),
                                      int(food.z + GRID / 2 - 0.5))):
        score += 1
        score_text.text = f'Score: {score}'
        spawn_food()
        # grow: add one extra segment at the tail so no pop this step
        tail = snake[-1]
        e2 = Entity(model='cube', scale=0.9, texture='white_cube',
                    position=cell_to_world(tail), color=snake_mat)
        snake_entities.append(e2)
    else:
        removed = snake.pop()
        # remove matching entity (last one with that position)
        for ent in reversed(snake_entities):
            if ent.position == cell_to_world(removed):
                destroy(ent)
                break
        if ent in snake_entities:
            snake_entities.remove(ent)

    # move food pop animation
    if food:
        food.y = 0.5 + abs(sin(time.real_time * 3)) * 0.25


def update():
    global move_timer
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= current_delay():
        move_timer = 0.0
        step()


reset_game()
app.run()
