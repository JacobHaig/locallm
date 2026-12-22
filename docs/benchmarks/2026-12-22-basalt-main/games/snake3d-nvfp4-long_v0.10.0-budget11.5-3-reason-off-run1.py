from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.food = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START
        self.snake_entities = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.setup()

    def setup(self):
        self.create_board()
        self.create_walls()
        self.reset_game()

    def create_board(self):
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=color.from_hex('#2d5a27'),
            shader=lit_with_shadows_shader,
            receiver=True
        )
        for i in range(GRID_SIZE + 1):
            pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
            Entity(
                model='cube',
                scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
                position=(pos, -0.04, 0),
                color=color.from_hex('#3a7a33')
            )
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
                position=(0, -0.04, pos),
                color=color.from_hex('#3a7a33')
            )

    def create_walls(self):
        wall_color = color.from_hex('#8B4513')
        half = GRID_SIZE * CELL_SIZE / 2
        wall_h = 0.5
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
            position=(0, wall_h / 2, half + 0.1),
            color=wall_color,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
            position=(0, wall_h / 2, -half - 0.1),
            color=wall_color,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
            position=(half + 0.1, wall_h / 2, 0),
            color=wall_color,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
            position=(-half - 0.1, wall_h / 2, 0),
            color=wall_color,
            shader=lit_with_shadows_shader
        )

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.5, wz)

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None
        if self.score_text:
            destroy(self.score_text)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                col = color.from_hex('#00cc00')
            else:
                col = color.from_hex('#00aa00')
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=col,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score_display()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            self.food = random.choice(free_cells)
            pos = self.grid_to_world(*self.food)
            if self.food_entity:
                self.food_entity.position = pos
            else:
                self.food_entity = Entity(
                    model='cube',
                    position=pos,
                    scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                    color=color.red,
                    shader=lit_with_shadows_shader
                )

    def update_score_display(self):
        if self.score_text:
            self.score_text.text = f'Score: {self.score}'

    def show_game_over(self):
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.3, 0),
            origin=(0, 0),
            scale=3,
            color=color.red,
            font='Consolas'
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, 0.15, 0),
            origin=(0, 0),
            scale=1.5,
            color=color.white,
            font='Consolas'
        )

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in ('up', 'w'):
            if self.direction != Direction.down:
                self.next_direction = Direction.up
        elif key in ('down', 's'):
            if self.direction != Direction.up:
                self.next_direction = Direction.down
        elif key in ('left', 'a'):
            if self.direction != Direction.right:
                self.next_direction = Direction.left
        elif key in ('right', 'd'):
            if self.direction != Direction.left:
                self.next_direction = Direction.right

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]

        if self.direction == Direction.up:
            new_head = (head_x, head_z + 1)
        elif self.direction == Direction.down:
            new_head = (head_x, head_z - 1)
        elif self.direction == Direction.left:
            new_head = (head_x - 1, head_z)
        elif self.direction == Direction.right:
            new_head = (head_x + 1, head_z)

        nx, nz = new_head

        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.game_over = True
            self.show_game_over()
            return

        if new_head in self.snake[1:]:
            self.game_over = True
            self.show_game_over()
            return

        self.snake.insert(0, new_head)

        ate = False
        if self.food and new_head == self.food:
            self.score += 1
            ate = True
            self.move_interval = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.spawn_food()
            self.update_score_display()

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.from_hex('#00aa00'),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            self.snake_entities[i].position = pos
            if i == 0:
                self.snake_entities[i].color = color.from_hex('#00ff00')
                self.snake_entities[i].scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                shade = max(0, 170 - i * 3)
                self.snake_entities[i].color = color(0, shade, 0)
                self.snake_entities[i].scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.move_snake()

        if self.food_entity and not self.game_over:
            self.food_entity.rotation.y += time.dt * 90
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)


game = SnakeGame()

score_text = Text(
    text='Score: 0',
    position=(0, 0.45, 0),
    origin=(0, 0),
    scale=2,
    color=color.white,
    font='Consolas'
)

def update_score():
    score_text.text = f'Score: {game.score}'

def update():
    update_score()

app.run()
