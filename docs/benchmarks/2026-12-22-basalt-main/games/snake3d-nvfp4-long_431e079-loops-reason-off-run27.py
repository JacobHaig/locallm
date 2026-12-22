from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.6
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
snake_direction = Direction.right
next_direction = Direction.right
food = None
score = 0
game_over = False
move_timer = 0
current_speed = INITIAL_SPEED


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(x, 0.4, z)


def spawn_food():
    global food
    occupied = set((s.x, s.z) for s in snake_segments)
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in occupied]
    if not free_cells:
        end_game()
        return
    fx, fz = random.choice(free_cells)
    if food:
        destroy(food)
    food = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=grid_to_world(fx, fz),
        color=color.red,
        shader=lit_with_shadows_shader
    )
    food.grid_x = fx
    food.grid_z = fz


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(start_x - i, start_z),
            color=color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        seg.grid_x = start_x - i
        seg.grid_z = start_z
        snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart_game():
    global snake_segments, snake_direction, next_direction, food, score
    global game_over, move_timer, current_speed

    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    if food:
        destroy(food)
        food = None

    snake_direction = Direction.right
    next_direction = Direction.right
    score = 0
    game_over = False
    move_timer = 0
    current_speed = INITIAL_SPEED

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    create_snake()
    spawn_food()


def input(key):
    global snake_direction, next_direction, game_over

    if game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != Direction.down:
            next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if snake_direction != Direction.up:
            next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if snake_direction != Direction.right:
            next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if snake_direction != Direction.left:
            next_direction = Direction.right


def update(input):
    global snake_direction, next_direction, score, game_over, move_timer, current_speed

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]
    new_x = head.grid_x + snake_direction.x
    new_z = head.grid_z + snake_direction.z

    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_x and seg.grid_z == new_z:
            end_game()
            return

    ate_food = (food and new_x == food.grid_x and new_z == food.grid_z)

    for i in range(len(snake_segments) - 1, 0, -1):
        snake_segments[i].grid_x = snake_segments[i - 1].grid_x
        snake_segments[i].grid_z = snake_segments[i - 1].grid_z
        snake_segments[i].position = grid_to_world(snake_segments[i].grid_x,
                                                    snake_segments[i].grid_z)

    head.grid_x = new_x
    head.grid_z = new_z
    head.position = grid_to_world(new_x, new_z)

    if ate_food:
        score += 1
        score_text.text = f'Score: {score}'

        tail = snake_segments[-1]
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=grid_to_world(tail.grid_x, tail.grid_z),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        new_seg.grid_x = tail.grid_x
        new_seg.grid_z = tail.grid_z
        snake_segments.append(new_seg)

        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        spawn_food()


create_snake()
spawn_food()

app.run()
