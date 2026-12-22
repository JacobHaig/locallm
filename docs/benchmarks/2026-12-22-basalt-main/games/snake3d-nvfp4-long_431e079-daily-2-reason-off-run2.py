from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

camera.position = (10, 22, 28)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.05, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(i * CELL_SIZE - CELL_SIZE, 0.01, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        color=color.rgb(20, 80, 20),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.01, i * CELL_SIZE - CELL_SIZE),
        color=color.rgb(20, 80, 20),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
wall_thickness = 0.3

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, -CELL_SIZE), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, (GRID_SIZE - 1) * CELL_SIZE + CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
           position=(-CELL_SIZE, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
           position=((GRID_SIZE - 1) * CELL_SIZE + CELL_SIZE, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.speed_level = 1
        self.game_over = False
        self.move_timer = 0
        self.food_entity = None
        self.food_pos = None

        game_over_text.enabled = False
        restart_text.enabled = False

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        self.create_snake_visuals()
        self.spawn_food()
        self.update_ui()

    def create_snake_visuals(self):
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                col = color.rgb(0, 200, 0)
            else:
                col = color.rgb(0, 150 + min(i * 5, 100), 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(x * CELL_SIZE, CELL_SIZE * 0.45, y * CELL_SIZE),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if free_cells:
            self.food_pos = random.choice(free_cells)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=(self.food_pos[0] * CELL_SIZE, CELL_SIZE * 0.35, self.food_pos[1] * CELL_SIZE),
                color=color.rgb(255, 50, 50),
                shader=lit_with_shadows_shader
            )
            self.food_entity.rotation_y = 45

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 10
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.speed_level = int((self.speed - INITIAL_SPEED) / SPEED_INCREMENT) + 1
            self.spawn_food()
        else:
            tail = self.snake.pop()
            if self.snake_entities:
                tail_entity = self.snake_entities.pop()
                destroy(tail_entity)

        self.update_snake_visuals()
        self.update_ui()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            col = color.rgb(0, 150 + min(i * 5, 100), 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(0, 0, 0),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                self.snake_entities[i].position = (x * CELL_SIZE, CELL_SIZE * 0.45, y * CELL_SIZE)
                self.snake_entities[i].color = color.rgb(0, 200, 0)
            else:
                self.snake_entities[i].position = (x * CELL_SIZE, CELL_SIZE * 0.45, y * CELL_SIZE)
                self.snake_entities[i].color = color.rgb(0, 150 + min(i * 5, 100), 0)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(150, 0, 0)

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= 1.0 / self.speed:
            self.move_timer = 0
            self.step()

        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.2

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        game.reset()

def update():
    game.update()

app.run()
