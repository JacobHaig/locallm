from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

board_parent = Entity()

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 0.5, GRID_SIZE * CELL_SIZE),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, -0.2, 0),
        scale=(0.05, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#3a7a33')
    )
    Entity(
        model='cube',
        position=(0, -0.2, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.05),
        color=color.from_hex('#3a7a33')
    )

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            wx = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            Entity(
                model='cube',
                position=(wx, -0.24, wz),
                scale=(CELL_SIZE, 0.01, CELL_SIZE),
                color=color.from_hex('#265222')
            )

wall_color = color.from_hex('#8B4513')
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', position=(0, wall_height / 2 - 0.5, half), scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half), scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half, wall_height / 2 - 0.5, 0), scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half, wall_height / 2 - 0.5, 0), scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.light_gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0), enabled=False)
instructions_text = Text(text='Arrow Keys / WASD to move | R to restart', position=(0, -0.45), scale=1.2, color=color.gray, origin=(0, 0))

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0
        self.grow_pending = 0

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

        for i, (x, z) in enumerate(self.snake):
            self._create_snake_segment(x, z, i)

        self.spawn_food()

    def _create_snake_segment(self, x, z, index):
        wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE

        if index == 0:
            col = color.from_hex('#00cc44')
            scale_mult = 1.0
        else:
            t = min(index / 30.0, 1.0)
            col = color.lerp(color.from_hex('#00cc44'), color.from_hex('#006622'), t)
            scale_mult = 0.85

        e = Entity(
            model='cube',
            position=(wx, 0.1, wz),
            scale=(CELL_SIZE * scale_mult, CELL_SIZE * scale_mult, CELL_SIZE * scale_mult),
            color=col,
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            self.end_game()
            return

        fx, fz = random.choice(free_cells)
        wx = (fx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (fz - GRID_SIZE / 2 + 0.5) * CELL_SIZE

        self.food_entity = Entity(
            model='cube',
            position=(wx, 0.3, wz),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_position = (fx, fz)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#666666')
        if self.food_entity:
            self.food_entity.color = color.from_hex('#666666')

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.3 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        if self.move_timer >= 1.0 / self.speed:
            self.move_timer = 0
            self._step()

    def _step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if self.food_entity and new_head == self.food_position:
            ate = True
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            speed_text.text = f'Speed: {int((self.speed - INITIAL_SPEED) / SPEED_INCREMENT) + 1}'
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()

        if not ate:
            self.snake.pop()

        self._update_visuals()

    def _update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            x, z = self.snake[idx]
            self._create_snake_segment(x, z, idx)

        while len(self.snake_entities) > len(self.snake):
            e = self.snake_entities.pop()
            destroy(e)

        for i, (x, z) in enumerate(self.snake):
            wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            wz = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
            self.snake_entities[i].x = wx
            self.snake_entities[i].z = wz

            if i == 0:
                self.snake_entities[i].color = color.from_hex('#00ff55')
            else:
                t = min(i / 30.0, 1.0)
                self.snake_entities[i].color = color.lerp(color.from_hex('#00cc44'), color.from_hex('#006622'), t)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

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
