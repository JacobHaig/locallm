from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=3, color=color.red, enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    origin='center', scale=1.8, color=color.yellow, enabled=False)

snake_segments = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
paused = False
move_timer = 0
current_speed = SPEED_START
grow_pending = 0


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(gx, start_z),
            color=color.rgb(0, 180, 0) if i == 0 else color.rgb(0, 140, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': seg, 'grid': (gx, start_z)})


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)
    occupied = set(seg['grid'] for seg in snake_segments)
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(pos[0], pos[1]),
        color=color.rgb(220, 40, 40),
        shader=lit_with_shadows_shader
    )
    food_entity.food_grid = pos


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global direction, next_direction, score, game_over, move_timer
    global current_speed, grow_pending
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START
    grow_pending = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    for seg in snake_segments:
        destroy(seg['entity'])
    if food_entity:
        destroy(food_entity)
        food_entity = None
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        restart_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global direction, next_direction, score, move_timer, current_speed, grow_pending

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    hx, hz = head['grid']
    dx, dz = direction
    nx = hx + dx
    nz = hz + dz

    # Wall collision
    if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
        end_game()
        return

    # Self collision
    for seg in snake_segments:
        if seg['grid'] == (nx, nz):
            end_game()
            return

    # Move snake
    old_positions = [(seg['entity'].x, seg['entity'].y, seg['entity'].z) for seg in snake_segments]
    new_grid_positions = [(nx, nz)] + [seg['grid'] for seg in snake_segments[:-1]]

    # Check food
    ate = False
    if food_entity and (nx, nz) == food_entity.food_grid:
        ate = True
        score += 1
        score_text.text = f'Score: {score}'
        grow_pending += 1
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)

    # Update snake entities
    for i, seg in enumerate(snake_segments):
        seg['grid'] = new_grid_positions[i]
        seg['entity'].position = grid_to_world(seg['grid'][0], seg['grid'][1])

    # Grow if needed
    if grow_pending > 0:
        grow_pending -= 1
        last = snake_segments[-1]
        lx, lz = last['grid']
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(lx, lz),
            color=color.rgb(0, 140, 0),
            shader=lit_with_shadows_shader
        )
        snake_segments.append({'entity': new_seg, 'grid': (lx, lz)})

    # Spawn new food
    if ate:
        spawn_food()

    # Animate food bobbing
    if food_entity:
        food_entity.y = 0.4 + 0.15 * sin(time.time() * 3)
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()

app.run()
