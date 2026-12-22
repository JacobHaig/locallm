from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
GRID_LINE_COLOR = color.rgb(20, 60, 20)

base_speed = 0.18
min_speed = 0.06
speed_increment = 0.004

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = base_speed
        self.snake_entities = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.setup()

    def setup(self):
        self.create_board()
        self.create_camera()
        self.create_ui()
        self.init_game()

    def create_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )

        half = GRID_SIZE * CELL_SIZE / 2

        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, pos),
                color=GRID_LINE_COLOR
            )
            Entity(
                model='cube',
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(pos, 0.01, 0),
                color=GRID_LINE_COLOR
            )

        wall_height = 0.5
        wall_thickness = 0.2

        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2, -half - wall_thickness / 2),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2, half + wall_thickness / 2),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
            position=(-half - wall_thickness / 2, wall_height / 2, 0),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        )
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
            position=(half + wall_thickness / 2, wall_height / 2, 0),
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        )

    def create_camera(self):
        Camera(
            position=(0, 22, 18),
            rotation=(-55, 0, 0),
            fov=50
        )

    def create_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=1.5,
            color=color.white,
            background=True
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=2.5,
            color=color.red,
            origin=(0, 0),
            background=True
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.1),
            scale=1.5,
            color=color.yellow,
            origin=(0, 0),
            background=True
        )

    def grid_to_world(self, gx, gy):
        half = GRID_SIZE * CELL_SIZE / 2
        wx = -half + gx * CELL_SIZE + CELL_SIZE / 2
        wz = -half + gy * CELL_SIZE + CELL_SIZE / 2
        return (wx, wz)

    def init_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        cx = GRID_SIZE // 2
        cy = GRID_SIZE // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = base_speed

        self.game_over_text.text = ''
        self.restart_text.text = ''
        self.score_text.text = f'Score: {self.score}'

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            c = color.lime if i == 0 else color.green
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        wx, wz = self.grid_to_world(*self.food)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader,
            rotation=(0, 45, 0)
        )

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.restart_text.text = 'Press R to restart'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)

    def update(self, time):
        if self.game_over:
            return

        self.move_timer += time
        if self.move_timer < self.current_speed:
            return

        self.move_timer = 0
        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_y))

        ate = False
        if (new_x, new_y) == self.food:
            self.score += 1
            ate = True
            self.score_text.text = f'Score: {self.score}'
            self.current_speed = max(min_speed, base_speed - self.score * speed_increment)

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(0, -10, 0),
                color=color.green,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            e = self.snake_entities[i]
            e.position = (wx, CELL_SIZE * 0.45, wz)
            if i == 0:
                e.color = color.lime
            else:
                e.color = color.green

        if ate:
            self.spawn_food()

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.init_game()
            return

        if key in ('up', 'w'):
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif key in ('down', 's'):
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif key in ('left', 'a'):
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif key in ('right', 'd'):
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)


game = SnakeGame()

def update():
    game.update(time.dt)

def input(key):
    game.input(key)

app.run()
