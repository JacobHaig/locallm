from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(34, 85, 34), texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50), parent=grid_lines)

wall_color = color.rgb(100, 60, 30)
wall_height = 1.0
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.2),
           position=(pos, wall_height / 2, -GRID_SIZE / 2 * CELL_SIZE), color=wall_color)
    Entity(model='cube', scale=(CELL_SIZE, wall_height, 0.2),
           position=(pos, wall_height / 2, GRID_SIZE / 2 * CELL_SIZE), color=wall_color)
    Entity(model='cube', scale=(0.2, wall_height, CELL_SIZE),
           position=(-GRID_SIZE / 2 * CELL_SIZE, wall_height / 2, pos), color=wall_color)
    Entity(model='cube', scale=(0.2, wall_height, CELL_SIZE),
           position=(GRID_SIZE / 2 * CELL_SIZE, wall_height / 2, pos), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=4, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.snake_entities = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.started = False
        self.init()

    def init(self):
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.started = False

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (x, z) in enumerate(self.snake):
            world_x = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            world_z = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            if i == 0:
                c = color.rgb(0, 200, 0)
            else:
                c = color.rgb(0, 150, 0)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(world_x, CELL_SIZE * 0.45, world_z), color=c)
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free_cells:
            self.end_game()
            return
        self.food = random.choice(free_cells)
        world_x = (self.food[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        world_z = (self.food[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(world_x, CELL_SIZE * 0.5, world_z), color=color.red)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def update(self, time_delta):
        if self.game_over:
            return

        if not self.started:
            return

        self.move_timer += time_delta
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        new_x = head_x + self.direction[0]
        new_z = head_z + self.direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.spawn_food()
            # Add new segment entity
            world_x = (new_x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            world_z = (new_z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(world_x, CELL_SIZE * 0.45, world_z), color=color.rgb(0, 150, 0))
            self.snake_entities.append(e)
        else:
            self.snake.pop()

        # Update entity positions
        for i, (x, z) in enumerate(self.snake):
            world_x = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            world_z = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            if i < len(self.snake_entities):
                self.snake_entities[i].position = (world_x, CELL_SIZE * 0.45, world_z)
                if i == 0:
                    self.snake_entities[i].color = color.rgb(0, 220, 0)
                else:
                    self.snake_entities[i].color = color.rgb(0, 150, 0)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir
            if not self.started:
                self.started = True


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
        game.init()


def update():
    game.update(time.dt)


app.run()
