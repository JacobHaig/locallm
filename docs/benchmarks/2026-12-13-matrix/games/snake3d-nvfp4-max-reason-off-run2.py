from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a6b33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.food_entity = None
        self.food_pos = None
        self.spawn_food()
        self.update_visuals()
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if free:
            self.food_pos = random.choice(free)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=self.grid_to_world(*self.food_pos),
                color=color.red,
                shader=lit_with_shadows_shader
            )
            self.food_entity.y = 0.35

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (gx, gy) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00cc44')
                sc = CELL_SIZE * 0.9
            else:
                col = color.from_hex('#009933')
                sc = CELL_SIZE * 0.8
            e = Entity(
                model='cube',
                scale=(sc, sc, sc),
                position=self.grid_to_world(gx, gy),
                color=col,
                shader=lit_with_shadows_shader
            )
            e.y = 0.4
            self.snake_entities.append(e)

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

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.score + 1}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#660000')


game = SnakeGame()


def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


app.run()
