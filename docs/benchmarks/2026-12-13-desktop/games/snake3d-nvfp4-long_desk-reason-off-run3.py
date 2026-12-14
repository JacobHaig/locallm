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
GAME_OVER_COLOR = color.rgb(20, 20, 20)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

class Game:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.food = None
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0
        self.spawn_food()
        self.update_snake_visuals()
        self.update_food_visual()
        score_text.text = f'Score: {self.score}'
        game_over_text.enabled = False
        game_over_text2.enabled = False

    def spawn_food(self):
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in self.snake:
                    free_cells.append((x, y))
        if free_cells:
            self.food = random.choice(free_cells)

    def update_snake_visuals(self):
        for seg in snake_segments:
            destroy(seg)
        snake_segments.clear()
        for i, (x, y) in enumerate(self.snake):
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wy = (y - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            if i == 0:
                c = color.lime
                s = CELL_SIZE * 0.95
            else:
                c = color.green
                s = CELL_SIZE * 0.85
            seg = Entity(
                model='cube',
                position=(wx, s / 2, wy),
                scale=(s, s, s),
                color=c,
                shader=lit_with_shadows_shader
            )
            snake_segments.append(seg)

    def update_food_visual(self):
        if self.food:
            wx = (self.food[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wy = (self.food[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            food_entity.position = (wx, CELL_SIZE * 0.5, wy)
            food_entity.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)
            food_entity.enabled = True
        else:
            food_entity.enabled = False

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        # Food collision
        if new_head == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
            self.update_food_visual()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        game_over_text2.enabled = True

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        interval = 1.0 / self.speed
        while self.move_timer >= interval:
            self.move_timer -= interval
            self.step()
            if self.game_over:
                break


# --- Build the scene ---

# Floor
floor = Entity(
    model='cube',
    position=(0, -0.05, 0),
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader
)

# Grid lines (subtle)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
        color=color.rgb(50, 120, 50)
    )

# Walls
wall_height = 0.6
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scl in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=scl,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader
    )

# Food entity
food_entity = Entity(
    model='cube',
    color=FOOD_COLOR,
    shader=lit_with_shadows_shader
)

# Snake segments list
snake_segments = []

# Camera
EditorCamera(
    position=(0, 22, -18),
    rotation=(50, 0, 0),
    fov=50
)

# Lighting
DirectionalLight(
    position=(5, 15, -5),
    rotation=(50, -30, 0),
    shadows=True
)
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2.0,
    color=color.white,
    font='Consolas'
)

game_over_text = Text(
    text='GAME OVER',
    position=(0, 0.05),
    origin=(0, 0),
    scale=4.0,
    color=color.red,
    font='Consolas',
    enabled=False
)

game_over_text2 = Text(
    text='Press R to restart',
    position=(0, -0.1),
    origin=(0, 0),
    scale=2.0,
    color=color.white,
    font='Consolas',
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
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))


def update(dt):
    game.update(dt)


app.run()
