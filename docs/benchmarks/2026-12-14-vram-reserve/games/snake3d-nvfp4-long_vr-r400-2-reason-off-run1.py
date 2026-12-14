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

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.timer = 0
        self.occupied = set(self.snake)

        for i, (x, z) in enumerate(self.snake):
            shade = 0.3 if i == 0 else 0.5 - (i / len(self.snake)) * 0.2
            c = color.rgb(int(shade * 255), int(1.0 * 255), int(shade * 100))
            scale = 0.9 if i == 0 else 0.85
            e = Entity(
                model='cube',
                scale=(scale, scale, scale),
                position=self.grid_to_world(x, z),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.2f}'
        game_over_text.enabled = False
        self.spawn_food()

    def grid_to_world(self, x, z):
        wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE / 2, wz)

    def spawn_food(self):
        free_cells = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in self.occupied
        ]
        if not free_cells:
            self.end_game()
            return
        fx, fz = random.choice(free_cells)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=self.grid_to_world(fx, fz),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.y = 0.5
        self.food_pos = (fx, fz)

    def set_direction(self, d):
        if not self.game_over:
            self.next_direction = d

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.timer += dt
        if self.timer < self.speed:
            return
        self.timer = 0

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.occupied:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))
        self.occupied.add((new_x, new_z))

        ate = (new_x == self.food_pos[0] and new_z == self.food_pos[1])

        if ate:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.speed:.2f}'
            self.spawn_food()
        else:
            old = self.snake.pop()
            self.occupied.discard(old)

        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i] if i < len(self.snake_entities) else None
            if e is None:
                shade = 0.3 if i == 0 else 0.5 - (i / len(self.snake)) * 0.2
                c = color.rgb(int(shade * 255), int(1.0 * 255), int(shade * 100))
                scale = 0.9 if i == 0 else 0.85
                e = Entity(
                    model='cube',
                    scale=(scale, scale, scale),
                    position=self.grid_to_world(x, z),
                    color=c,
                    shader=lit_with_shadows_shader
                )
                self.snake_entities.append(e)
            e.position = self.grid_to_world(x, z)

        if self.food_entity and not self.game_over:
            self.food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2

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
        game.reset()

def update():
    game.update(time.dt)

app.run()
