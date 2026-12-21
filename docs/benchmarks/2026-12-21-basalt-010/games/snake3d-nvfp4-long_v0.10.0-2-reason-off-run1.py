from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
half = GRID_SIZE * CELL_SIZE / 2
wall_h = 0.5
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(0, wall_h / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
           position=(0, wall_h / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_h / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  scale=1.0, color=color.orange, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.35),
                    scale=1.2, color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
speed_level = 1


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def create_snake_segment(gx, gz, is_head=False):
    col = color.from_hex('#00cc44') if is_head else color.from_hex('#009933')
    seg = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
        position=grid_to_world(gx, gz),
        color=col,
        shader=lit_with_shadows_shader
    )
    return seg


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, speed_level
    global food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    speed_level = 1

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gz = start_z - i
        snake_segments.append((gx, gz))

    for i, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(i == 0))

    spawn_food()
    score_text.text = 'Score: 0'
    speed_text.text = 'Speed: 1'
    game_over_text.enabled = False
    restart_text.enabled = False


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def input(key):
    global snake_direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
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
    global move_timer, snake_direction, next_direction
    global snake_segments, score, current_speed, speed_level, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_z = snake_segments[0]
    dx, dz = snake_direction
    new_x = head_x + dx
    new_z = head_z + dz

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if ate:
        score += 10
        score_text.text = f'Score: {score}'
        speed_level = score // 50 + 1
        speed_text.text = f'Speed: {speed_level}'
        current_speed = max(MIN_SPEED, BASE_SPEED - (speed_level - 1) * SPEED_INCREMENT)
        spawn_food()
    else:
        snake_segments.pop()

    for i, seg in enumerate(snake_segments):
        seg_entity = None
        if i < len(snake_segments):
            pass

    rebuild_snake_visuals()


def rebuild_snake_visuals():
    for seg in snake_segments:
        pass

    existing = [e for e in scene.entities if e.name.startswith('snake_seg')]
    for e in existing:
        destroy(e)

    for i, (gx, gz) in enumerate(snake_segments):
        if i == 0:
            col = color.from_hex('#00ff55')
            scl = CELL_SIZE * 0.95
        else:
            t = i / max(len(snake_segments) - 1, 1)
            r = int(0 + t * 0)
            g = int(200 - t * 100)
            b = int(50 - t * 30)
            col = color.rgb(r, max(g, 50), max(b, 20))
            scl = CELL_SIZE * (0.85 - t * 0.15)

        e = Entity(
            name=f'snake_seg_{i}',
            model='cube',
            scale=(scl, CELL_SIZE * 0.6, scl),
            position=grid_to_world(gx, gz),
            color=col,
            shader=lit_with_shadows_shader
        )


init_game()
app.run()
