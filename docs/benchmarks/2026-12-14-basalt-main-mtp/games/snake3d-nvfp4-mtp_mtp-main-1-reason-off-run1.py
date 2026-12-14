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
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity.model = Model()
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.02, GRID_SIZE * CELL_SIZE),
    y=0.01,
    color=color.rgb(40, 100, 40),
    wireframe=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 70, 40)

half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3, color=color.red,
                      origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin='center', enabled=False)

snake_body = []
snake_direction = (1, 0)
next_direction = (1, 0)
food_entity = None
food_position = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
snake_meshes = []
head_entity = None


def grid_to_world(gx, gy):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


def spawn_food():
    global food_entity, food_position
    occupied = set((s[0], s[1]) for s in snake_body)
    free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                  if (x, y) not in occupied]
    if not free_cells:
        end_game()
        return
    food_position = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    wx, wy, wz = grid_to_world(*food_position)
    food_entity = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
        position=(wx, 0.5, wz),
        color=color.red,
        texture='white_cube'
    )


def create_snake_segment(gx, gy, is_head=False):
    wx, wy, wz = grid_to_world(gx, gy)
    if is_head:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(wx, 0.5, wz),
            color=color.rgb(0, 200, 0),
            texture='white_cube'
        )
    else:
        ent = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            position=(wx, 0.5, wz),
            color=color.rgb(0, 150, 0),
            texture='white_cube'
        )
    return ent


def init_game():
    global snake_body, snake_direction, next_direction, score, game_over
    global move_timer, current_speed, head_entity, food_entity, food_position
    global snake_meshes

    snake_body = []
    snake_direction = (1, 0)
    next_direction = (1, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED

    for mesh in snake_meshes:
        destroy(mesh)
    snake_meshes = []

    if food_entity:
        destroy(food_entity)
        food_entity = None

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2

    for i in range(3):
        gx = start_x - i
        snake_body.append((gx, start_y))
        mesh = create_snake_segment(gx, start_y, is_head=(i == 0))
        snake_meshes.append(mesh)

    head_entity = snake_meshes[0]

    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    game_over_text.enabled = True
    restart_text.enabled = True


def update_snake_meshes():
    for i, (gx, gy) in enumerate(snake_body):
        wx, wy, wz = grid_to_world(gx, gy)
        snake_meshes[i].position = (wx, wy, wz)


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update():
    global move_timer, snake_direction, next_direction, score
    global current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head_x, head_y = snake_body[0]
    new_x = head_x + snake_direction[0]
    new_y = head_y + snake_direction[1]

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
        end_game()
        return

    # Check self collision (exclude tail since it will move)
    new_head = (new_x, new_y)
    if new_head in snake_body[:-1]:
        end_game()
        return

    # Insert new head
    snake_body.insert(0, new_head)

    # Check food
    ate = False
    if new_head == food_position:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        spawn_food()
        ate = True

    if not ate:
        snake_body.pop()

    # Update meshes
    # Remove old meshes if needed
    while len(snake_meshes) < len(snake_body):
        gx, gy = snake_body[len(snake_meshes)]
        mesh = create_snake_segment(gx, gy)
        snake_meshes.append(mesh)

    # Remove extra meshes if snake shrank (shouldn't happen but safety)
    while len(snake_meshes) > len(snake_body):
        destroy(snake_meshes.pop())

    # Update positions and colors
    for i, (gx, gy) in enumerate(snake_body):
        wx, wy, wz = grid_to_world(gx, gy)
        snake_meshes[i].position = (wx, wy, wz)
        if i == 0:
            snake_meshes[i].color = color.rgb(0, 220, 0)
            snake_meshes[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
        else:
            shade = max(80, 180 - i * 3)
            snake_meshes[i].color = color.rgb(0, shade, 0)
            snake_meshes[i].scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    # Rotate food for visual flair
    if food_entity:
        food_entity.rotation_y += 90


init_game()
app.run()
