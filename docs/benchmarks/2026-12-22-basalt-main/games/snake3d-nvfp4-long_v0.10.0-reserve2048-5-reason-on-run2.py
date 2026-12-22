from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID = 20
BASE_SPEED = 0.22
MIN_SPEED = 0.08
SPEED_STEP = 0.008

app = Ursina()

window.title = '3D Snake'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = False

Entity.default_texture = load_texture('white_cube')

# ---------- Board ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(GRID / 2, 0, GRID / 2),
               color=color.color(0, 0, 0.25))

# grid lines
for i in range(GRID + 1):
    Entity(model='plane', scale=(0.03, 1, GRID), position=(i, 0.01, GRID / 2), color=color.dark_gray)
    Entity(model='plane', scale=(GRID, 1, 0.03), position=(GRID / 2, 0.01, i), color=color.dark_gray)

# walls
wall_h = 0.6
wall_color = color.gray
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(GRID / 2, wall_h / 2, -0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(GRID / 2, wall_h / 2, GRID + 0.5), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-0.5, wall_h / 2, GRID / 2), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(GRID + 0.5, wall_h / 2, GRID / 2), color=wall_color)

# ---------- Camera (angled top-down view) ----------
cam = Entity(position=(GRID / 2, 26, GRID / 2 + 12))
cam.look_at(Vec3(GRID / 2, 0, GRID / 2))
EditorCamera()  # lets you tweak lighting in editor only; harmless in game
destroy(EditorCamera)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(90, 90, 110))
Sky(color=color.rgb(20, 20, 40))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.gold)
message_text = Text(text='', position=(0, 0.1), scale=2, color=color.orange, anchor='center')
title_text = Text(text='3D SNAKE', position=(0, 0.42), scale=2.2, color=color.lime, anchor='center')

# ---------- Game objects ----------
snake_parts = []
food = None
direction = Vec3(1, 0, 0)
pending_direction = direction
grow_pending = 0
score = 0
alive = True
game_over_shown = False
speed = BASE_SPEED
move_interval = BASE_SPEED
last_move_time = 0.0


def cell_to_pos(x, z):
    return Vec3(x + 0.5, 0.35, z + 0.5)


def spawn_snake():
    global snake_parts
    start_x, start_z = GRID // 2, GRID // 2
    for i in range(3):
        e = Entity(model='cube', scale=0.9, color=color.green,
                   position=cell_to_pos(start_x - i, start_z))
        snake_parts.append((start_x - i, start_z))


def random_free_cell():
    occupied = set(snake_parts)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
    if not free:
        return None
    return random.choice(free)


def spawn_food():
    global food
    cell = random_free_cell()
    if cell is None:
        end_game(True)
        return
    if food:
        destroy(food)
    food = Entity(model='cube', scale=0.7, color=color.red,
                  position=cell_to_pos(cell[0], cell[1]))
    food.y = 0.4


def reset_game():
    global direction, pending_direction, grow_pending, score, alive
    global game_over_shown, speed, move_interval
    for p in snake_parts:
        destroy(p)
    snake_parts.clear()
    if food:
        destroy(food)
        food = None
    direction = Vec3(1, 0, 0)
    pending_direction = direction
    grow_pending = 0
    score = 0
    alive = True
    game_over_shown = False
    speed = BASE_SPEED
    move_interval = BASE_SPEED
    message_text.text = ''
    title_text.enabled = True
    spawn_snake()
    spawn_food()
    update_score_text()


def update_score_text():
    score_text.text = f'Score: {score}'
    speed_text.text = f'Speed: {speed * 1000:.0f} ms/step'


def end_game(won=False):
    global alive, game_over_shown
    alive = False
    if not game_over_shown:
        game_over_shown = True
        title_text.enabled = False
        if won:
            message_text.text = 'YOU WIN!\nPress R to restart'
            message_text.color = color.lime
        else:
            message_text.text = 'GAME OVER\nPress R to restart'
            message_text.color = color.red


