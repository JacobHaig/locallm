from ursina import *
import random

GRID_SIZE = 20

app = Ursina(title="3D Snake", width=1280, height=720)

camera.position = Vec3(0, 26, -18)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

def world_pos(x, z):
    return Vec3(x - 9.5, 0.5, z - 9.5)

# Board tiles (20x20)
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        tile_color = color.rgb(200, 200, 200) if (x + z) % 2 == 0 else color.rgb(130, 130, 130)
        Entity(model='box', position=Vec3(x - 9.5, -0.05, z - 9.5),
               scale=(0.95, 0.1, 0.95), color=tile_color)

# Walls
Entity(model='box', position=Vec3(0, 0.5, -10.25), scale=(21, 1, 0.5), color=color.red)
Entity(model='box', position=Vec3(0, 0.5, 10.25), scale=(21, 1, 0.5), color=color.red)
Entity(model='box', position=Vec3(-10.25, 0.5, 0), scale=(0.5, 1, 21), color=color.red)
Entity(model='box', position=Vec3(10.25, 0.5, 0), scale=(0.5, 1, 21), color=color.red)

score_text = Text(text="Score: 0", position=(0, 0.45), scale=0.05,
                  color=color.white, parent=camera.ui)
game_over_text = Text(text="GAME OVER\nPress R to restart", position=(0, 0),
                      scale=0.08, color=color.red, parent=camera.ui, visible=False)
instruction_text = Text(text="WASD / Arrow Keys to move", position=(0, -0.45),
                         scale=0.04, color=color.white, parent=camera.ui)

snake_positions = []
snake_entities = []
food_position = None
food_entity = None
direction = (0, -1)
next_direction = (0, -1)
score = 0
move_interval = 0.35
move_timer = 0.0
game_over = False

def spawn_food():
    global food_position, food_entity
    free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                  if (x, z) not in snake_positions]
    if not free_cells:
        return
    food_position = random.choice(free_cells)
    food_entity = Entity(model='box', position=world_pos(*food_position),
                         scale=(0.7, 0.7, 0.7), color=color.red)

def reset_game():
    global snake_positions, snake_entities, food_position, food_entity
    global direction, next_direction, score, move_interval, move_timer, game_over
    for entity in snake_entities:
        destroy(entity)
    snake_entities = []
    if food_entity:
        destroy(food_entity)
        food_entity = None
    food_position = None
    snake_positions = [(9, 9), (9, 10), (9, 11)]
    direction = (0, -1)
    next_direction = (0, -1)
    score = 0
    move_interval = 0.35
    move_timer = 0.0
    game_over = False
    for pos in snake_positions:
        entity = Entity(model='box', position=world_pos(*pos),
                         scale=(0.9, 0.9, 0.9), color=color.green)
        snake_entities.append(entity)
    score_text.text = "Score: 0"
    game_over_text.visible = False
    spawn_food()

def move_snake():
    global snake_positions, snake_entities, food_position, food_entity
    global score, move_interval, game_over
    new_head = (snake_positions[0][0] + direction[0],
                snake_positions[0][1] + direction[1])

    if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
        game_over = True
        game_over_text.visible = True
        return

    eating = new_head == food_position
    if eating:
        if new_head in snake_positions:
            game_over = True
            game_over_text.visible = True
            return
    elif new_head in snake_positions[:-1]:
        game_over = True
        game_over_text.visible = True
        return

    snake_positions.insert(0, new_head)
    if eating:
        head_entity = Entity(model='box', position=world_pos(*new_head),
                             scale=(0.9, 0.9, 0.9), color=color.green)
        snake_entities.insert(0, head_entity)
        if food_entity:
            destroy(food_entity)
            food_entity = None
        score += 1
        score_text.text = f"Score: {score}"
        move_interval = max(0.08, 0.35 - score * 0.01)
        spawn_food()
    else:
        snake_positions.pop()
        tail_entity = snake_entities.pop()
        snake_entities.insert(0, tail_entity)

    for i, entity in enumerate(snake_entities):
        entity.position = world_pos(*snake_positions[i])

def update():
    global move_timer, direction
    if game_over:
        return
    move_timer += time.dt
    if move_timer >= move_interval:
        move_timer = 0
        direction = next_direction
        move_snake()

def input(key):
    global next_direction
    if key == 'r' and game_over:
        reset_game()
        return
    if game_over:
        return
    desired = None
    if key in ('up', 'w'):
        desired = (0, -1)
    elif key in ('down', 's'):
        desired = (0, 1)
    elif key in ('left', 'a'):
        desired = (-1, 0)
    elif key in ('right', 'd'):
        desired = (1, 0)
    else:
        return
    if desired == (-direction[0], -direction[1]) or desired == (-next_direction[0], -next_direction[1]):
        return
    next_direction = desired

reset_game()
app.run()
