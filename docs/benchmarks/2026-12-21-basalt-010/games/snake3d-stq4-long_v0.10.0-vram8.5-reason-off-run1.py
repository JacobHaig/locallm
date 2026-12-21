from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Vec3

snake_segments = []
snake_direction = Direction(1, 0, 0)
next_direction = Direction(1, 0, 0)
food_entity = None
food_pos = None
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
occupied = set()

ground = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
                position=(GRID_SIZE // 2 - 0.5, -0.5, GRID_SIZE // 2 - 0.5),
                color=color.from_hex('#2d5a27'), texture='white_cube',
                texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = []
for i in range(GRID_SIZE + 1):
    h = Entity(model='plane', scale=(GRID_SIZE + 1, 1, 0.02),
               position=(GRID_SIZE // 2 - 0.5, 0.01, i - 0.5),
               color=color.from_hex('#3a7a33'))
    v = Entity(model='plane', scale=(0.02, 1, GRID_SIZE + 1),
               position=(i - 0.5, 0.01, GRID_SIZE // 2 - 0.5),
               color=color.from_hex('#3a7a33'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
wall_thickness = 0.3

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(GRID_SIZE // 2 - 0.5, wall_height / 2, -1),
                     color=wall_color))
walls.append(Entity(model='cube', scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                     position=(GRID_SIZE // 2 - 0.5, wall_height / 2, GRID_SIZE),
                     color=wall_color))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness * 2),
                     position=(-1, wall_height / 2, GRID_SIZE // 2 - 0.5),
                     color=wall_color))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness * 2),
                     position=(GRID_SIZE, wall_height / 2, GRID_SIZE // 2 - 0.5),
                     color=wall_color))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=3, color=color.red)
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=1.5, color=color.yellow)

snake_head_material = color.from_hex('#00cc00')
snake_body_material = color.from_hex('#009900')


def create_snake_segment(pos, is_head=False):
    seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                 position=(pos[0], 0.45, pos[1]),
                 color=snake_head_material if is_head else snake_body_material)
    return seg


def spawn_food():
    global food_entity, food_pos
    free_cells = []
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x, z) not in occupied:
                free_cells.append((x, z))
    if not free_cells:
        end_game()
        return
    food_pos = random.choice(free_cells)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                         position=(food_pos[0], 0.45, food_pos[1]),
                         color=color.red)


def init_game():
    global snake_segments, snake_direction, next_direction, score
    global game_over, move_timer, current_speed, occupied
    global food_entity, food_pos

    for seg in snake_segments:
        destroy(seg)
    if food_entity:
        destroy(food_entity)

    snake_segments = []
    snake_direction = Direction(1, 0, 0)
    next_direction = Direction(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    occupied = set()

    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2

    for i in range(3):
        pos = (start_x - i, start_z)
        occupied.add(pos)
        seg = create_snake_segment(pos, is_head=(i == 0))
        snake_segments.append(seg)

    score_text.text = 'Score: 0'
    game_over_text.text = ''
    restart_text.text = ''

    spawn_food()


def end_game():
    global game_over
    game_over = True
    game_over_text.text = 'GAME OVER'
    restart_text.text = 'Press R to restart'


def input(key):
    global next_direction, game_over

    if key == 'r':
        init_game()
        return

    if game_over:
        return

    if key in ('up arrow', 'w'):
        if next_direction != Direction(-1, 0, 0):
            next_direction = Direction(0, 0, 1)
    elif key in ('down arrow', 's'):
        if next_direction != Direction(0, 0, 1):
            next_direction = Direction(-1, 0, 0)
    elif key in ('left arrow', 'a'):
        if next_direction != Direction(1, 0, 0):
            next_direction = Direction(0, 0, -1)
    elif key in ('right arrow', 'd'):
        if next_direction != Direction(0, 0, -1):
            next_direction = Direction(0, 0, 1)


def update():
    global move_timer, snake_direction, score, current_speed, game_over

    if game_over:
        return

    move_timer += time.dt
    if move_timer < current_speed:
        return

    move_timer = 0
    snake_direction = next_direction

    head = snake_segments[0]
    new_x = int(head.x) + int(snake_direction.x)
    new_z = int(head.z) + int(snake_direction.z)

    # Check wall collision
    if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
        end_game()
        return

    # Check self collision
    if (new_x, new_z) in occupied:
        end_game()
        return

    # Move snake
    occupied.discard((int(head.x), int(head.z)))

    # Check food
    ate = (new_x == food_pos[0] and new_z == food_pos[1])

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        # Don't remove tail (grow)
        occupied.add((int(head.x), int(head.z)))
        new_seg = create_snake_segment((new_x, new_z), is_head=False)
        snake_segments.append(new_seg)
        spawn_food()
    else:
        # Remove tail
        tail = snake_segments.pop()
        destroy(tail)
        occupied.discard((int(tail.x), int(tail.z)))

    # Update head position
    head.x = new_x
    head.z = new_z
    occupied.add((new_x, new_z))

    # Animate food bobbing
    if food_entity:
        food_entity.y = 0.45 + 0.1 * abs(sin(time.time() * 3))
        food_entity.rotation_y += 90 * time.dt


init_game()
app.run()
