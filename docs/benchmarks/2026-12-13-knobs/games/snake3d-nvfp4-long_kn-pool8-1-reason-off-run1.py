from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, sc in wall_positions:
    Entity(model='cube', position=pos, scale=sc, color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            wx = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(
                model='cube',
                scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                position=(wx, 0.01, wz),
                color=color.rgb(44, 105, 44),
                shader=lit_with_shadows_shader
            )

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake_entities = []
        self.game_over = False
        self.score = 0
        self.move_timer = 0
        self.current_speed = SPEED_START

        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake = [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)

        for i, (sx, sz) in enumerate(self.snake):
            wx = (sx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (sz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            if i == 0:
                col = color.rgb(0, 200, 0)
            else:
                col = color.rgb(0, 160, 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.35, wz),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.food = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.spawn_food()
        self.update_score()
        game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            pos = random.choice(free)
            wx = (pos[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (pos[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            self.food.position = (wx, CELL_SIZE * 0.35, wz)
            self.food_pos = pos
        else:
            self.food.position = (0, -100, 0)
            self.food_pos = None

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.current_speed:.3f}s'

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.current_speed = max(SPEED_MIN, self.current_speed - SPEED_INCREMENT)
            self.update_score()
            self.spawn_food()
            wx = (new_head[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (new_head[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.35, wz),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)
        else:
            self.snake.pop()

        for i, (sx, sz) in enumerate(self.snake):
            wx = (sx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (sz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            self.snake_entities[i].position = (wx, CELL_SIZE * 0.35, wz)
            if i == 0:
                self.snake_entities[i].color = color.rgb(0, 220, 0)
            else:
                self.snake_entities[i].color = color.rgb(0, 140 + (i % 3) * 20, 0)

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER!\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            for e in game.snake_entities:
                destroy(e)
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.current_speed:
        game.move_timer = 0
        game.step()


app.run()
