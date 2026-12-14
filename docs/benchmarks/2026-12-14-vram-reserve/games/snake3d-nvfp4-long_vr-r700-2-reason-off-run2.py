from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionLight()

DirectionLight(position=(10, 20, -10), rotation=(45, 45, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(50, 120, 50),
        parent=floor
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0, pos),
        color=color.rgb(50, 120, 50),
        parent=floor
    )

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                      color=color.red, enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.yellow)

snake_segments = []
snake_entities = []
food_entity = None
direction = (0, 1)
next_direction = (0, 1)
score = 0
game_over = False
move_timer = 0
current_speed = SPEED_START
occupied = set()


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.4, z)


def init_game():
    global snake_segments, snake_entities, food_entity, direction, next_direction
    global score, game_over, move_timer, current_speed, occupied

    for e in snake_entities:
        destroy(e)
    snake_segments = []
    snake_entities = []
    occupied = set()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = SPEED_START

    for i in range(3):
        seg = (start_x, start_z - i)
        snake_segments.append(seg)
        occupied.add(seg)
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(*seg),
            color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.enabled = False

    spawn_food()


def spawn_food():
    global food_entity
    if food_entity:
        destroy(food_entity)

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
        position=grid_to_world(*pos),
        color=color.rgb(255, 50, 50),
        shader=lit_with_shadows_shader
    )
    food_entity.position = (food_entity.position[0],
                            food_entity.position[1] + 0.1,
                            food_entity.position[2])


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def input(key):
    global direction, next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if direction != (0, 1):
            next_direction = (0, -1)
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

    head = snake_segments[-1]
    new_head = (head[0] + direction[0], head[1] + direction[1])

    # Check wall collision
    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or \
       new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail since it will move)
    if new_head in occupied and new_head != snake_segments[0]:
        end_game()
        return

    # Move snake
    occupied.discard(snake_segments[0])
    old_tail = snake_segments.pop(0)
    destroy(snake_entities.pop(0))

    snake_segments.append(new_head)
    occupied.add(new_head)

    # Check food
    ate = False
    if food_entity and new_head == (int((food_entity.position.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5),
                                     int((food_entity.position.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5)):
        ate = True

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(SPEED_MIN, SPEED_START - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_segments)}'

        # Grow: add new segment at old tail position
        grow_pos = old_tail
        snake_segments.append(grow_pos)
        occupied.add(grow_pos)

        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(*grow_pos),
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader
        )
        snake_entities.append(e)

        spawn_food()

    # Update positions
    for i, seg in enumerate(snake_segments):
        if i < len(snake_entities):
            snake_entities[i].position = grid_to_world(*seg)
            if i == len(snake_segments) - 1:
                snake_entities[i].color = color.rgb(0, 220, 50)
            else:
                snake_entities[i].color = color.rgb(0, 140 + i * 3, 0)


init_game()
app.run()
