from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (10, 22, 28)
camera.rotation = (40, 0, 0)

Direction = Vec3

class SnakeSegment(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.green,
            scale=(0.9, 0.9, 0.9),
            position=(position[0], 0.45, position[1]),
            **kwargs
        )

class Food(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.red,
            scale=(0.8, 0.8, 0.8),
            position=(position[0], 0.4, position[1]),
            **kwargs
        )
        self.base_y = 0.4
        self.time_elapsed = 0

    def update(self, time_elapsed):
        self.time_elapsed += time_elapsed
        self.y = self.base_y + 0.15 * abs(sin(self.time_elapsed * 3))
        self.rotation_y += time_elapsed * 90

class Wall(Entity):
    def __init__(self, position=(0, 0, 0), scale_val=(1, 1, 1), **kwargs):
        super().__init__(
            model='cube',
            color=color.gray,
            position=position,
            scale=scale_val,
            **kwargs
        )

class Game:
    def __init__(self):
        self.entities = []
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.start()

    def start(self):
        self.clear()
        self.game_over = False
        self.score = 0
        self.move_timer = 0
        self.current_speed = SPEED_START
        self.direction = Direction(1, 0)
        self.next_direction = Direction(1, 0)
        self.snake = []
        self.food = None

        self.create_board()
        self.create_walls()
        self.create_ui()

        start_pos = (GRID_SIZE // 2, GRID_SIZE // 2)
        for i in range(3):
            seg = SnakeSegment((start_pos[0] - i, start_pos[1]))
            self.snake.append((start_pos[0] - i, start_pos[1]))
            self.entities.append(seg)

        self.spawn_food()

    def clear(self):
        for e in self.entities:
            if e:
                destroy(e)
        self.entities = []

    def create_board(self):
        board = Entity(
            model='cube',
            texture='white_cube',
            color=color.from_hex('#2d5a27'),
            position=(GRID_SIZE // 2 - 0.5, -0.05, GRID_SIZE // 2 - 0.5),
            scale=(GRID_SIZE + 2, 0.1, GRID_SIZE + 2)
        )
        self.entities.append(board)

        # Grid lines
        for i in range(GRID_SIZE + 1):
            line_h = Entity(
                model='cube',
                color=color.from_hex('#1a3d15'),
                position=(GRID_SIZE // 2 - 0.5, 0.01, i - 0.5),
                scale=(GRID_SIZE + 1, 0.01, 0.03)
            )
            line_v = Entity(
                model='cube',
                color=color.from_hex('#1a3d15'),
                position=(i - 0.5, 0.01, GRID_SIZE // 2 - 0.5),
                scale=(0.03, 0.01, GRID_SIZE + 1)
            )
            self.entities.append(line_h)
            self.entities.append(line_v)

    def create_walls(self):
        wall_height = 0.8
        wall_thickness = 0.3
        # Top wall
        w = Wall(
            position=(GRID_SIZE // 2 - 0.5, wall_height / 2, -1),
            scale_val=(GRID_SIZE + 1, wall_height, wall_thickness),
            color=color.from_hex('#4a4a4a')
        )
        # Bottom wall
        w2 = Wall(
            position=(GRID_SIZE // 2 - 0.5, wall_height / 2, GRID_SIZE),
            scale_val=(GRID_SIZE + 1, wall_height, wall_thickness),
            color=color.from_hex('#4a4a4a')
        )
        # Left wall
        w3 = Wall(
            position=(-1, wall_height / 2, GRID_SIZE // 2 - 0.5),
            scale_val=(wall_thickness, wall_height, GRID_SIZE + 1),
            color=color.from_hex('#4a4a4a')
        )
        # Right wall
        w4 = Wall(
            position=(GRID_SIZE, wall_height / 2, GRID_SIZE // 2 - 0.5),
            scale_val=(wall_thickness, wall_height, GRID_SIZE + 1),
            color=color.from_hex('#4a4a4a')
        )
        self.entities.extend([w, w2, w3, w4])

    def create_ui(self):
        self.score_text = Text(
            text=f'Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.1),
            scale=4,
            color=color.red,
            origin=(0, 0),
            enabled=False
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            scale=2,
            color=color.yellow,
            origin=(0, 0),
            enabled=False
        )
        self.entities.extend([self.score_text, self.game_over_text, self.restart_text])

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            pos = random.choice(free_cells)
            self.food = Food(pos)
            self.entities.append(self.food)

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.start()
            return

        if key in ('up', 'w'):
            if self.direction != Direction(0, 1):
                self.next_direction = Direction(0, -1)
        elif key in ('down', 's'):
            if self.direction != Direction(0, -1):
                self.next_direction = Direction(0, 1)
        elif key in ('left', 'a'):
            if self.direction != Direction(1, 0):
                self.next_direction = Direction(-1, 0)
        elif key in ('right', 'd'):
            if self.direction != Direction(-1, 0):
                self.next_direction = Direction(1, 0)

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.move_snake()

    def move_snake(self):
        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction.x, head[1] + self.direction.z)

        # Check wall collision
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        # Check self collision
        if new_head in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if self.food and new_head == (int(self.food.x), int(self.food.z)):
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
            # Add new segment visual
            tail = self.snake[-1]
            seg = SnakeSegment(tail)
            self.entities.append(seg)
            # Speed up
            self.current_speed = max(SPEED_MIN, self.current_speed - SPEED_INCREMENT)
        else:
            # Remove tail
            removed = self.snake.pop()
            # Find and remove the tail segment entity
            for e in self.entities:
                if isinstance(e, SnakeSegment):
                    if int(e.x) == removed[0] and int(e.z) == removed[1]:
                        destroy(e)
                        self.entities.remove(e)
                        break

        # Update segment positions
        seg_index = 0
        for e in self.entities:
            if isinstance(e, SnakeSegment):
                if seg_index < len(self.snake):
                    pos = self.snake[seg_index]
                    e.x = pos[0]
                    e.z = pos[1]
                    if seg_index == 0:
                        e.color = color.from_hex('#00cc00')
                        e.scale = (0.95, 0.95, 0.95)
                    else:
                        e.color = color.from_hex('#00aa00')
                        e.scale = (0.85, 0.85, 0.85)
                    seg_index += 1

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.game_over_text.enabled = True
        self.restart_text.enabled = True
        # Flash snake red
        for e in self.entities:
            if isinstance(e, SnakeSegment):
                e.color = color.red


game = Game()


def update():
    game.update()


app.run()
