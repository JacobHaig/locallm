from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

sky.color = color.rgb(30, 30, 50)

Entity.model = Model
Entity.shader = lit_with_shadows_shader

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), color=color.rgb(34, 85, 34),
               texture_scale=(GRID_SIZE, GRID_SIZE))

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, half + 0.15), color=wall_color, collider='box')
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
       position=(0, wall_h / 2, -half - 0.15), color=wall_color, collider='box')
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_h / 2, 0), color=wall_color, collider='box')
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_h / 2, 0), color=wall_color, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

snake_segments = []
food_entity = None
direction = Vec3(1, 0, 0)
next_direction = Vec3(1, 0, 0)
score = 0
game_over = False
move_timer = 0
current_speed = BASE_SPEED
grow_pending = 0


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return Vec3(wx, CELL_SIZE / 2, wz)


def spawn_food():
    global food_entity
    occupied = set((s.x, s.z) for s in snake_segments)
    free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
    if not free:
        end_game()
        return
    fx, fz = random.choice(free)
    if food_entity:
        destroy(food_entity)
    food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8,) * 3,
                         position=grid_to_world(fx, fz),
                         color=color.rgb(220, 40, 40))
    food_entity.y = CELL_SIZE / 2 + 0.1


def create_snake():
    global snake_segments
    start_x = GRID_SIZE // 2
    start_z = GRID_SIZE // 2
    snake_segments = []
    for i in range(3):
        gx = start_x - i
        seg = Entity(model='cube', scale=(CELL_SIZE * 0.9,) * 3,
                     position=grid_to_world(gx, start_z),
                     color=color.rgb(40, 180, 40))
        snake_segments.append(seg)


def end_game():
    global game_over
    game_over = True
    game_over_text.text = f'GAME OVER\nScore: {score}'
    game_over_text.enabled = True
    restart_text.enabled = True


def restart():
    global snake_segments, direction, next_direction, score, game_over
    global move_timer, current_speed, grow_pending, food_entity
    if food_entity:
        destroy(food_entity)
        food_entity = None
    for seg in snake_segments:
        destroy(seg)
    snake_segments = []
    direction = Vec3(1, 0, 0)
    next_direction = Vec3(1, 0, 0)
    score = 0
    game_over = False
    move_timer = 0
    current_speed = BASE_SPEED
    grow_pending = 0
    score_text.text = 'Score: 0'
    game_over_text.enabled = False
    restart_text.enabled = False
    create_snake()
    spawn_food()


def input(key):
    global direction, next_direction, game_over
    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if direction != Vec3(0, 0, -1):
            next_direction = Vec3(0, 0, -1)
    elif key in ('down arrow', 's'):
        if direction != Vec3(0, 0, 1):
            next_direction = Vec3(0, 0, 1)
    elif key in ('left arrow', 'a'):
        if direction != Vec3(1, 0, 0):
            next_direction = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if direction != Vec3(-1, 0, 0):
            next_direction = Vec3(1, 0, 0)


def move_snake():
    global direction, next_direction, score, game_over, current_speed, grow_pending

    direction = next_direction

    head = snake_segments[0]
    new_gx = head.grid_x + int(direction.x)
    new_gz = head.grid_z + int(direction.z)

    if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
        end_game()
        return

    for seg in snake_segments:
        if seg.grid_x == new_gx and seg.grid_z == new_gz:
            end_game()
            return

    new_pos = grid_to_world(new_gx, new_gz)

    ate = False
    if food_entity:
        fx = int((food_entity.position.x / CELL_SIZE) + GRID_SIZE // 2 - 0.5)
        fz = int((food_entity.position.z / CELL_SIZE) + GRID_SIZE // 2 - 0.5)
        if new_gx == fx and new_gz == fz:
            ate = True

    for i in range(len(snake_segments) - 1, 0, -1):
        prev = snake_segments[i - 1]
        snake_segments[i].position = prev.position
        snake_segments[i].grid_x = prev.grid_x
        snake_segments[i].grid_z = prev.grid_z

    head.position = new_pos
    head.grid_x = new_gx
    head.grid_z = new_gz

    if ate:
        score += 1
        score_text.text = f'Score: {score}'
        current_speed = max(MIN_SPEED, BASE_SPEED - score * SPEED_INCREMENT)
        tail = snake_segments[-1]
        new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9,) * 3,
                         position=tail.position,
                         color=color.lerp(color.rgb(40, 180, 40), color.rgb(20, 100, 20), min(score / 30.0, 1.0)))
        new_seg.grid_x = tail.grid_x
        new_seg.grid_z = tail.grid_z
        snake_segments.append(new_seg)
        spawn_food()


def update():
    global move_timer
    if game_over:
        return

    move_timer += time.dt
    if move_timer >= current_speed:
        move_timer -= current_speed
        move_snake()


create_snake()
spawn_food()

app.run()
