from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                     y=wall_height / 2, z=half + 0.1, color=wall_color))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
                     y=wall_height / 2, z=-half - 0.1, color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                     y=wall_height / 2, x=half + 0.1, color=wall_color))
walls.append(Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
                     y=wall_height / 2, x=-half - 0.1, color=wall_color))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
                             y=0.0, x=pos, color=color.from_hex('#1a3a1a')))
    grid_lines.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
                             y=0.0, z=pos, color=color.from_hex('#1a3a1a')))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center', scale=3,
                      color=color.red, enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(0, 0),
                  scale=1.5, color=color.yellow)

snake_body = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_position = (0, 0)
score = 0
game_over = False
current_speed = SPEED_START
move_timer = 0.0
paused = False


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    wx, wz = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, CELL_SIZE * 0.4, wz),
        color=color.red,
        texture='white_cube'
    )


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        position=(wx, CELL_SIZE * 0.45, wz),
        color=color.lime if is_head else color.green,
        texture='white_cube'
    )
    return seg


def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global current_speed, move_timer, food_entity, food_position

    for seg in snake_body:
        destroy(seg)
    snake_body = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    current_speed = SPEED_START
    move_timer = 0.0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_body.append((gx, gz))
        create_snake_segment(gx, gz, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    speed_text.text = ''


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_snake():
    global snake_body, snake_direction, next_direction, score, game_over
    global current_speed, food_position

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    if (new_x, new_z) == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1.0/current_speed:.1f} steps/s'
        spawn_food()
    else:
        removed = snake_body.pop()
        destroy(snake_body[-1] if len(snake_body) > 0 else None)
        # Remove the visual entity for the removed segment
        # We need to track entities separately
        pass

    # Rebuild visuals
    rebuild_snake_visuals()


def rebuild_snake_visuals():
    for seg in snake_body:
        if hasattr(seg, 'entity'):
            pass
    # Simpler approach: destroy all and recreate
    for e in list(scene()):
        if e.name.startswith('snake_seg'):
            destroy(e)

    for i, (gx, gz) in enumerate(snake_body):
        wx, wz = grid_to_world(gx, gz)
        if i == 0:
            col = color.lime
            scale = CELL_SIZE * 0.9
        else:
            t = i / max(len(snake_body) - 1, 1)
            col = color.lerp(color.green, color.dark_green, t)
            scale = CELL_SIZE * (0.85 - 0.2 * t)
        Entity(
            name=f'snake_seg_{i}',
            model='cube',
            scale=(scale, scale, scale),
            position=(wx, scale / 2 + 0.05, wz),
            color=col,
            texture='white_cube'
        )


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            init_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input):
    global move_timer, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer = 0.0
        update_snake()


# Override update_snake to use the rebuild approach cleanly
def update_snake():
    global snake_body, snake_direction, next_direction, score, game_over
    global current_speed, food_position

    snake_direction = next_direction

    head_x, head_z = snake_body[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_body:
        end_game()
        return

    snake_body.insert(0, (new_x, new_z))

    if (new_x, new_z) == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1.0/current_speed:.1f} steps/s'
        spawn_food()
    else:
        snake_body.pop()

    rebuild_snake_visuals()


init_game()
app.run()
