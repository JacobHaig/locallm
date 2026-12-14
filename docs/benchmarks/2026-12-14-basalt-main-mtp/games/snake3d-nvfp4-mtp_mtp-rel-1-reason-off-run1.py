from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.15
MOVE_DELAY_MIN = 0.05
SPEED_INCREMENT = 0.002

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=10, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    h = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
               position=(0, 0.01, pos), color=color.rgb(50, 160, 50))
    v = Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
               position=(pos, 0.01, 0), color=color.rgb(50, 160, 50))

wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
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

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=color.red,
              shader=lit_with_shadows_shader)

snake_segments = []
snake_direction = (0, 1)
next_direction = (0, 1)
move_timer = 0
move_delay = MOVE_DELAY_START
game_over = False
score = 0
game_entities = []


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.4, wz)


def spawn_food():
    occupied = set((s.x, s.y) for s in snake_segments)
    free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in occupied]
    if free:
        fx, fy = random.choice(free)
        food.position = grid_to_world(fx, fy)
        food.enabled = True
    else:
        food.enabled = False


def init_game():
    global snake_segments, snake_direction, next_direction, move_timer
    global move_delay, game_over, score, game_entities

    for e in game_entities:
        destroy(e)
    game_entities.clear()

    snake_segments = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    move_timer = 0
    move_delay = MOVE_DELAY_START
    game_over = False
    score = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        seg = Entity(
            model='cube',
            scale=(0.9, 0.8, 0.9),
            position=grid_to_world(start_x, start_y - i),
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
        seg.x = start_x
        seg.y = start_y - i
        snake_segments.append(seg)
        game_entities.append(seg)

    head = snake_segments[0]
    head.color = color.rgb(0, 255, 80)
    head.scale = (0.95, 0.95, 0.95)

    spawn_food()


def add_segment():
    tail = snake_segments[-1]
    seg = Entity(
        model='cube',
        scale=(0.9, 0.8, 0.9),
        position=tail.position,
        color=color.rgb(0, 180, 0),
        shader=lit_with_shadows_shader
    )
    seg.x = tail.x
    seg.y = tail.y
    snake_segments.append(seg)
    game_entities.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update(input):
    global move_timer, move_delay, snake_direction, next_direction
    global score, game_over

    if game_over:
        if held_keys['r']:
            init_game()
        return

    if held_keys['up'] or held_keys['w']:
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    if held_keys['down'] or held_keys['s']:
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    if held_keys['left'] or held_keys['a']:
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    if held_keys['right'] or held_keys['d']:
        if snake_direction != (-1, 0):
            next_direction = (1, 0)

    move_timer += time.dt
    if move_timer < move_delay:
        return
    move_timer = 0

    snake_direction = next_direction

    head = snake_segments[0]
    new_x = head.x + snake_direction[0]
    new_y = head.y + snake_direction[1]

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.x == new_x and seg.y == new_y:
            end_game()
            return

    add_segment()

    new_head = Entity(
        model='cube',
        scale=(0.95, 0.95, 0.95),
        position=grid_to_world(new_x, new_y),
        color=color.rgb(0, 255, 80),
        shader=lit_with_shadows_shader
    )
    new_head.x = new_x
    new_head.y = new_y
    game_entities.append(new_head)

    old_head = snake_segments.pop(0)
    old_head.color = color.rgb(0, 180, 0)
    old_head.scale = (0.9, 0.8, 0.9)
    snake_segments.insert(0, new_head)

    if new_x == food.x and new_y == food.y:
        score += 1
        score_text.text = f'Score: {score}'
        move_delay = max(MOVE_DELAY_MIN, move_delay - SPEED_INCREMENT)
        spawn_food()

    food.rotation_y += time.dt * 90
    food.y = 0.4 + 0.1 * abs(sin(time.time() * 3))


init_game()
app.run()
