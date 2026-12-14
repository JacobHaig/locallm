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
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        parent=grid_lines,
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.rgb(28, 100, 28)
    )
    Entity(
        model='cube',
        parent=grid_lines,
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.rgb(28, 100, 28)
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, half + 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
           position=(0, wall_height / 2, -half - 0.1), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=2, color=color.red)
speed_text = Text(text='', position=(0.85, 0.45), origin=(0.5, 0.5),
                  scale=1.2, color=color.yellow)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0

        game_over_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = ''

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            c = color.lerp(color.green, color.rgb(0, 180, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx, wz = grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.5, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\n\nPress R to restart'

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = (new_x, new_z) == self.food_pos

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake_entities)}'
            self.spawn_food()
        else:
            self.snake.pop()

        for i, e in enumerate(self.snake_entities):
            gx, gz = self.snake[i]
            wx, wz = grid_to_world(gx, gz)
            e.position = (wx, CELL_SIZE * 0.45, wz)

        while len(self.snake_entities) < len(self.snake):
            gx, gz = self.snake[-1]
            wx, wz = grid_to_world(gx, gz)
            idx = len(self.snake_entities)
            c = color.lerp(color.green, color.rgb(0, 180, 0), idx / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            ratio = i / max(len(self.snake_entities) - 1, 1)
            e.color = color.lerp(color.rgb(0, 220, 0), color.rgb(0, 100, 0), ratio)
            if i == 0:
                e.color = color.rgb(0, 255, 80)
                e.scale_y = CELL_SIZE * 0.95


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update(dt):
    game.update(dt)


app.run()