def step():
    global direction, pending_direction, grow_pending, score
    global speed, move_interval

    direction = pending_direction
    head_x, head_z = snake_parts[-1]
    nx, nz = head_x + direction.x, head_z + direction.z

    # wall collision
    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    new_head = (nx, nz)

    # self collision (tail will move away unless growing)
    body_to_check = snake_parts[:-1] if grow_pending == 0 else snake_parts
    if new_head in body_to_check:
        end_game()
        return

    # move
    e = Entity(model='cube', scale=0.9, color=color.green, position=cell_to_pos(nx, nz))
    snake_parts.append(new_head)

    # eat?
    if food and (nx, nz) == (int(food.x), int(food.z - 0.5) if False else None) :
        pass
    if food:
        fx, fz = int(food.x - 0.5) + 0, int(food.z - 0.5)
        # compute grid cell of food
        fx = round(food.x - 0.5)
        fz = round(food.z - 0.5)
        if (nx, nz) == (fx, fz):
            score += 1
            grow_pending += 1
            speed = max(MIN_SPEED, speed - SPEED_STEP)
            move_interval = speed
            update_score_text()
            spawn_food()

    # growth / tail removal
    if grow_pending > 0:
        grow_pending -= 1
    else:
        tail = snake_parts.pop(0)
        if snake_parts or True:
            pass
        # destroy oldest entity
        if len(snake_parts) < len(snake_parts) + 1:
            pass
        # we destroy the entity that corresponds to the removed tail cell
        # find it: it's the first entity created; easier: keep dict
        tail_entity_map.pop(tail, None) if False else None
    # simple approach: destroy entity at removed tail position
    # (handled below via map)

def on_move():
    pass


# We'll implement stepping in update() using time accumulation for smooth speed control.
entity_map = {}  # (x,z) -> Entity  (only current body)


def step_snake():
    global direction, pending_direction, grow_pending, score
    global speed, move_interval

    direction = pending_direction
    head_x, head_z = snake_parts[-1]
    nx, nz = head_x + direction.x, head_z + direction.z

    if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
        end_game()
        return

    new_head = (nx, nz)
    body_to_check = snake_parts if grow_pending > 0 else snake_parts[:-1]
    if new_head in body_to_check:
        end_game()
        return

    head_entity = Entity(model='cube', scale=0.9, color=color.green,
                         position=cell_to_pos(nx, nz))
    entity_map[new_head] = head_entity
    snake_parts.append(new_head)

    fx = round(food.x - 0.5)
    fz = round(food.z - 0.5)
    if (nx, nz) == (fx, fz):
        score += 1
        grow_pending += 1
        speed = max(MIN_SPEED, speed - SPEED_STEP)
        move_interval = speed
        update_score_text()
        spawn_food()
    else:
        if grow_pending > 0:
            grow_pending -= 1
        else:
            tail = snake_parts.pop(0)
            if tail in entity_map:
                destroy(entity_map.pop(tail))

    # pulse food a bit
    if food:
        food.y = 0.4 + abs(sin(time.real_time * 3)) * 0.15
        food.rotation_y += 90 * time.deltaTime


def input(key):
    global pending_direction, alive, game_over_shown

    if key == 'r':
        reset_game()
        return

    if not alive:
        return

    moves = {
        'up arrow': Vec3(0, 0, -1), 'w': Vec3(0, 0, -1),
        'down arrow': Vec3(0, 0, 1), 's': Vec3(0, 0, 1),
        'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
        'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
    }
    if key in moves:
        new_dir = moves[key]
        # forbid 180-degree reversal
        if new_dir.x != -direction.x or new_dir.z != -direction.z:
            pending_direction = new_dir


move_timer = 0.0


def update():
    global move_timer
    if not alive:
        return
    move_timer += time.deltaTime
    if move_timer >= move_interval:
        move_timer = 0.0
        step_snake()


reset_game()
app.run()
