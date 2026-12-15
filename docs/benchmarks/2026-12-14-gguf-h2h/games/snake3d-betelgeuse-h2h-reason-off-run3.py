from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_START_LEN = 3
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

# Materials
snake_mat = Color(0.2, 0.8, 0.2)
snake_head_mat = Color(0.1, 0.6, 0.1)
food_mat = Color(1.0, 0.2, 0.2)
wall_mat = Color(0.5, 0.5, 0.5)
floor_mat = Color(0.15, 0.35, 0.15)
grid_mat = Color(0.1, 0.25, 0.1)

# Camera
camera.position = (GRID_SIZE * CELL_SIZE / 2, 22, GRID_SIZE * CELL_SIZE + 8)
camera.rotation = (55, 0, 0)
camera.fov = 60

# Floor
floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2),
    color=floor_mat,
    collider='box'
)

# Grid lines
for i in range(GRID_SIZE + 1):
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(i * CELL_SIZE, 0.01, GRID_SIZE * CELL_SIZE / 2),
        color=grid_mat
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(GRID_SIZE * CELL_SIZE / 2, 0.01, i * CELL_SIZE),
        color=grid_mat
    )

# Walls
wall_height = 1.0
wall_thickness = 0.3
walls = []

# Top wall
walls.append(Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(GRID_SIZE * CELL_SIZE / 2, wall_height / 2, -wall_thickness / 2),
    color=wall_mat,
    collider='box'
))
# Bottom wall
walls.append(Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(GRID_SIZE * CELL_SIZE / 2, wall_height / 2, GRID_SIZE * CELL_SIZE + wall_thickness / 2),
    color=wall_mat,
    collider='box'
))
# Left wall
walls.append(Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(-wall_thickness / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2),
    color=wall_mat,
    collider='box'
))
# Right wall
walls.append(Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE + wall_thickness / 2, wall_height / 2, GRID_SIZE * CELL_SIZE / 2),
    color=wall_mat,
    collider='box'
))

# Score display
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.yellow, origin=(-0.5, 0.5))

# Game over text
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5, color=color.white, origin='center', visible=False)

# Game state
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        self.snake_entities = []
        self.direction = (0, 1)  # (dx, dz) - moving in +z direction
        self.next_direction = (0, 1)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.speed = BASE_SPEED
        self.level = 1

        game_over_text.visible = False
        restart_text.visible = False

        # Initialize snake at center
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(SNAKE_START_LEN):
            self.snake.append((start_x, start_z - i))

        # Create snake entities
        for i, (x, z) in enumerate(self.snake):
            mat = snake_head_mat if i == 0 else snake_mat
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(x * CELL_SIZE + CELL_SIZE / 2, CELL_SIZE / 2, z * CELL_SIZE + CELL_SIZE / 2),
                color=mat
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free_cells = []
        occupied = set(self.snake)
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if free_cells:
            self.food = random.choice(free_cells)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=(self.food[0] * CELL_SIZE + CELL_SIZE / 2, CELL_SIZE / 2 + 0.1, self.food[1] * CELL_SIZE + CELL_SIZE / 2),
                color=food_mat
            )
            # Add rotation animation
            self.food_entity.rotation_y = 0

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.level}'

    def change_direction(self, new_dir):
        # Prevent reversing into yourself
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        # Calculate new head position
        head_x, head_z = self.snake[0]
        new_x = head_x + self.direction[0]
        new_z = head_z + self.direction[1]

        # Check wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (exclude tail which will move)
        new_head = (new_x, new_z)
        if new_head in self.snake[1:]:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food:
            self.score += 10
            ate = True
            # Increase speed
            self.speed = min(BASE_SPEED + self.score * SPEED_INCREMENT / 10, MAX_SPEED)
            self.level = int((self.speed - BASE_SPEED) / SPEED_INCREMENT) + 1
            self.update_score()
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update entities
        self.update_entities()

    def update_entities(self):
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=snake_mat
            )
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = (x * CELL_SIZE + CELL_SIZE / 2, CELL_SIZE / 2, z * CELL_SIZE + CELL_SIZE / 2)
            if i == 0:
                e.color = snake_head_mat
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                e.color = snake_mat
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.visible = True

game = Game()

def update():
    if game.game_over:
        return

    # Rotate food
    if game.food_entity:
        game.food_entity.rotation_y += time.dt * 90
        game.food_entity.y = CELL_SIZE / 2 + 0.1 + sin(time.time() * 3) * 0.1

    game.move_timer += time.dt
    if game.move_timer >= 1.0 / game.speed:
        game.move_timer = 0
        game.step()

def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        # Destroy existing entities
        for e in game.snake_entities:
            destroy(e)
        if game.food_entity:
            destroy(game.food_entity)
        game.reset()

app.run()
