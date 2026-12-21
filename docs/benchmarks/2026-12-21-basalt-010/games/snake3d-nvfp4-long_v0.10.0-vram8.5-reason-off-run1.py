from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_mat = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_mat)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=grid_line_mat)

wall_color = color.from_hex('#8B4513')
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
                  origin=(-0.5, 0.5), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, font='Consolas', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.yellow, font='Consolas')

snake_color = color.from_hex('#00cc44')
head_color = color.from_hex('#00ff55')
food_color = color.from_hex('#ff3333')

snake_body = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
game_started = False
start_text = Text(text='Press any arrow key or WASD to start',
                  position=(0, 0.1), origin='center', scale=2,
                  color=color.white, font='Consolas')


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.35, wz)


def spawn_food():
    global food_entity, food_pos
    occupied = set((s[0], s[1]) for s in snake_body)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        end_game()
        return
    food_pos = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        position=grid_to_world(*food_pos),
        color=food_color,
        shader=lit_with_shadows_shader
    )
    food_entity.y = 0.35 + CELL_SIZE * 0.35


def init_game():
    global snake_body, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, game_started
    global food_entity, food_pos, start_text

    for e in snake_body:
        destroy(e)
    snake_body = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    game_started = False

    start_cx = GRID_SIZE // 2
    start_cy = GRID_SIZE // 2
    for i in range(3):
        gx = start_cx
        gy = start_cy - i
        seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
            position=grid_to_world(gx, gy),
            color=head_color if i == 2 else snake_color,
            shader=lit_with_shadows_shader
        )
        seg.y = 0.35
        snake_body.append((gx, gy))

    if food_entity:
        destroy(food_entity)
        food_entity = None
    food_pos = None

    score_text.text = 'Score: 0'
    speed_text.text = ''
    game_over_text.text = ''
    game_over_text.enabled = False
    start_text.enabled = True

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER\nPress R to restart'
    game_over_text.enabled = True


def update(dt):
    global move_timer, current_speed, score, game_over, game_started
    global snake_direction, next_direction, snake_body, food_pos

    if game_over:
        return

    if not game_started:
        return

    move_timer += dt
    if move_timer < current_speed:
        return

    move_timer = 0

    snake_direction = next_direction
    head_x, head_y = snake_body[-1]
    dx, dy = snake_direction
    new_x = head_x + dx
    new_y = head_y + dy

    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    if (new_x, new_y) in snake_body:
        end_game()
        return

    snake_body.append((new_x, new_y))

    ate = False
    if food_pos and (new_x, new_y) == food_pos:
        score += 1
        ate = True
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        speed_text.text = f'Speed: {len(snake_body)}'
        spawn_food()

    if not ate:
        old = snake_body.pop(0)
        if snake_body:
            old_entity = None
            for e in scene.entities:
                if e.model == 'cube' and e.scale[0] < 1.0 and e not in snake_body:
                    pass
            # Find and destroy the oldest segment entity
            # We track entities by position match
            for e in scene.entities:
                if hasattr(e, 'model') and e.model == 'cube':
                    ep = e.position
                    ewx = (ep.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5
                    ewy = (ep.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5
                    egx = int(round(ewx))
                    egy = int(round(ewy))
                    if (egx, egy) == old and e not in snake_body:
                        # Check it's not a wall or floor
                        if e.scale[0] < 1.0 and e.scale[0] > 0.5:
                            old_entity = e
                            break
            if old_entity:
                destroy(old_entity)

    # Update all segment visuals
    for i, e in enumerate(scene.entities):
        if hasattr(e, 'model') and e.model == 'cube' and e.scale[0] < 1.0 and e.scale[0] > 0.5:
            ep = e.position
            ewx = (ep.x / CELL_SIZE) + GRID_SIZE / 2 - 0.5
            ewy = (ep.z / CELL_SIZE) + GRID_SIZE / 2 - 0.5
            egx = int(round(ewx))
            egy = int(round(ewy))
            if (egx, egy) in snake_body:
                idx = snake_body.index((egx, egy))
                if idx == len(snake_body) - 1:
                    e.color = head_color
                    e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.75, CELL_SIZE * 0.9)
                else:
                    e.color = snake_color
                    e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85)


def input(key):
    global next_direction, game_over, game_started

    if game_over:
        if key == 'r':
            init_game()
        return

    if not game_started:
        if key in ('up arrow', 'w'):
            next_direction = (0, 1)
            game_started = True
            start_text.enabled = False
            return
        elif key in ('down arrow', 's'):
            next_direction = (0, -1)
            game_started = True
            start_text.enabled = False
            return
        elif key in ('left arrow', 'a'):
            next_direction = (-1, 0)
            game_started = True
            start_text.enabled = False
            return
        elif key in ('right arrow', 'd'):
            next_direction = (1, 0)
            game_started = True
            start_text.enabled = False
            return
        return

    if key == 'up arrow' or key == 'w':
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key == 'down arrow' or key == 's':
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key == 'left arrow' or key == 'a':
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key == 'right arrow' or key == 'd':
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


init_game()
app.run()
