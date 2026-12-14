from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

Entity.model = 'cube'
Entity.shader = lit_with_shadows_shader
Entity.default_scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 0.5, GRID_SIZE * CELL_SIZE),
    color=color.color(120, 40, 0.35),
    shader=lit_with_shadows_shader
)

wall_color = color.rgb(80, 80, 80)
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos_x = -half + i * CELL_SIZE
    Entity(model='cube', position=(pos_x, wall_height / 2 - 0.5, -half),
           scale=(CELL_SIZE, wall_height, 0.3), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(pos_x, wall_height / 2 - 0.5, half),
           scale=(CELL_SIZE, wall_height, 0.3), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(-half, wall_height / 2 - 0.5, pos_x),
           scale=(0.3, wall_height, CELL_SIZE), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(half, wall_height / 2 - 0.5, pos_x),
           scale=(0.3, wall_height, CELL_SIZE), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      enabled=False, font='VeraMono.ttf')
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False, font='VeraMono.ttf')

snake_segments = []
food_entity = None
snake_direction = (1, 0)
next_direction = (1, 0)
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
move_interval = 1.0 / current_speed


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.0, wz)


def spawn_food():
    global food_entity
    occupied = set((s[0], s[1]) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        position=grid_to_world(fx, fz),
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.4
    food_entity.rotation_y = 45


def create_snake():
    global snake_segments, snake_direction, next_direction, score, game_over, current_speed, move_interval
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    current_speed = INITIAL_SPEED
    move_interval = 1.0 / current_speed
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        gx = start_x - i
        seg = Entity(
            model='cube',
            position=grid_to_world(gx, start_z),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.green if i == 0 else color.color(120, 60, 0.5),
            shader=lit_with_shadows_shader
        )
        seg.y = 0.45
        snake_segments.append((gx, start_z))

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update():
    global move_timer, snake_direction, next_direction, score, game_over, current_speed, move_interval

    if game_over:
        if held_keys['r']:
            create_snake()
        return

    if held_keys['up arrow'] or held_keys['w']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['down arrow'] or held_keys['s']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['left arrow'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right arrow'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0.0
        snake_direction = next_direction

        head_x, head_z = snake_segments[-1]
        new_x = head_x + snake_direction[0]
        new_z = head_z + snake_direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            end_game()
            return

        if (new_x, new_z) in snake_segments:
            end_game()
            return

        snake_segments.append((new_x, new_z))

        fx, fz = snake_segments[0]
        if food_entity and new_x == fx and new_z == fz:
            score += 1
            score_text.text = f'Score: {score}'
            spawn_food()
            current_speed = min(MAX_SPEED, current_speed + SPEED_INCREMENT)
            move_interval = 1.0 / current_speed
        else:
            old_seg = snake_segments.pop(0)
            destroy(snake_segments[0])
            snake_segments.pop(0)
            if len(snake_segments) > 0:
                old = Entity(
                    model='cube',
                    position=grid_to_world(old_seg[0], old_seg[1]),
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    color=color.color(120, 60, 0.5),
                    shader=lit_with_shadows_shader
                )
                old.y = 0.45
                snake_segments.insert(0, old)

        for i, seg_pos in enumerate(snake_segments):
            if isinstance(seg_pos, tuple):
                continue
            seg_pos.position = grid_to_world(snake_segments[i][0], snake_segments[i][1])

        if len(snake_segments) > 0 and isinstance(snake_segments[-1], Entity):
            snake_segments[-1].color = color.green
        if len(snake_segments) > 1 and isinstance(snake_segments[-2], Entity):
            snake_segments[-2].color = color.color(120, 60, 0.5)

    if food_entity:
        food_entity.rotation_y += 90 * time.dt
        food_entity.y = 0.4 + 0.1 * sin(time.time() * 3)


class SnakeGame:
    def __init__(self):
        pass


snake_segments = []
create_snake()

app.run()
