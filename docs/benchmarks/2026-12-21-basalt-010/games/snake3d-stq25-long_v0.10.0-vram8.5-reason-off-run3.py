from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

# Grid settings
GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_INIT_LENGTH = 3
BASE_SPEED = 0.18  # seconds per step
MIN_SPEED = 0.06
SPEED_DECREASE = 0.004  # decrease per food eaten

class SnakeGame:
    def __init__(self):
        self.app = Ursina()
        Window.title = '3D Snake'
        Window.borderless = False

        # Camera setup - angled view of the board
        camera.position = (GRID_SIZE / 2, GRID_SIZE * 0.9, GRID_SIZE * 1.1)
        camera.rotation = (35, 0, 0)
        camera.fov = 60

        # Lighting
        DirectionalLight(rotation=(50, -30, 0), color=color.white)
        AmbientLight(color=color.gray.dark)

        # Build the board
        self.board_objects = []
        self.build_board()

        # Build walls
        self.build_walls()

        # UI
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor_center=True)

        # Game state
        self.reset_game()

        # Start
        self.move_timer = 0
        self.app.run()

    def build_board(self):
        # Ground plane with grid pattern
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                tile_color = color.green.dark if (x + z) % 2 == 0 else color.green.darker
                tile = Entity(
                    model='cube',
                    position=(x * CELL_SIZE, -0.05, z * CELL_SIZE),
                    scale=(CELL_SIZE, 0.1, CELL_SIZE),
                    color=tile_color,
                    texture=None
                )
                self.board_objects.append(tile)

    def build_walls(self):
        wall_color = color.gray
        # Top and bottom walls
        for x in range(GRID_SIZE):
            Entity(model='cube', position=(x, 0.3, -1), scale=(1, 0.6, 0.2), color=wall_color)
            Entity(model='cube', position=(x, 0.3, GRID_SIZE), scale=(1, 0.6, 0.2), color=wall_color)
        # Left and right walls
        for z in range(GRID_SIZE):
            Entity(model='cube', position=(-1, 0.3, z), scale=(0.2, 0.6, 1), color=wall_color)
            Entity(model='cube', position=(GRID_SIZE, 0.3, z), scale=(0.2, 0.6, 1), color=wall_color)

    def reset_game(self):
        # Clear previous game objects
        if hasattr(self, 'snake_segments'):
            for seg in self.snake_segments:
                destroy(seg)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        # Initialize snake
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake_positions = [(start_x - i, start_z) for i in range(SNAKE_INIT_LENGTH)]
        self.direction = (1, 0)  # moving right
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.paused = False

        # Create snake visuals
        self.snake_segments = []
        for i, pos in enumerate(self.snake_positions):
            seg_color = color.green.lighter if i == 0 else color.green
            seg = Entity(
                model='cube',
                position=(pos[0], 0.5, pos[1]),
                scale=(0.9, 0.9, 0.9),
                color=seg_color
            )
            self.snake_segments.append(seg)

        # Spawn food
        self.spawn_food()

        # Reset UI
        self.score_text.text = 'Score: 0'
        self.game_over_text.text = ''

    def spawn_food(self):
        # Find free cells
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in self.snake_positions:
                    free_cells.append((x, z))

        if free_cells:
            self.food_pos = random.choice(free_cells)
            self.food_entity = Entity(
                model='cube',
                position=(self.food_pos[0], 0.5, self.food_pos[1]),
                scale=(0.8, 0.8, 0.8),
                color=color.red
            )
            # Animate food with a subtle bob
            self.food_entity.script = self.food_bob_script

    def food_bob_script(self):
        while True:
            if self.food_entity and self.food_entity.enabled:
                self.food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))
                self.food_entity.rotation_y += time.dt * 90
            yield()

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in ('up arrow', 'w'):
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif key in ('down arrow', 's'):
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif key in ('left arrow', 'a'):
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif key in ('right arrow', 'd'):
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)
        elif key == 'r':
            self.reset_game()

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

    def step(self):
        # Update direction
        self.direction = self.next_direction

        # Calculate new head position
        head = self.snake_positions[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
            new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        # Check self collision
        if new_head in self.snake_positions:
            self.end_game()
            return

        # Move snake
        self.snake_positions.insert(0, new_head)

        # Check food
        if new_head == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            # Speed up
            self.speed = max(MIN_SPEED, self.speed - SPEED_DECREASE)
            # Add new segment visual
            seg = Entity(
                model='cube',
                position=(self.snake_positions[-1][0], 0.5, self.snake_positions[-1][1]),
                scale=(0.9, 0.9, 0.9),
                color=color.green
            )
            self.snake_segments.append(seg)
            # Spawn new food
            destroy(self.food_entity)
            self.spawn_food()
        else:
            # Remove tail
            self.snake_positions.pop()

        # Update visuals
        for i, seg in enumerate(self.snake_segments):
            pos = self.snake_positions[i]
            seg.x = pos[0]
            seg.z = pos[1]
            # Head is brighter
            if i == 0:
                seg.color = color.green.lighter
            else:
                seg.color = color.green

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        # Flash the snake red
        for seg in self.snake_segments:
            seg.color = color.red


if __name__ == '__main__':
    game = SnakeGame()
