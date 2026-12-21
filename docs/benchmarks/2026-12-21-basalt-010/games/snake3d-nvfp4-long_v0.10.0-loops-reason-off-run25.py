from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2
    Entity(parent=grid_lines, model='cube', position=(pos, 0, 0), scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE), color=color.dark_gray)
    Entity(parent=grid_lines, model='cube', position=(0, 0, pos), scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05), color=color.dark_gray)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE), position=(0, -0.5, 0), color=color.from_hex('#2d5a27'), shader=lit_with_shadows_shader)

wall_color = color.from_hex('#8B4513')
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', position=(0, wall_height / 2 - 0.5, half), scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.5), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half), scale=(GRID_SIZE * CELL_SIZE + 0.5, wall_height, 0.5), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half, wall_height / 2 - 0.5, 0), scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 0.5), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half, wall_height / 2 - 0.5, 0), scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 0.5), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0.0
        game_over_text.enabled = False
        score_text.text = 'Score: 0'

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        self.snake_entities = []

        head_color = color.from_hex('#00cc44')
        body_color = color.from_hex('#009933')
        for i in range(len(self.snake)):
            c = head_color if i == 0 else body_color
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9), color=c, position=self.grid_to_world(self.snake[i][0], self.snake[i][1]), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = gx * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2
        wz = gy * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2
        return (wx, 0.1, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7), color=color.red, position=self.grid_to_world(*self.food_pos), shader=lit_with_shadows_shader)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.direction = self.next_direction
            self.step()

        if hasattr(self, 'food_entity'):
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.1 + 0.15 * abs(sin(time.real_time * 3))

    def step(self):
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = new_head == self.food_pos
        if not ate:
            self.snake.pop()
        else:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9), color=color.from_hex('#009933'), shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        head_color = color.from_hex('#00cc44')
        body_color = color.from_hex('#009933')
        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = self.grid_to_world(self.snake[i][0], self.snake[i][1])
                e.color = head_color if i == 0 else body_color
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

def update():
    game.update(time.dt)

app.run()
