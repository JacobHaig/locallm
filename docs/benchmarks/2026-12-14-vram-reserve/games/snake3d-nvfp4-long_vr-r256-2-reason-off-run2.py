from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
EditorCamera()

# Materials
body_mat = lit_with_shadows_shader
head_mat = lit_with_shadows_shader
food_mat = lit_with_shadows_shader
wall_mat = lit_with_shadows_shader

# State
snake_cells = []
snake_direction = (0, 1)
next_direction = (0, 1)
food_pos = None
score = 0
game_over = False
move_timer = 0.0
current_speed = INITIAL_SPEED
snake_entities = []
food_entity = None
game_over_text = None
score_text = None
ground = None
walls = []
particles = []


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


def create_board():
    global ground, walls
    ground = Entity(
        model='cube',
        position=(0, 0, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.rgb(34, 120, 34),
        shader=body_mat,
        receive_shadows=True
    )
    # Grid lines
    for i in range(GRID_SIZE + 1):
        offset = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            position=(offset, 0.06, 0),
            scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 140, 50),
            shader=body_mat
        )
        Entity(
            model='cube',
            position=(0, 0.06, offset),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
            color=color.rgb(50, 140, 50),
            shader=body_mat
        )
    # Walls
    wall_h = 1.0
    wall_t = 0.3
    half = GRID_SIZE * CELL_SIZE / 2
    wall_data = [
        ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, sc in wall_data:
        w = Entity(
            model='cube',
            position=pos,
            scale=sc,
            color=color.rgb(80, 80, 80),
            shader=wall_mat,
            collider='box'
        )
        walls.append(w)


def create_snake():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities.clear()
    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        gx = start_x
        gy = start_y - i
        wp = grid_to_world(gx, gy)
        if i == 0:
            e = Entity(
                model='cube',
                position=wp,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200, 0),
                shader=head_mat,
                collider='box'
            )
        else:
            shade = max(100, 200 - i * 8)
            e = Entity(
                model='cube',
                position=wp,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, shade, 0),
                shader=body_mat,
                collider='box'
            )
        snake_entities.append(e)


def spawn_food():
    global food_entity, food_pos
    if food_entity:
        destroy(food_entity)
        food_entity = None
    occupied = set(snake_cells)
    free = []
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x, y) not in occupied:
                free.append((x, y))
    if not free:
        return
    food_pos = random.choice(free)
    wp = grid_to_world(food_pos[0], food_pos[1])
    food_entity = Entity(
        model='cube',
        position=(wp.x, 0.6, wp.z),
        scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
        color=color.rgb(220, 40, 40),
        shader=food_mat,
        collider='box'
    )


def create_score_text():
    global score_text
    if score_text:
        destroy(score_text)
    score_text = Text(
        text=f'Score: {score}',
        position=(-0.85, 0.45),
        scale=2.0,
        color=color.white,
        font='Consolas'
    )


def create_game_over_text():
    global game_over_text
    if game_over_text:
        destroy(game_over_text)
    game_over_text = Text(
        text='GAME OVER\n\nPress R to restart',
        position=(0, 0),
        anchor='center',
        scale=2.5,
        color=color.red,
        font='Consolas',
        word_wrap=True
    )


def spawn_particles(pos):
    for _ in range(6):
        p = Entity(
            model='cube',
            position=pos,
            scale=0.15,
            color=color.rgb(255, random.randint(100, 255), 0),
            shader=body_mat
        )
        p.vel = Vec3(
            random.uniform(-3, 3),
            random.uniform(3, 6),
            random.uniform(-3, 3)
        )
        p.life = 0.6
        particles.append(p)


def update_particles(dt):
    to_remove = []
    for p in particles:
        p.life -= dt
        if p.life <= 0:
            to_remove.append(p)
            continue
        p.vel.y -= 15 * dt
        p.position += p.vel * dt
        p.scale *= 0.97
    for p in to_remove:
        destroy(p)
    particles[:] = [p for p in particles if p not in to_remove]


def restart():
    global snake_cells, snake_direction, next_direction, food_pos
    global score, game_over, move_timer, current_speed
    snake_cells = []
    snake_direction = (0, 1)
    next_direction = (0, 1)
    food_pos = None
    score = 0
    game_over = False
    move_timer = 0.0
    current_speed = INITIAL_SPEED

    if game_over_text:
        destroy(game_over_text)
        game_over_text = None

    for p in particles:
        destroy(p)
    particles.clear()

    start_x = GRID_SIZE // 2
    start_y = GRID_SIZE // 2
    for i in range(3):
        snake_cells.append((start_x, start_y - i))

    create_snake()
    spawn_food()
    create_score_text()


def input(key):
    global next_direction, game_over

    if game_over:
        if key == 'r':
            restart()
        return

    if key in ('up arrow', 'w'):
        if snake_direction != (0, -1):
            next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if snake_direction != (0, 1):
            next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if snake_direction != (1, 0):
            next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if snake_direction != (-1, 0):
            next_direction = (1, 0)


def update(input_dt):
    global snake_direction, next_direction, food_pos, score
    global game_over, move_timer, current_speed

    dt = time.dt
    update_particles(dt)

    # Animate food
    if food_entity and not game_over:
        food_entity.rotation.y += 90 * dt
        food_entity.y = 0.6 + 0.15 * sin(time.time() * 3)

    if game_over:
        return

    move_timer += dt
    if move_timer < current_speed:
        return
    move_timer = 0.0

    snake_direction = next_direction
    head = snake_cells[-1]
    new_head = (head[0] + snake_direction[0], head[1] + snake_direction[1])

    # Wall collision
    if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
        game_over = True
        create_game_over_text()
        return

    # Self collision
    if new_head in snake_cells:
        game_over = True
        create_game_over_text()
        return

    # Move snake
    snake_cells.append(new_head)
    ate = (new_head == food_pos)

    if not ate:
        snake_cells.pop(0)
    else:
        score += 1
        current_speed = max(MIN_SPEED, current_speed - SPEED_INCREMENT)
        wp = grid_to_world(food_pos[0], food_pos[1])
        spawn_particles(Vec3(wp.x, 0.5, wp.z))
        create_score_text()
        spawn_food()

    # Update visuals
    for i, e in enumerate(snake_entities):
        if i < len(snake_cells):
            wp = grid_to_world(snake_cells[i][0], snake_cells[i][1])
            e.position = wp

    # Add new segment entity if grew
    if ate:
        idx = len(snake_cells) - 1
        wp = grid_to_world(snake_cells[idx][0], snake_cells[idx][1])
        shade = max(100, 200 - idx * 5)
        e = Entity(
            model='cube',
            position=wp,
            scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
            color=color.rgb(0, shade, 0),
            shader=body_mat,
            collider='box'
        )
        snake_entities.append(e)

    # Update head color
    if snake_entities:
        snake_entities[0].position = grid_to_world(snake_cells[-1][0], snake_cells[-1][1])


# Initialize
create_board()
restart()

app.run()
