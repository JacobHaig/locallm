from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

KEY_MAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
}

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0.0
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
        else:
            self.food = None
            self.game_over = True

    def set_direction(self, d):
        if d != OPPOSITE.get(self.direction):
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[-1]
        dx, dz = Direction[self.direction]
        new_head = (head[0] + int(dx), head[1] + int(dz))

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.game_over = True
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.append(new_head)

        # Food check
        if new_head == self.food:
            self.score += 1
            self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop(0)

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.step()

# --- Build Scene ---

# Floor
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.05, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Grid lines
for i in range(GRID_SIZE + 1):
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, i - CELL_SIZE / 2),
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(i - CELL_SIZE / 2, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        color=color.from_hex('#1a3a1a')
    )

# Walls
wall_color = color.from_hex('#8B4513')
wall_h = 0.5
wall_t = 0.2
offset = -CELL_SIZE / 2
total = GRID_SIZE * CELL_SIZE

Entity(model='cube', scale=(total + wall_t * 2, wall_h, wall_t), position=(total / 2 - CELL_SIZE / 2, wall_h / 2, offset - wall_t / 2), color=wall_color)
Entity(model='cube', scale=(total + wall_t * 2, wall_h, wall_t), position=(total / 2 - CELL_SIZE / 2, wall_h / 2, total - CELL_SIZE / 2 + wall_t / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, total), position=(offset - wall_t / 2, wall_h / 2, total / 2 - CELL_SIZE / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, total), position=(total - CELL_SIZE / 2 + wall_t / 2, wall_h / 2, total / 2 - CELL_SIZE / 2), color=wall_color)

# Camera
camera.position = (GRID_SIZE / 2 - CELL_SIZE / 2, 22, GRID_SIZE / 2 - CELL_SIZE / 2 - 10)
camera.rotation = (55, 0, 0)

# Lighting
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Game Entities ---
game = Game()

snake_entities = []
head_entity = Entity(model='cube', scale=CELL_SIZE * 0.9, color=color.from_hex('#00cc44'), position=(0, CELL_SIZE * 0.45, 0))
body_entities = []

food_entity = Entity(model='cube', scale=CELL_SIZE * 0.7, color=color.red, position=(0, CELL_SIZE * 0.35, 0))

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0.05), scale=2, color=color.red, anchor='center')
restart_text = Text(text='', position=(0, -0.1), scale=1.2, color=color.yellow, anchor='center')


def grid_to_world(gx, gz):
    return (gx * CELL_SIZE - CELL_SIZE / 2, CELL_SIZE * 0.45, gz * CELL_SIZE - CELL_SIZE / 2)


def grid_to_world_food(gx, gz):
    return (gx * CELL_SIZE - CELL_SIZE / 2, CELL_SIZE * 0.35, gz * CELL_SIZE - CELL_SIZE / 2)


def update_visuals():
    # Head
    hx, hy, hz = grid_to_world(game.snake[-1][0], game.snake[-1][1])
    head_entity.position = (hx, hy, hz)

    # Body
    while len(body_entities) < len(game.snake) - 1:
        e = Entity(model='cube', scale=CELL_SIZE * 0.85, color=color.from_hex('#009933'))
        body_entities.append(e)
    while len(body_entities) > len(game.snake) - 1:
        e = body_entities.pop()
        destroy(e)

    for i, seg in enumerate(game.snake[:-1]):
        sx, sy, sz = grid_to_world(seg[0], seg[1])
        body_entities[i].position = (sx, sy, sz)

    # Food
    if game.food:
        fx, fy, fz = grid_to_world_food(game.food[0], game.food[1])
        food_entity.position = (fx, fy, fz)
        food_entity.enabled = True
    else:
        food_entity.enabled = False

    # Score
    score_text.text = f'Score: {game.score}'

    # Game over
    if game.game_over:
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
    else:
        game_over_text.text = ''
        restart_text.text = ''


def input(key):
    if key in KEY_MAP:
        game.set_direction(KEY_MAP[key])
    if key == 'r':
        game.reset()
        update_visuals()


def update(dt):
    game.update(dt)
    update_visuals()


app.run()
