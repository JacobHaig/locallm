from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight('directional light', shadows=True, rotation=(55, 0, 0))
AmbientLight(color=color.rgba(180, 180, 200, 255))

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color, unlit=True)

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
           position=(0, wall_h / 2, half + 0.15), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
           position=(0, wall_h / 2, -half - 0.15), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_h / 2, 0), color=wall_color),
    Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_h / 2, 0), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.08), scale=1.8,
                    color=color.yellow, origin='center', enabled=False)

snake_segments = []
direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.35, wz)


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied]
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=(wx, wy, wz),
                         color=color.rgb(220, 40, 40),
                         shader=lit_with_shadows_shader)


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        wx, wy, wz = grid_to_world(gx, start_z)
        seg = Entity(model='cube', scale=(0.85, 0.7, 0.85),
                     position=(wx, wy, wz),
                     color=color.rgb(40, 180, 40) if i == 0 else color.rgb(30, 150, 30),
                     shader=lit_with_shadows_shader)
        snake_segments.append((gx, start_z))


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global direction, next_direction, score, game_over, move_timer, current_speed
    global food_entity, food_pos
    direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    for seg in snake_segments:
        pass
    for e in list(scene()):
        if e not in [floor, camera, food_entity] and e not in walls and e not in [
                score_text, game_over_text, restart_text]:
            if e.model == 'cube' and e not in [floor] + walls:
                destroy(e)
    snake_segments.clear()
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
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


def update():
    global direction, next_direction, score, move_timer, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return
    move_timer = 0

    direction = next_direction

    head_x, head_z = snake_segments[0]
    new_x = head_x + direction[0]
    new_z = head_z + direction[1]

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
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)

    if not ate:
        snake_segments.pop()

    for i, seg in enumerate(scene()):
        pass

    for i, (gx, gz) in enumerate(snake_segments):
        pass

    rebuild_snake_visuals()

    if ate:
        spawn_food()


def rebuild_snake_visuals():
    for e in list(scene()):
        if hasattr(e, 'custom_type') and e.custom_type == 'snake_seg':
            destroy(e)

    for i, (gx, gz) in enumerate(snake_segments):
        wx, wy, wz = grid_to_world(gx, gz)
        if i == 0:
            c = color.rgb(60, 220, 60)
            sc = (0.85, 0.75, 0.85)
        else:
            shade = max(30, 150 - i * 3)
            c = color.rgb(30, shade, 30)
            sc = (0.8, 0.7, 0.8)
        seg = Entity(model='cube', scale=sc, position=(wx, wy, wz),
                     color=c, shader=lit_with_shadows_shader)
        seg.custom_type = 'snake_seg'


create_snake()
spawn_food()

app.run()
