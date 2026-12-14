from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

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
game_over_text = Text(text='', position=(0, 0), scale=2,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.0,
                  color=color.yellow, origin=(-0.5, 0.5))

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
move_timer = 0
move_interval = INITIAL_SPEED
game_active = True
score = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


def create_snake_segment(gx, gz, is_head=False):
    wx, wz = grid_to_world(gx, gz)
    if is_head:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
    else:
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=(wx, CELL_SIZE * 0.3, wz),
            color=color.from_hex('#009933'),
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
    wx, wz = grid_to_world(food_pos[0], food_pos[1])
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=(wx, CELL_SIZE * 0.35, wz),
        color=color.red,
        shader=lit_with_shadows_shader
    )


def init_game():
    global snake_segments, snake_direction, next_direction, move_timer
    global move_interval, game_active, score, food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food_entity:
        destroy(food_entity)
        food_entity = None

    snake_direction = (0, 1)
    next_direction = (0, 1)
    move_timer = 0
    move_interval = INITIAL_SPEED
    game_active = True
    score = 0

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gz = start_z - i
        snake_segments.append((start_x, gz))

    for idx, (gx, gz) in enumerate(snake_segments):
        create_snake_segment(gx, gz, is_head=(idx == 0))

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def end_game():
    global game_active
    game_active = False
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update_direction(new_dir):
    global next_direction
    opposite = (-snake_direction[0], -snake_direction[1])
    if new_dir != opposite:
        next_direction = new_dir


def input(key):
    if key in ('up arrow', 'w'):
        update_direction((0, 1))
    elif key in ('down arrow', 's'):
        update_direction((0, -1))
    elif key in ('left arrow', 'a'):
        update_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        update_direction((1, 0))
    elif key == 'r':
        init_game()


def game_step():
    global snake_segments, snake_direction, next_direction, score, move_interval

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    new_x = head_x + snake_direction[0]
    new_z = head_z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1/move_interval:.1f} steps/s'

    if not ate:
        removed = snake_segments.pop()
        rx, rz = grid_to_world(removed[0], removed[1])
        for seg in snake_segments[1:]:
            pass
        # Find and destroy the last segment entity
        if len(snake_segments) < len(snake_segments):
            pass

    # Rebuild visuals
    for seg in snake_segments:
        destroy(seg.entity) if hasattr(seg, 'entity') else None

    # Simpler approach: destroy all and recreate
    for e in scene.entities:
        if e not in [floor, score_text, game_over_text, speed_text, food_entity] + walls:
            if e.model == 'cube' and e.scale[0] < CELL_SIZE and e not in walls:
                if e.scale[0] != 0.02 and e.scale[2] != 0.02:
                    pass

    # Cleanest approach: track entities separately
    pass


# Let me redo this with a cleaner entity tracking approach
snake_entities = []


def rebuild_snake_visuals():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for idx, (gx, gz) in enumerate(snake_segments):
        seg = create_snake_segment(gx, gz, is_head=(idx == 0))
        snake_entities.append(seg)


def game_step_v2():
    global snake_segments, snake_direction, next_direction, score, move_interval

    snake_direction = next_direction
    head_x, head_z = snake_segments[0]
    new_x = head_x + snake_direction[0]
    new_z = head_z + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_z) in snake_segments:
        end_game()
        return

    snake_segments.insert(0, (new_x, new_z))

    ate = False
    if (new_x, new_z) == food_pos:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        move_interval = max(MIN_SPEED, INITIAL_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {1/move_interval:.1f} steps/s'

    if not ate:
        snake_segments.pop()

    rebuild_snake_visuals()

    if ate:
        spawn_food()


def update():
    global move_timer
    if not game_active:
        return

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        game_step_v2()

    # Animate food
    if food_entity:
        food_entity.rotation_y += time.dt * 90
        food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.2


init_game()
app.run()
