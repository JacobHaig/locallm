import ursina
from ursina import *
import random
import time

# Constants
GRID_SIZE = 20
INITIAL_LENGTH = 3
SPEED_START = 0.15
SPEED_MIN = 0.05
SPEED_INCREMENT = 0.001

class SnakeGame:
    def __init__(self):
        self.reset()
        # Camera: looking down at an angle
        camera.position = Vec3(30, 30, 30)
        camera.look_at(Vec3(10, 0, 10))
        # Score text
        self.score_text = Text(text="Score: 0", position=(-0.5, 0.45), scale=2,
                               origin=(-0.5, 0.45), color=color.black)
        # Build initial snake
        self.build_snake()
        self.spawn_food()
        # Timer
        self.step_time = SPEED_START
        self.last_step_time = time.time()
        # Direction
        self.direction = Vec2(1, 0)
        self.pending_direction = Vec2(1, 0)
        # Game over flag
        self.game_over = False

    def reset(self):
        self.snake = []
        self.snake_entities = {}
        self.score = 0
        self.game_over = False
        self.step_time = SPEED_START
        self.last_step_time = time.time()

    def build_snake(self):
        center_x = GRID_SIZE // 2
        center_z = GRID_SIZE // 2
        for i in range(INITIAL_LENGTH):
            x = center_x - i
            z = center_z
            self.snake.append((x, z))
            entity = Entity(model='cube', color=color.lime, scale=(1, 1, 1),
                            position=(x, 0.5, z))
            self.snake_entities[(x, z)] = entity

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.game_over = True
            return
        x, z = random.choice(free_cells)
        self.food = Entity(model='cube', color=color.red, scale=(1, 1, 1),
                           position=(x, 0.5, z))

    def move_snake(self):
        if self.game_over:
            return
        # Update current direction from pending
        self.direction = self.pending_direction
        # Compute new head
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction.x, head_z + self.direction.y)

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.game_over = True
            return

        # Check food
        eat = False
        if self.food and new_head == (self.food.position.x, self.food.position.z):
            eat = True

        # Self collision
        if not eat:
            if new_head in self.snake:
                if new_head == self.snake[-1]:
                    pass  # tail will move, allowed
                else:
                    self.game_over = True
                    return
        else:
            if new_head in self.snake:
                self.game_over = True
                return

        # Remove tail if not eating
        if not eat:
            old_tail = self.snake.pop()
            old_tail_entity = self.snake_entities[old_tail]
            old_tail_entity.destroy()
            del self.snake_entities[old_tail]

        # Add new head
        new_head_entity = Entity(model='cube', color=color.lime, scale=(1, 1, 1),
                                 position=(new_head[0], 0.5, new_head[1]))
        self.snake_entities[new_head] = new_head_entity
        self.snake.insert(0, new_head)

        # If eating, remove food, increase score, decrease step time
        if eat:
            if self.food:
                self.food.destroy()
                self.food = None
            self.score += 1
            self.step_time = max(SPEED_MIN, self.step_time - SPEED_INCREMENT)
            self.score_text.text = f"Score: {self.score}"
            self.spawn_food()

    def update(self):
        if self.game_over:
            return
        now = time.time()
        if now - self.last_step_time >= self.step_time:
            self.last_step_time = now
            self.move_snake()

    def restart(self):
        # Clean up entities
        for entity in self.snake_entities.values():
            entity.destroy()
        if self.food:
            self.food.destroy()
        # Reset state
        self.reset()
        self.build_snake()
        self.spawn_food()
        self.score_text.text = "Score: 0"

# Global game instance
game = None

def input(key):
    global game
    if game is None:
        return
    if game.game_over:
        if key == 'r':
            game.restart()
        return
    # Direction mapping
    if key in ('arrow_up', 'w', 'up'):
        new_dir = Vec2(0, 1)
    elif key in ('arrow_down', 's', 'down'):
        new_dir = Vec2(0, -1)
    elif key in ('arrow_left', 'a', 'left'):
        new_dir = Vec2(-1, 0)
    elif key in ('arrow_right', 'd', 'right'):
        new_dir = Vec2(1, 0)
    else:
        return
    # Prevent reverse
    if new_dir == -game.direction:
        return
    game.pending_direction = new_dir

# Initialize Ursina and game
app = Ursina()
game = SnakeGame()
app.run()
