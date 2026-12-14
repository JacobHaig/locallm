from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

Entity.model = 'cube'
Entity.scale = (1, 1, 1)
Entity.collider = 'box'

floor = Entity(
    model='cube',
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    scale=(GRID_SIZE * CELL_SIZE + 2, 0.5, GRID_SIZE * CELL_SIZE + 2),
    color=color.rgb(34, 85, 34),
    collider='box'
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    Entity(
        parent=floor,
        model='cube',
        position=(i * CELL_SIZE - CELL_SIZE, 0.26, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        scale=(0.05, 0.01, GRID_SIZE * CELL_SIZE + 2),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=floor,
        model='cube',
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, 0.26, i * CELL_SIZE - CELL_SIZE),
        scale=(GRID_SIZE * CELL_SIZE + 2, 0.01, 0.05),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 100, 100)
wall_height = 1.0
wall_thickness = 0.5

walls = [
    Entity(model='cube', position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, -CELL_SIZE),
           scale=(GRID_SIZE * CELL_SIZE + 2, wall_height, wall_thickness), color=wall_color),
    Entity(model='cube', position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, GRID_SIZE * CELL_SIZE - CELL_SIZE + CELL_SIZE),
           scale=(GRID_SIZE * CELL_SIZE + 2, wall_height, wall_thickness), color=wall_color),
    Entity(model='cube', position=(-CELL_SIZE, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + 2), color=wall_color),
    Entity(model='cube', position=(GRID_SIZE * CELL_SIZE - CELL_SIZE, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + 2), color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow = False
        self.game_over = False
        self.score = 0
        self.move_timer = 0
        self.current_speed = BASE_SPEED

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_y))

        for i, (x, y) in enumerate(self.snake):
            seg = Entity(
                position=(x * CELL_SIZE, 0.5, y * CELL_SIZE),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200 - i * 30, 0) if i == 0 else color.rgb(0, 150 - i * 10, 0)
            )
            self.snake_entities.append(seg)

        self.food = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        speed_text.text = ''

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if free_cells:
            self.food_pos = random.choice(free_cells)
            if self.food:
                destroy(self.food)
            self.food = Entity(
                position=(self.food_pos[0] * CELL_SIZE, 0.5, self.food_pos[1] * CELL_SIZE),
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                color=color.rgb(255, 50, 50)
            )

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.current_speed:
            return

        self.move_timer = 0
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
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.score + 1}'
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            seg = Entity(
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 150, 0)
            )
            self.snake_entities.append(seg)

        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities[-1])
            self.snake_entities.pop()

        for i, (x, y) in enumerate(self.snake):
            self.snake_entities[i].position = (x * CELL_SIZE, 0.5, y * CELL_SIZE)
            if i == 0:
                self.snake_entities[i].color = color.rgb(0, 255, 0)
            else:
                brightness = max(80, 180 - i * 5)
                self.snake_entities[i].color = color.rgb(0, brightness, 0)

        if self.food:
            self.food.rotation_y += 90 * dt / self.current_speed
            self.food.y = 0.5 + 0.1 * abs(sin(time.real_time * 3))

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True
        for seg in self.snake_entities:
            seg.color = color.rgb(200, 50, 50)

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        for seg in game.snake_entities:
            destroy(seg)
        if game.food:
            destroy(game.food)
        game.reset()

def update():
    game.update(time.dt)

app.run()
