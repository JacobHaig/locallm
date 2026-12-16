from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_START_LEN = 3
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (10, 22, -10)
camera.rotation = (55, 0, 0)
camera.fov = 50

Direction3D = Vec3

class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.direction = Direction3D(1, 0, 0)
        self.next_direction = Direction3D(1, 0, 0)
        self.food_pos = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.snake_entities = []
        self.wall_entities = []
        self.grid_entities = []
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.init_board()
        self.init_ui()
        self.reset_game()

    def init_board(self):
        # Ground
        ground = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=color.rgb(34, 85, 34),
            collider='box'
        )

        # Grid lines
        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE // 2) * CELL_SIZE
            # Horizontal lines
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, pos),
                color=color.rgb(50, 120, 50)
            )
            # Vertical lines
            Entity(
                model='cube',
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(pos, 0.01, 0),
                color=color.rgb(50, 120, 50)
            )

        # Walls
        wall_color = color.rgb(100, 100, 120)
        wall_height = 1.0
        half = GRID_SIZE * CELL_SIZE / 2

        # North wall
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.3),
            position=(0, wall_height / 2, half + 0.15),
            color=wall_color
        )
        # South wall
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.3),
            position=(0, wall_height / 2, -half - 0.15),
            color=wall_color
        )
        # East wall
        Entity(
            model='cube',
            scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
            position=(half + 0.15, wall_height / 2, 0),
            color=wall_color
        )
        # West wall
        Entity(
            model='cube',
            scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.5),
            position=(-half - 0.15, wall_height / 2, 0),
            color=wall_color
        )

    def init_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            origin=(-0.5, 0.5)
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.1),
            scale=4,
            color=color.red,
            origin=(0, 0)
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.1),
            scale=2,
            color=color.yellow,
            origin=(0, 0)
        )

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.5, wz)

    def reset_game(self):
        # Clear existing snake entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        # Clear food
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake.clear()
        self.score = 0
        self.game_over = False
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.direction = Direction3D(1, 0, 0)
        self.next_direction = Direction3D(1, 0, 0)

        self.game_over_text.text = ''
        self.restart_text.text = ''
        self.score_text.text = 'Score: 0'

        # Start position in center
        start_gx = GRID_SIZE // 2
        start_gz = GRID_SIZE // 2

        for i in range(SNAKE_START_LEN):
            gx = start_gx - i
            gz = start_gz
            self.snake.append((gx, gz))
            self.create_snake_segment(gx, gz, i == 0)

        self.spawn_food()

    def create_snake_segment(self, gx, gz, is_head):
        pos = self.grid_to_world(gx, gz)
        if is_head:
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 200, 50)
            )
        else:
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, 160, 40)
            )
        self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for gx in range(GRID_SIZE):
            for gz in range(GRID_SIZE):
                if (gx, gz) not in occupied:
                    free_cells.append((gx, gz))

        if not free_cells:
            self.trigger_game_over()
            return

        self.food_pos = random.choice(free_cells)
        pos = self.grid_to_world(*self.food_pos)

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=pos,
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.rgb(255, 50, 50)
        )

    def trigger_game_over(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'

    def update(self, time_delta):
        if self.game_over:
            return

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += 90 * time_delta
            self.food_entity.y = 0.5 + 0.15 * sin(time.time() * 3)

        self.move_timer += time_delta

        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_gx, head_gz = self.snake[0]
        new_gx = head_gx + int(self.direction.x)
        new_gz = head_gz + int(self.direction.z)

        # Wall collision
        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            self.trigger_game_over()
            return

        # Self collision (check against all except tail which will move)
        new_pos = (new_gx, new_gz)
        # The tail will be removed unless we eat, so check against body minus last
        body_to_check = self.snake[:-1] if new_pos != self.food_pos else self.snake
        if new_pos in body_to_check:
            self.trigger_game_over()
            return

        # Move snake
        self.snake.insert(0, (new_gx, new_gz))

        # Check food
        ate = False
        if (new_gx, new_gz) == self.food_pos:
            ate = True
            self.score += 10
            self.score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, self.speed - SPEED_INCREMENT)
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_snake_visuals()

    def update_snake_visuals(self):
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            # Need to add one
            idx = len(self.snake_entities)
            gx, gz = self.snake[idx]
            self.create_snake_segment(gx, gz, idx == 0)

        # Remove excess if snake shrank (shouldn't happen but safety)
        while len(self.snake_entities) > len(self.snake):
            e = self.snake_entities.pop()
            destroy(e)

        # Update positions and colors
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            e = self.snake_entities[i]
            e.position = pos
            if i == 0:
                e.color = color.rgb(0, 220, 60)
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                # Gradient along body
                t = i / max(len(self.snake) - 1, 1)
                r = int(0 + t * 20)
                g = int(180 - t * 80)
                b = int(40 - t * 20)
                e.color = color.rgb(r, g, b)
                e.scale = (CELL_SIZE * (0.85 - t * 0.15), CELL_SIZE * (0.85 - t * 0.15), CELL_SIZE * (0.85 - t * 0.15))

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in ('up arrow', 'w'):
            if self.direction != Direction3D(0, 0, -1):
                self.next_direction = Direction3D(0, 0, 1)
        elif key in ('down arrow', 's'):
            if self.direction != Direction3D(0, 0, 1):
                self.next_direction = Direction3D(0, 0, -1)
        elif key in ('left arrow', 'a'):
            if self.direction != Direction3D(-1, 0, 0):
                self.next_direction = Direction3D(1, 0, 0)
        elif key in ('right arrow', 'd'):
            if self.direction != Direction3D(1, 0, 0):
                self.next_direction = Direction3D(-1, 0, 0)


game = SnakeGame()

app.run()
