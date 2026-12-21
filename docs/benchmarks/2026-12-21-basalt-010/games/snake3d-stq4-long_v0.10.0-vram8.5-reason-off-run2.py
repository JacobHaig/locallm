from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BODY_COLOR = color.green
HEAD_COLOR = color.dark green

camera.position = (0, 25, -20)
camera.rotation = (55, 0, 0)

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
    'w': Vec3(0, 0, 1),
    's': Vec3(0, 0, -1),
    'a': Vec3(-1, 0, 0),
    'd': Vec3(1, 0, 0),
}

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = Vec3(0, 0, 1)
        self.next_direction = Vec3(0, 0, 1)
        self.food_pos = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.snake_entities = []
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.speed_text = None
        self.setup_board()
        self.reset_game()

    def setup_board(self):
        # Ground
        self.ground = Entity(
            model='plane',
            scale=(GRID_SIZE, 1, GRID_SIZE),
            position=(0, -0.5, 0),
            color=color.dark_gray,
            texture='white_cube',
            texture_scale=(GRID_SIZE, GRID_SIZE)
        )

        # Grid lines
        for i in range(-GRID_SIZE // 2, GRID_SIZE // 2 + 1):
            Entity(
                model='cube',
                scale=(GRID_SIZE, 0.01, 0.02),
                position=(0, 0, i * CELL_SIZE),
                color=color.gray
            )
            Entity(
                model='cube',
                scale=(0.02, 0.01, GRID_SIZE),
                position=(i * CELL_SIZE, 0, 0),
                color=color.gray
            )

        # Walls
        wall_height = 0.5
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        # North wall
        Entity(
            model='cube',
            scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2 - 0.5, half),
            color=color.gray
        )
        # South wall
        Entity(
            model='cube',
            scale=(GRID_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2 - 0.5, -half),
            color=color.gray
        )
        # East wall
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness * 2),
            position=(half, wall_height / 2 - 0.5, 0),
            color=color.gray
        )
        # West wall
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE + wall_thickness * 2),
            position=(-half, wall_height / 2 - 0.5, 0),
            color=color.gray
        )

        # Score text
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )

        # Speed text
        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.yellow
        )

        # Game over text
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=3,
            color=color.red,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )

        # Restart text
        self.restart_text = Text(
            text='',
            position=(0, -0.1),
            scale=2,
            color=color.white,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )

    def grid_to_world(self, gx, gz):
        """Convert grid coordinates to world position."""
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return (wx, 0, wz)

    def reset_game(self):
        # Clear existing snake entities
        for ent in self.snake_entities:
            destroy(ent)
        self.snake_entities = []

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        # Initialize snake at center
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake = [
            (start_x, start_z),
            (start_x, start_z - 1),
            (start_x, start_z - 2),
        ]

        self.direction = Vec3(0, 0, 1)
        self.next_direction = Vec3(0, 0, 1)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_speed = 0.2

        self.game_over_text.text = ''
        self.restart_text.text = ''

        self.spawn_food()
        self.update_snake_visuals()
        self.update_score()

    def spawn_food(self):
        """Spawn food at a random free cell."""
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            # Player wins - all cells filled
            self.game_over = True
            self.game_over_text.text = 'YOU WIN!'
            self.restart_text.text = 'Press R to restart'
            return

        self.food_pos = random.choice(free_cells)
        world_pos = self.grid_to_world(*self.food_pos)

        if self.food_entity:
            self.food_entity.position = world_pos
            self.food_entity.position = (world_pos[0], 0.3, world_pos[2])
        else:
            self.food_entity = Entity(
                model='cube',
                scale=(0.7, 0.7, 0.7),
                position=(world_pos[0], 0.3, world_pos[2]),
                color=color.red
            )

    def update_snake_visuals(self):
        """Update or create snake body entities."""
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            ent = Entity(
                model='cube',
                scale=(0.85, 0.85, 0.85),
                color=BODY_COLOR
            )
            self.snake_entities.append(ent)

        # Remove entities beyond snake length
        while len(self.snake_entities) > len(self.snake):
            ent = self.snake_entities.pop()
            destroy(ent)

        # Update positions and colors
        for i, (gx, gz) in enumerate(self.snake):
            world_pos = self.grid_to_world(gx, gz)
            ent = self.snake_entities[i]
            if i == 0:
                ent.position = (world_pos[0], 0.4, world_pos[2])
                ent.color = color.cyan
                ent.scale = (0.9, 0.9, 0.9)
            else:
                ent.position = (world_pos[0], 0.3, world_pos[2])
                # Gradient from green to dark green
                t = i / max(len(self.snake) - 1, 1)
                r = 0
                g = 0.8 - t * 0.5
                b = 0
                ent.color = Color(r, g, b)
                ent.scale = (0.85 - t * 0.2, 0.85 - t * 0.2, 0.85 - t * 0.2)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'
        speed_level = int((self.base_speed - 0.05) / 0.015) + 1
        self.speed_text.text = f'Speed: {speed_level}'

    def get_speed(self):
        """Get current move interval based on score."""
        speed = self.base_speed - self.score * 0.003
        return max(0.05, speed)

    def move(self):
        """Move the snake one step."""
        if self.game_over:
            return

        self.direction = self.next_direction

        # Get current head position
        head_x, head_z = self.snake[0]

        # Calculate new head position
        new_x = head_x + int(self.direction.x)
        new_z = head_z + int(self.direction.z)

        # Check wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (not including tail which will move)
        new_head = (new_x, new_z)
        if new_head in self.snake[:-1]:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food_pos:
            self.score += 10
            self.update_score()
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = f'Final Score: {self.score}\nPress R to restart'

        # Flash the head red
        if self.snake_entities:
            self.snake_entities[0].color = color.red

    def input(self, key):
        if key in Direction and not self.game_over:
            new_dir = Direction[key]
            # Prevent reversing direction
            if (new_dir.x != -self.direction.x or new_dir.z != -self.direction.z):
                self.next_direction = new_dir

        if key == 'r':
            self.reset_game()

    def update(self, time_delta):
        if self.game_over:
            return

        self.move_timer += time_delta
        speed = self.get_speed()

        if self.move_timer >= speed:
            self.move_timer = 0
            self.move()

        # Rotate food for visual effect
        if self.food_entity:
            self.food_entity.rotation_y += 90 * time_delta
            self.food_entity.position = (
                self.food_entity.position.x,
                0.3 + 0.1 * sin(time.time() * 3),
                self.food_entity.position.z
            )


game = SnakeGame()

def update():
    game.update(time.dt)

def input(key):
    game.input(key)

app.run()
