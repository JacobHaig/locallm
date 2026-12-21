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
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)

base_speed = 0.18
min_speed = 0.06
speed_increment = 0.004

class Game:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake_objects = []
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = base_speed
        self.move_timer = 0
        self.food = None
        self.food_entity = None

        for obj in self.snake_objects:
            destroy(obj)
        self.snake_objects = []

        if food_entity:
            destroy(food_entity)
        self.food = None
        self.food_entity = None

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        speed_text.text = ''

        self.spawn_food()
        self.build_snake_visuals()

    def build_snake_visuals(self):
        for i, (x, y) in enumerate(self.snake):
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wy = (y - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            cube = Entity(
                model='cube',
                position=(wx, 0.5, wy),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_objects.append(cube)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        self.food = random.choice(free)
        wx = (self.food[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wy = (self.food[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            position=(wx, 0.5, wy),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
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
            score_text.text = f'Score: {self.score}'
            self.speed = max(min_speed, base_speed - self.score * speed_increment)
            speed_text.text = f'Speed: {self.speed:.2f}s'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_objects) < len(self.snake):
            i = len(self.snake_objects)
            cube = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=SNAKE_COLOR,
                shader=lit_with_shadows_shader
            )
            self.snake_objects.append(cube)

        for i, (x, y) in enumerate(self.snake):
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wy = (y - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            self.snake_objects[i].position = (wx, 0.5, wy)
            if i == 0:
                self.snake_objects[i].color = SNAKE_HEAD_COLOR
            else:
                self.snake_objects[i].color = SNAKE_COLOR

        if self.food_entity and self.food:
            wx = (self.food[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wy = (self.food[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            self.food_entity.position = (wx, 0.5, wy)


def build_board():
    floor = Entity(
        model='cube',
        position=(0, -0.05, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=FLOOR_COLOR,
        shader=lit_with_shadows_shader
    )

    wall_height = 1.0
    wall_thickness = 0.3
    half = GRID_SIZE * CELL_SIZE / 2

    for pos, scale in [
        ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
        ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ]:
        Entity(
            model='cube',
            position=pos,
            scale=scale,
            color=WALL_COLOR,
            shader=lit_with_shadows_shader
        )

    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if (x + y) % 2 == 0:
                wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
                wy = (y - GRID_SIZE // 2 + 0.5) * CELL_SIZE
                Entity(
                    model='cube',
                    position=(wx, 0.01, wy),
                    scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    color=color.rgb(40, 100, 40),
                    shader=lit_with_shadows_shader
                )


def setup_camera():
    cam = Entity(
        position=(0, 22, 18),
        rotation=(50, 0, 0)
    )
    camera = EditorCamera()
    destroy(camera)
    camera = EditorCamera()
    destroy(camera)

    scene.main_camera.position = (0, 22, 18)
    scene.main_camera.rotation = (50, 0, 0)


def setup_lighting():
    DirectionalLight(
        position=(10, 20, 10),
        rotation=(50, -30, 0),
        shadows=True
    )
    AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


build_board()
setup_lighting()

scene.main_camera.position = (0, 22, 18)
scene.main_camera.rotation = (50, 0, 0)
scene.main_camera.fov = 50

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.yellow
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    origin=(0, 0),
    scale=3,
    color=color.red,
    enabled=False
)

instructions = Text(
    text='Arrow keys / WASD to move',
    position=(-0.85, -0.45),
    scale=1.2,
    color=color.rgb(200, 200, 200)
)

game = Game()


def update(dt):
    game.update(dt)


app.run()
