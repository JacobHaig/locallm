from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight('directional light', direction=(-1, -2, 1), shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a32')
    )
    v = Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a32')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz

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

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.speed = BASE_SPEED
        self.grow_pending = 0

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = ''

        self.create_snake_visuals()
        self.spawn_food()

    def create_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                    position=(wx, CELL_SIZE * 0.35, wz),
                    color=color.from_hex('#00cc44'),
                    shader=lit_with_shadows_shader,
                    collider='box'
                )
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                c = color.from_hex('#00cc44')
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                    position=(wx, CELL_SIZE * 0.3, wz),
                    color=color.rgb(int(c[0] * shade * 255), int(c[1] * shade * 255), int(c[2] * shade * 255)),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        gx, gz = random.choice(free)
        wx, wz = grid_to_world(gx, gz)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.time() * 90 % 360 - (time.time() - dt) * 90 % 360
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.time() * 3))

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_pos = (new_x, new_z)
        if new_pos in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_pos)

        ate = False
        if self.food_entity:
            fx, fz = grid_to_world(*new_pos)
            if abs(fx - self.food_entity.x) < 0.1 and abs(fz - self.food_entity.z) < 0.1:
                ate = True

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                    position=(wx, CELL_SIZE * 0.35, wz),
                    color=color.from_hex('#00cc44'),
                    shader=lit_with_shadows_shader
                )
                # Eyes
                eye_offset_x = 0.2
                eye_offset_z = 0.2
                dx, dz = self.direction
                if dx == 1:
                    ex1, ez1 = wx + 0.3, wz + 0.2
                    ex2, ez2 = wx + 0.3, wz - 0.2
                elif dx == -1:
                    ex1, ez1 = wx - 0.3, wz + 0.2
                    ex2, ez2 = wx - 0.3, wz - 0.2
                elif dz == 1:
                    ex1, ez1 = wx + 0.2, wz + 0.3
                    ex2, ez2 = wx - 0.2, wz + 0.3
                else:
                    ex1, ez1 = wx + 0.2, wz - 0.3
                    ex2, ez2 = wx - 0.2, wz - 0.3
                Entity(model='sphere', scale=0.15, position=(ex1, CELL_SIZE * 0.5, ez1), color=color.white)
                Entity(model='sphere', scale=0.15, position=(ex2, CELL_SIZE * 0.5, ez2), color=color.white)
            else:
                shade = max(0.3, 1.0 - i * 0.015)
                c = color.from_hex('#00cc44')
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                    position=(wx, CELL_SIZE * 0.3, wz),
                    color=color.rgb(int(c[0] * shade * 255), int(c[1] * shade * 255), int(c[2] * shade * 255)),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(e)

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update():
    game.update(time.dt)

app.run()
