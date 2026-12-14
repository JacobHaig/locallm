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
DirectionalLight(y=20, shadows=True, rotation=(55, 30, 0))
AmbientLight(color=color.rgb(80, 80, 100), intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )
    v = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False)

snake_segments = []
snake_entities = []
food_entity = None
direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (wx, 0.3, wz)


def create_snake():
    global snake_segments, snake_entities, occupied
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
    occupied = set(snake_segments)
    snake_entities = []
    for i, seg in enumerate(snake_segments):
        pos = grid_to_world(*seg)
        if i == 0:
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
                       position=pos, color=color.rgb(0, 200, 0), shader=lit_with_shadows_shader)
        else:
            shade = max(80, 200 - i * 5)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.55, CELL_SIZE * 0.85),
                       position=pos, color=color.rgb(0, shade, 0), shader=lit_with_shadows_shader)
        snake_entities.append(e)


def spawn_food():
    global food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    world_pos = grid_to_world(*pos)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                         position=(world_pos[0], 0.35, world_pos[2]),
                         color=color.rgb(255, 50, 50), shader=lit_with_shadows_shader)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global direction, next_direction, score, game_over, move_timer, current_speed
    global food_entity, game_over_text, restart_text
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    if food_entity:
        destroy(food_entity)
        food_entity = None
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction
    if game_over:
        if key == 'r':
            restart()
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


def update(input):
    global direction, next_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    direction = next_direction

    head = snake_segments[0]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail if not growing)
    ate = new_head == (food_entity.x // CELL_SIZE + GRID_SIZE // 2 - 0.5, food_entity.z // CELL_SIZE + GRID_SIZE // 2 - 0.5) if food_entity else False

    # Recalculate food grid position properly
    food_grid = None
    if food_entity:
        fx = int(round((food_entity.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5))
        fz = int(round((food_entity.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5))
        food_grid = (fx, fz)

    ate = food_grid == new_head

    if not ate and new_head in occupied:
        # Check if it's the tail (which will move)
        if new_head != snake_segments[-1]:
            end_game()
            return

    # Move snake
    old_tail = snake_segments[-1]
    snake_segments.insert(0, new_head)
    occupied.add(new_head)

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        # Add new segment entity
        pos = grid_to_world(*new_head)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.55, CELL_SIZE * 0.85),
                   position=pos, color=color.rgb(0, 180, 0), shader=lit_with_shadows_shader)
        snake_entities.insert(0, e)
    else:
        occupied.discard(old_tail)
        snake_segments.pop()
        if snake_entities:
            destroy(snake_entities.pop())

    # Update positions
    for i, seg in enumerate(snake_segments):
        pos = grid_to_world(*seg)
        if i == 0:
            snake_entities[i].position = pos
            snake_entities[i].color = color.rgb(0, 220, 0)
        else:
            snake_entities[i].position = pos
            shade = max(60, 200 - i * 4)
            snake_entities[i].color = color.rgb(0, shade, 0)

    # Animate food
    if food_entity:
        food_entity.y = 0.35 + 0.1 * abs(sin(time.real_time * 3))
        food_entity.rotation_y += 90 * time.dt


create_snake()
spawn_food()
app.run()
