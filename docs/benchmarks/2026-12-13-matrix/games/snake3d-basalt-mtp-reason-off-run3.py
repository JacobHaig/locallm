from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.003

# --- Scene setup ---
window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle
camera.position = (0, 22, -18)
camera.rotation = (45, 0, 0)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.dark_gray,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Grid lines for visual clarity
for i in range(GRID_SIZE + 1):
    offset = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(0.05, 0.12, GRID_SIZE * CELL_SIZE),
           position=(offset, 0.01, 0), color=color.gray(0.3))
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.05),
           position=(0, 0.01, offset), color=color.gray(0.3))

# Walls
wall_height = 0.5
wall_color = color.rgb(80, 80, 120)
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.2),
       position=(0, wall_height / 2, half), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.2),
       position=(0, wall_height / 2, -half), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.2),
       position=(half, wall_height / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.2),
       position=(-half, wall_height / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
instructions_text = Text(text='Arrow Keys / WASD to move | R to restart',
                         position=(-0.85, -0.45), scale=1.5, color=color.gray(0.7))

# --- Game state ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.snake_entities = []
        self.food_entity = None

        # Snake starts in the center, length 3, moving right
        cx = GRID_SIZE // 2
        cz = GRID_SIZE // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)  # (dx, dz)
        self.next_direction = (1, 0)

        # Create snake body entities
        for i, (x, z) in enumerate(self.snake):
            c = color.lime if i == 0 else color.green
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, z),
                color=c
            )
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.trigger_game_over()
            return
        pos = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(pos[0], pos[1]),
            color=color.red
        )
        self.food_pos = pos

    def set_direction(self, new_dir):
        # Prevent reversing
        if (new_dir[0] + self.direction[0] == 0 and new_dir[1] + self.direction[1] == 0):
            return
        self.next_direction = new_dir

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        # Apply direction
        self.direction = self.next_direction

        # Calculate new head position
        hx, hz = self.snake[0]
        nx = hx + self.direction[0]
        nz = hz + self.direction[1]

        # Wall collision
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.trigger_game_over()
            return

        # Self collision (ignore tail since it will move)
        new_head = (nx, nz)
        if new_head in self.snake[:-1]:
            self.trigger_game_over()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, self.speed - SPEED_INCREMENT)
            self.spawn_food()
            ate = True

        if not ate:
            self.snake.pop()

        # Update entities
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(self.snake[idx][0], self.snake[idx][1]),
                color=color.green
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            e.position = self.grid_to_world(self.snake[i][0], self.snake[i][1])
            e.color = color.lime if i == 0 else color.green

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt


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
        # Clear old entities
        for e in game.snake_entities:
            if e:
                destroy(e)
        if game.food_entity:
            destroy(game.food_entity)
        game.reset()


def update(dt):
    game.update(dt)


app.run()
