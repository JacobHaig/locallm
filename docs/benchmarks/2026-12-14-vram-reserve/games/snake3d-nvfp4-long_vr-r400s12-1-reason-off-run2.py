from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_line_color = color.rgb(50, 110, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(100, 60, 30)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=2.5, color=color.red, enabled=False)


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = SPEED_START
        self.move_timer = 0
        score_text.text = 'Score: 0'
        game_over_text.enabled = False

        for e in list(scene()):
            if hasattr(e, 'tags') and 'snake' in e.tags:
                destroy(e)
            if hasattr(e, 'tags') and 'food' in e.tags:
                destroy(e)

        cx = GRID_SIZE // 2
        cy = GRID_SIZE // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            col = color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, y),
                color=col,
                shader=lit_with_shadows_shader
            )
            e.tags.add('snake')
            self.snake_entities.append(e)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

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
        self.food_pos = random.choice(free)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(*self.food_pos),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.tags.add('food')

    def set_direction(self, d):
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if (nx, ny) in self.snake:
            self.end_game()
            return

        ate = (nx, ny) == self.food_pos

        self.snake.insert(0, (nx, ny))

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
            destroy(self.food_entity)
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(0, -10, 0),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            e.tags.add('snake')
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = self.grid_to_world(*self.snake[i])
                e.color = color.rgb(0, 220, 50) if i == 0 else color.rgb(0, 150 + (i % 3) * 20, 0)
                e.enabled = True
            else:
                e.enabled = False


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.restart()


def update(dt):
    game.update(dt)


app.run()
