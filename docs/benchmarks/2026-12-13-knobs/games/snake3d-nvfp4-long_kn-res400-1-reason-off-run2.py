from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        y=0.01,
        x=pos,
        parent=grid_lines,
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        y=0.01,
        z=pos,
        parent=grid_lines,
        color=color.from_hex('#1a3a1a')
    )

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       y=wall_height / 2, z=half + 0.15, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       y=wall_height / 2, z=-half - 0.15, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       y=wall_height / 2, x=half + 0.15, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       y=wall_height / 2, x=-half - 0.15, color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return x, z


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
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.grow_pending = 0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                           position=(wx, CELL_SIZE * 0.35, wz),
                           color=color.from_hex('#00cc44'),
                           shader=lit_with_shadows_shader)
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                c = color.from_hex('#00cc44')
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                           position=(wx, CELL_SIZE * 0.3, wz),
                           color=color.rgb(int(c.color.r * shade * 255),
                                           int(c.color.g * shade * 255),
                                           int(c.color.b * shade * 255)),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.2f}'
        game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        fx, fz = random.choice(free)
        wx, wz = grid_to_world(fx, fz)
        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(wx, CELL_SIZE * 0.35, wz),
                                  color=color.red,
                                  shader=lit_with_shadows_shader)
        self.food_pos = (fx, fz)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d

    def update_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            e = self.snake_entities[i]
            e.x = wx
            e.z = wz
            if i == 0:
                e.y = CELL_SIZE * 0.35
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
            else:
                e.y = CELL_SIZE * 0.3
                e.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.die()
            return

        new_head = (new_x, new_z)
        body_to_check = self.snake[:-1] if self.grow_pending <= 0 else self.snake
        if new_head in body_to_check:
            self.die()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 10
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.speed:.2f}'
            self.spawn_food()
        else:
            self.snake.pop()

        if self.grow_pending > 0:
            self.grow_pending -= 1
            last = self.snake[-1]
            wx, wz = grid_to_world(last[0], last[1])
            idx = len(self.snake_entities)
            shade = max(0.3, 1.0 - idx * 0.02)
            c = color.from_hex('#00cc44')
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                       position=(wx, CELL_SIZE * 0.3, wz),
                       color=color.rgb(int(c.color.r * shade * 255),
                                       int(c.color.g * shade * 255),
                                       int(c.color.b * shade * 255)),
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.update_snake_visuals()

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#ff2222')


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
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
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()


app.run()
