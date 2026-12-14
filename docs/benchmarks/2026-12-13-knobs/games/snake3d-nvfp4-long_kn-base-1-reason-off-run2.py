from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.from_hex('#1a3a1a'))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
           position=(0, 0.01, pos), color=color.from_hex('#1a3a1a'))

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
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
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x - i, start_y) for i in range(3)]

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

        self.snake_entities = []
        head_color = color.from_hex('#00cc00')
        body_color = color.from_hex('#009900')
        for i, (x, y) in enumerate(self.snake):
            c = head_color if i == 0 else body_color
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, y),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.food_entity = None
        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.35, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        fx, fy = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(fx, fy),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fy)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        if self.game_over:
            return
        opposite = (-d[0], -d[1])
        if d != opposite:
            self.next_direction = d

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))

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

        new_head = (new_x, new_y)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if not ate:
            self.snake.pop()
        else:
            self.score += 1
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/self.speed:.1f} steps/s'
            self.spawn_food()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=(0, -10, 0),
                color=color.from_hex('#009900'),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = self.grid_to_world(*self.snake[i])
                if i == 0:
                    e.color = color.from_hex('#00ff00')
                    e.scale_y = CELL_SIZE * 0.8
                else:
                    t = i / max(len(self.snake) - 1, 1)
                    g = int(180 - 80 * t)
                    e.color = color.rgb(0, g, 0)
                    e.scale_y = CELL_SIZE * (0.7 - 0.2 * t)
            else:
                e.position = (0, -10, 0)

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

game = SnakeGame()

def update(dt):
    game.update(dt)

app.run()
