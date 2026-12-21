from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.hex('2d5a27'),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.hex('3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.hex('8b4513')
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
speed_text = Text(text='', position=(0.85, 0.45), scale=1.5,
                  color=color.yellow, origin=(1, 0.5))


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.food_entity = None

        head = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            position=grid_to_world(*self.snake[0]),
            color=color.hex('00cc44'),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.snake_entities.append(head)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        speed_text.text = ''

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.win()
            return
        pos = random.choice(free)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(*pos),
            color=color.hex('ff3333'),
            shader=lit_with_shadows_shader,
            rotation=(0, 45, 0)
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.4 + 0.1 * abs(sin(time.real_time * 3))

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        head_x, head_y = self.snake[-1]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        self.snake.append((new_x, new_y))
        new_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.75, CELL_SIZE * 0.85),
            position=grid_to_world(new_x, new_y),
            color=color.lerp(color.hex('00cc44'), color.hex('006622'),
                             len(self.snake_entities) / 50),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(new_entity)

        if (new_x, new_y) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/self.speed:.1f}'
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            old = self.snake.pop(0)
            if self.snake_entities:
                destroy(self.snake_entities[0])
            self.snake_entities = self.snake_entities[1:]

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.hex('ff0000')


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        game.reset()


def update():
    game.update(time.dt)


app.run()
