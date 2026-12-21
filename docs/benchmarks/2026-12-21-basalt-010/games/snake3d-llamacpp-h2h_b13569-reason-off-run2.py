from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_COLOR = color.rgb(34, 85, 34)
SNAKE_COLOR = color.rgb(0, 200, 50)
SNAKE_HEAD_COLOR = color.rgb(50, 255, 100)
FOOD_COLOR = color.rgb(255, 50, 50)
WALL_COLOR = color.rgb(100, 100, 100)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

board = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
               color=BOARD_COLOR, y=-0.05, position=(0, 0, 0))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    line = Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
                  color=color.rgb(50, 120, 50), position=(pos, 0.01, 0))
    line2 = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
                   color=color.rgb(50, 120, 50), position=(0, 0.01, pos))

wall_thickness = 0.3
wall_height = 0.5
walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    color=WALL_COLOR, position=(0, wall_height / 2, GRID_SIZE / 2 * CELL_SIZE)))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    color=WALL_COLOR, position=(0, wall_height / 2, -GRID_SIZE / 2 * CELL_SIZE)))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    color=WALL_COLOR, position=(GRID_SIZE / 2 * CELL_SIZE, wall_height / 2, 0)))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    color=WALL_COLOR, position=(-GRID_SIZE / 2 * CELL_SIZE, wall_height / 2, 0)))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.paused = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.move_interval = self.base_speed

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = ''

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x, start_y - i))

        self.update_visuals()
        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.5, wz)

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       color=c, position=pos)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            self.food_pos = random.choice(free_cells)
            pos = self.grid_to_world(*self.food_pos)
            self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                      color=FOOD_COLOR, position=(pos[0], pos[1], pos[2]))
            self.food_entity.rotation_y = 45
        else:
            self.win_game()

    def win_game(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, new_dir):
        opposite = {
            (0, 1): (0, -1),
            (0, -1): (0, 1),
            (1, 0): (-1, 0),
            (-1, 0): (1, 0)
        }
        if new_dir != opposite.get(self.direction):
            self.next_direction = new_dir

    def move(self):
        if self.game_over or self.paused:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.move_interval = max(0.05, self.base_speed - self.score * 0.003)
            speed_text.text = f'Speed: {1.0/self.move_interval:.1f}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)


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
    game.move_timer += time.dt
    if game.move_timer >= game.move_interval:
        game.move_timer = 0
        game.move()

    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += 90 * time.dt
        game.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


app.run()
