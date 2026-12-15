from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, 18)
camera.rotation = (55, 0, 0)
camera.fov = 60

window.color = color.rgb(20, 20, 40)
window.title = '3D Snake'

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(30, 60, 30), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE), position=(pos, -0.49, 0),
           color=color.rgb(50, 90, 50), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02), position=(0, -0.49, pos),
           color=color.rgb(50, 90, 50), parent=grid_lines)

wall_color = color.rgb(80, 80, 120)
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.5),
       position=(0, wall_height / 2 - 0.5, half + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
       position=(-half - 0.25, wall_height / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
       position=(half + 0.25, wall_height / 2 - 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray,
                  origin=(-0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        self.snake_entities = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START
        self.paused = False

        game_over_text.enabled = False

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_y))

        for i, (x, y) in enumerate(self.snake):
            world_x = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            world_z = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(world_x, 0, world_z),
                           color=color.rgb(0, 200, 50))
            else:
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           position=(world_x, 0, world_z),
                           color=color.rgb(0, 160, 40))
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.end_game("You Win!")
            return

        self.food = random.choice(free_cells)
        world_x = (self.food[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        world_z = (self.food[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                                  position=(world_x, 0.1, world_z),
                                  color=color.rgb(255, 50, 50))
        self.food_entity.rotation_y = 45

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.move_interval:.3f}s'

    def end_game(self, message='Game Over!'):
        self.game_over = True
        game_over_text.text = f'{message}\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def move_snake(self):
        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (exclude tail since it will move)
        if new_head in self.snake[:-1]:
            self.end_game()
            return

        # Insert new head
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food:
            self.score += 10
            ate = True
            self.move_interval = max(SPEED_MIN, self.move_interval - SPEED_INCREMENT)
            self.update_score()
            self.spawn_food()

        # Remove tail if didn't eat
        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Remove old entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (x, y) in enumerate(self.snake):
            world_x = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            world_z = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE

            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(world_x, 0.1, world_z),
                           color=color.rgb(50, 255, 80))
            else:
                # Gradient from green to darker green
                ratio = i / max(len(self.snake) - 1, 1)
                g = int(180 - ratio * 80)
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           position=(world_x, 0, world_z),
                           color=color.rgb(0, g, int(30 - ratio * 20)))
            self.snake_entities.append(e)


game = SnakeGame()


def update():
    if game.game_over:
        return

    game.move_timer += time.dt

    if game.move_timer >= game.move_interval:
        game.move_timer = 0
        game.move_snake()

    # Animate food
    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += 90 * time.dt
        game.food_entity.y = 0.1 + 0.1 * held_time('space')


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
        # Clear old entities
        for e in game.snake_entities:
            if e:
                destroy(e)
        if game.food_entity:
            destroy(game.food_entity)
        game.reset()


app.run()
