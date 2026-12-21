from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BASE_SPEED = 0.18
MIN_SPEED = 0.06
SPEED_INCREMENT = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (GRID_SIZE * CELL_SIZE / 2, GRID_SIZE * CELL_SIZE * 1.1, GRID_SIZE * CELL_SIZE * 1.1)
camera.rotation = (45, 0, 0)
camera.fov = 60

Direction = Vec3

class SnakeGame:
    def __init__(self):
        self.entities = []
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), anchor=(0.5, 0.5))
        self.restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0), anchor=(0.5, 0.5))
        self.build_board()
        self.reset()

    def build_board(self):
        # Floor
        floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
                       position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
                       color=color.dark_gray)
        # Grid lines
        for i in range(GRID_SIZE + 1):
            Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                   position=(i * CELL_SIZE - CELL_SIZE / 2, -0.49, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
                   color=color.gray)
            Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                   position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.49, i * CELL_SIZE - CELL_SIZE / 2),
                   color=color.gray)
        # Walls
        wall_h = 0.8
        # North wall
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_h, 0.2),
               position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_h / 2 - 0.5, -CELL_SIZE / 2 - 0.1),
               color=color.gray)
        # South wall
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_h, 0.2),
               position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_h / 2 - 0.5, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + 0.1),
               color=color.gray)
        # West wall
        Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.2),
               position=(-CELL_SIZE / 2 - 0.1, wall_h / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
               color=color.gray)
        # East wall
        Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.2),
               position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + 0.1, wall_h / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
               color=color.gray)

    def reset(self):
        self.clear_entities()
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.direction = Direction(1, 0, 0)
        self.next_direction = Direction(1, 0, 0)
        self.grow_pending = False

        # Snake starts in the middle
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y)]
        self.snake_entities = []

        # Create initial snake body
        for i, (x, y) in enumerate(self.snake):
            c = color.lerp(color.green, color.dark_green, i / max(len(self.snake), 1))
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=(x * CELL_SIZE - CELL_SIZE / 2, 0, y * CELL_SIZE - CELL_SIZE / 2),
                       color=SNAKE_COLOR if i == 0 else color.green)
            self.snake_entities.append(e)
            self.entities.append(e)

        self.spawn_food()
        self.update_score()
        self.game_over_text.text = ''
        self.restart_text.text = ''

    def clear_entities(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.snake_entities = []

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
        self.food_pos = random.choice(free_cells)
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  position=(self.food_pos[0] * CELL_SIZE - CELL_SIZE / 2, 0,
                                            self.food_pos[1] * CELL_SIZE - CELL_SIZE / 2),
                                  color=FOOD_COLOR)
        self.entities.append(self.food_entity)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'

    def set_direction(self, new_dir):
        # Prevent reversing into yourself
        if (new_dir.x == -self.direction.x and new_dir.y == -self.direction.y and
                new_dir.z == -self.direction.z):
            return
        self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        # Calculate new head position
        head_x, head_y = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_y = head_y + int(self.direction.z)

        # Check wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (exclude tail if not growing)
        check_snake = self.snake if self.grow_pending else self.snake[:-1]
        if (new_x, new_y) in check_snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_y))

        # Check food
        ate = False
        if (new_x, new_y) == self.food_pos:
            self.score += 1
            self.update_score()
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            ate = True

        if not ate:
            self.snake.pop()

        # Rebuild snake visuals
        self.rebuild_snake()

        if ate:
            destroy(self.food_entity)
            self.entities.remove(self.food_entity)
            self.spawn_food()

    def rebuild_snake(self):
        # Remove old entities
        for e in self.snake_entities:
            destroy(e)
        self.entities = [e for e in self.entities if e not in self.snake_entities]
        self.snake_entities = []

        n = len(self.snake)
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                c = color.lerp(color.green, color.white, 0.3)
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(x * CELL_SIZE - CELL_SIZE / 2, 0.05, y * CELL_SIZE - CELL_SIZE / 2),
                           color=c)
            else:
                t = i / max(n, 1)
                c = color.lerp(color.green, color.dark_green, t)
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           position=(x * CELL_SIZE - CELL_SIZE / 2, 0, y * CELL_SIZE - CELL_SIZE / 2),
                           color=c)
            self.snake_entities.append(e)
            self.entities.append(e)

    def update(self, time):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

        # Rotate food for visual flair
        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.1 + 0.1 * sin(time.time * 3)


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Direction(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction(Direction(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction(1, 0, 0))
    elif key == 'r':
        game.reset()


app.run()
