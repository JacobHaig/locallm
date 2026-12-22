from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

app = Ursina()

window.color = color.rgb(30, 30, 50)
window.title = '3D Snake'

camera.position = (10, 22, 28)
camera.rotation = (45, 0, 0)
camera.fov = 50

EntityModel = Entity
Entity = Entity

grid_lines = Entity()
for i in range(GRID_SIZE + 1):
    Entity(model=Quad(scale=(GRID_SIZE * CELL_SIZE, 0.02)), color=color.rgb(60, 60, 80),
           position=(GRID_SIZE * CELL_SIZE / 2, 0.01, i * CELL_SIZE), rotation=(90, 0, 0))
    Entity(model=Quad(scale=(GRID_SIZE * CELL_SIZE, 0.02)), color=color.rgb(60, 60, 80),
           position=(GRID_SIZE * CELL_SIZE / 2, 0.01, i * CELL_SIZE), rotation=(90, 0, 90))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.05, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.rgb(40, 70, 40),
    collider='box'
)

wall_color = color.rgb(100, 100, 120)
wall_height = 0.5
wall_thickness = 0.3

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, -CELL_SIZE / 2),
           color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness, wall_height, wall_thickness),
           position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2),
           color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness),
           position=(-CELL_SIZE / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness),
           position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
           color=wall_color),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.food_entity = None
        self.food_pos = None

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1.0x'

        self.create_snake_visuals()
        self.spawn_food()

    def create_snake_visuals(self):
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                seg = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    position=(x * CELL_SIZE, CELL_SIZE * 0.45, z * CELL_SIZE),
                    color=color.rgb(0, 200, 50)
                )
            else:
                shade = max(100, 200 - i * 5)
                seg = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                    position=(x * CELL_SIZE, CELL_SIZE * 0.4, z * CELL_SIZE),
                    color=color.rgb(0, shade, 30)
                )
            self.snake_entities.append(seg)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            self.end_game()
            return

        self.food_pos = random.choice(free_cells)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(self.food_pos[0] * CELL_SIZE, CELL_SIZE * 0.35, self.food_pos[1] * CELL_SIZE),
            color=color.rgb(255, 50, 50)
        )

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def move(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if self.food_pos and new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT / 10)
            speed_text.text = f'Speed: {self.speed / BASE_SPEED:.1f}x'
            ate = True
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            self.spawn_food()

        if not ate:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            shade = max(100, 200 - i * 5)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=(0, -10, 0),
                color=color.rgb(0, shade, 30)
            )
            self.snake_entities.append(seg)

        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                self.snake_entities[i].position = (x * CELL_SIZE, CELL_SIZE * 0.45, z * CELL_SIZE)
                self.snake_entities[i].color = color.rgb(0, 200, 50)
            else:
                shade = max(100, 200 - i * 5)
                self.snake_entities[i].position = (x * CELL_SIZE, CELL_SIZE * 0.4, z * CELL_SIZE)
                self.snake_entities[i].color = color.rgb(0, shade, 30)

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.move()

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 * sin(time.real_time * 3)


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
        game.reset()


def update():
    game.update(time.dt)


app.run()
