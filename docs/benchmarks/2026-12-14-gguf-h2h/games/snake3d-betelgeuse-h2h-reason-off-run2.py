from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_COLOR = color(34, 85, 34)
SNAKE_COLOR = color(0, 200, 50)
SNAKE_HEAD_COLOR = color(0, 255, 80)
FOOD_COLOR = color(255, 50, 50)
WALL_COLOR = color(100, 100, 100)

camera.position = (0, 22, 18)
camera.rotation = (55, 0, 0)
camera.fov = 60

board = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.2, GRID_SIZE * CELL_SIZE),
               position=(0, -0.1, 0), color=BOARD_COLOR, texture='white_cube')

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if i % 2 == 0 and j % 2 == 0:
            Entity(model='cube', scale=(CELL_SIZE * 0.95, 0.05, CELL_SIZE * 0.95),
                   position=(i * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2,
                             0.01,
                             j * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2),
                   color=color(40, 100, 40))

wall_thickness = 0.5
wall_height = 1.0
board_half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -board_half - wall_thickness / 2), color=WALL_COLOR)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, board_half + wall_thickness / 2), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-board_half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(board_half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))


def grid_to_world(gx, gy):
    wx = gx * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    wz = gy * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    return (wx, CELL_SIZE / 2, wz)


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.clear()
        self.score = 0
        self.speed = 5.0
        self.move_timer = 0
        self.game_over = False
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.growing = False

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x - i, start_y) for i in range(3)]

        self.snake_entities = []
        for i, (gx, gy) in enumerate(self.snake):
            wx, wy, wz = grid_to_world(gx, gy)
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(wx, wy, wz), color=c)
            self.snake_entities.append(e)

        self.food = None
        self.food_entity = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.1f}'
        game_over_text.enabled = False

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if not free_cells:
            self.end_game()
            return
        self.food = random.choice(free_cells)
        wx, wy, wz = grid_to_world(*self.food)
        if self.food_entity:
            self.food_entity.position = (wx, wy, wz)
        else:
            self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                      position=(wx, wy, wz), color=FOOD_COLOR)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer >= 1.0 / self.speed:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        new_x = head_x + self.direction[0]
        new_y = head_y + self.direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_y)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed += 0.3
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_entities()

    def update_entities(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            gx, gy = self.snake[i]
            wx, wy, wz = grid_to_world(gx, gy)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(wx, wy, wz), color=SNAKE_COLOR)
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wy, wz = grid_to_world(gx, gy)
            self.snake_entities[i].position = (wx, wy, wz)
            if i == 0:
                self.snake_entities[i].color = SNAKE_HEAD_COLOR
            else:
                self.snake_entities[i].color = SNAKE_COLOR


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update(dt):
    game.update(dt)


app.run()
