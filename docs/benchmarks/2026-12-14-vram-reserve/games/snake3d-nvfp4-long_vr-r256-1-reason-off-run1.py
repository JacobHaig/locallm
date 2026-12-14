from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
GAME_OVER_COLOR = color.rgb(20, 20, 20)

BASE_SPEED = 0.18
SPEED_INCREMENT = 0.002
MIN_SPEED = 0.06

class Game:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake.append((start_x, start_y))
        self.snake.append((start_x - 1, start_y))
        self.snake.append((start_x - 2, start_y))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        self.spawn_food()
        self.update_snake_visuals()
        self.update_score_text()
        game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            self.food_pos = random.choice(free_cells)
            food_entity.position = self.grid_to_world(self.food_pos)
            food_entity.scale = (1, 1, 1)
        else:
            food_entity.scale = (0, 0, 0)

    def grid_to_world(self, pos):
        x = (pos[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        y = (pos[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.5, y)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        # Check self collision
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food_pos:
            self.score += 1
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.spawn_food()
            self.update_score_text()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def update_snake_visuals(self):
        # Remove extra entities
        while len(snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       color=SNAKE_COLOR, shader=lit_with_shadows_shader)
            snake_entities.append(e)
        while len(snake_entities) > len(self.snake):
            e = snake_entities.pop()
            destroy(e)

        for i, pos in enumerate(self.snake):
            snake_entities[i].position = self.grid_to_world(pos)
            if i == 0:
                snake_entities[i].color = color.lime
            else:
                snake_entities[i].color = color.green

    def update_score_text(self):
        score_text.text = f'Score: {self.score}'


# --- Build Scene ---

# Floor
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

# Grid lines (subtle)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.rgb(50, 100, 50),
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
        position=(0, 0.01, offset),
        color=color.rgb(50, 100, 50),
        shader=lit_with_shadows_shader
    )

# Walls
wall_height = 1.0
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    {'pos': (0, wall_height / 2, half + wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (0, wall_height / 2, -half - wall_thickness / 2), 'scale': (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)},
    {'pos': (half + wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
    {'pos': (-half - wall_thickness / 2, wall_height / 2, 0), 'scale': (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)},
]

for w in walls:
    Entity(
        model='cube',
        position=w['pos'],
        scale=w['scale'],
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )

# Checkerboard pattern on floor
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wz = (z - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            Entity(
                model='cube',
                scale=(CELL_SIZE, 0.02, CELL_SIZE),
                position=(wx, 0.02, wz),
                color=color.rgb(40, 100, 40),
                shader=lit_with_shadows_shader
            )

# Food entity
food_entity = Entity(
    model='cube',
    scale=(0.8, 0.8, 0.8),
    color=FOOD_COLOR,
    shader=lit_with_shadows_shader
)

# Snake entities list
snake_entities = []

# Camera
camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)

# Lighting
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2.0,
    color=color.white,
    background=True
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    origin=(0, 0),
    position=(0, 0),
    scale=3.0,
    color=color.red,
    background=True,
    enabled=False
)

# Game instance
game = Game()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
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
        game.move_timer = 0.0
        game.step()

    # Rotate food for visual flair
    food_entity.rotation_y += 90 * dt
    food_entity.y = 0.5 + 0.1 * sin(time.real_time * 3)


app.run()
