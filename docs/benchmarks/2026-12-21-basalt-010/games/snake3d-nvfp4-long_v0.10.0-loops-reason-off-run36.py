from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
BG_COLOR = color.rgb(20, 20, 40)

app.background_color = BG_COLOR

camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)
camera.fov = 60

Direction = Vec3
UP = Vec3(0, 1, 0)

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake.append((start_x, start_y))
        self.snake.append((start_x - 1, start_y))
        self.snake.append((start_x - 2, start_y))
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.18
        self.move_timer = 0.0
        self.spawn_food()
        self.update_speed()

    def update_speed(self):
        self.speed = max(0.06, self.base_speed - self.score * 0.008)

    def occupied_cells(self):
        return set(self.snake)

    def spawn_food(self):
        occupied = self.occupied_cells()
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if free:
            self.food = random.choice(free)
        else:
            self.food = None

    def get_opposite(self, d):
        opposites = {(1, 0): (-1, 0), (-1, 0): (1, 0), (0, 1): (0, -1), (0, -1): (0, 1)}
        return opposites.get(d, d)

    def set_direction(self, d):
        if self.get_opposite(d) != self.direction:
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.game_over = True
            return

        new_head = (new_x, new_y)

        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.grow_pending += 1
            self.update_speed()
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wy = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wy


game = Game()

# --- Build board ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receive_shadow=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 130, 50)
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 130, 50)
    )

# Walls
wall_h = 0.6
wall_t = 0.3
half = GRID_SIZE * CELL_SIZE / 2

wall_data = [
    ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
    ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
    ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
]

for pos, sc in wall_data:
    Entity(
        model='cube',
        scale=sc,
        position=pos,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader,
        collider='box'
    )

# --- Snake segments ---
snake_entities = []
max_segments = GRID_SIZE * GRID_SIZE

for i in range(max_segments):
    e = Entity(
        model='cube',
        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
        shader=lit_with_shadows_shader,
        collider='box'
    )
    e.enabled = False
    snake_entities.append(e)

# --- Food ---
food_entity = Entity(
    model='cube',
    scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
    color=FOOD_COLOR,
    shader=lit_with_shadows_shader
)

# --- UI ---
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    anchor='center',
    scale=3,
    color=color.red,
    enabled=False
)

restart_text = Text(
    text='Press R to restart',
    position=(0, -0.1),
    anchor='center',
    scale=2,
    color=color.yellow,
    enabled=False
)

# --- Lighting ---
DirectionalLight(y=-3, z=-1, shadows=True)
AmbientLight(intensity=0.4)


def update_visuals():
    for i, e in enumerate(snake_entities):
        if i < len(game.snake):
            gx, gy = game.snake[i]
            wx, wy = game.grid_to_world(gx, gy)
            e.position = (wx, CELL_SIZE * 0.45, wy)
            e.enabled = True
            if i == 0:
                e.color = color.lime
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                brightness = max(0.3, 1.0 - i * 0.02)
                e.color = color.lerp(color.lime, color.green, min(i / 10.0, 1.0))
                e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
        else:
            e.enabled = False

    if game.food:
        fx, fy = game.grid_to_world(*game.food)
        food_entity.position = (fx, CELL_SIZE * 0.4, fy)
        food_entity.enabled = True
    else:
        food_entity.enabled = False

    score_text.text = f'Score: {game.score}'

    if game.game_over:
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
    else:
        game_over_text.enabled = False
        restart_text.enabled = False


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
            update_visuals()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update(dt):
    if game.game_over:
        return

    game.move_timer += dt
    if game.move_timer >= game.speed:
        game.move_timer -= game.speed
        game.step()

    update_visuals()


# Initial render
update_visuals()

app.run()
