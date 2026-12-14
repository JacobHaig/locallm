from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True)
Sky(color=color.rgb(40, 40, 60))

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2
    Entity(parent=grid_lines, model='cube', position=(pos, -0.5, 0), scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE), color=color.rgb(80, 80, 80))
    Entity(parent=grid_lines, model='cube', position=(0, -0.5, pos), scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03), color=color.rgb(80, 80, 80))

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE), position=(0, -0.51, 0), color=color.rgb(30, 60, 30), shader=lit_with_shadows_shader)

wall_mat = color.rgb(100, 100, 100)
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', position=(0, 0, half + 0.25), scale=(GRID_SIZE * CELL_SIZE + 1, 1, 0.5), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, 0, -half - 0.25), scale=(GRID_SIZE * CELL_SIZE + 1, 1, 0.5), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half + 0.25, 0, 0), scale=(0.5, 1, GRID_SIZE * CELL_SIZE + 1), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half - 0.25, 0, 0), scale=(0.5, 1, GRID_SIZE * CELL_SIZE + 1), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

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

        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        game_over_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = ''

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            c = color.lerp(color.green, color.rgb(0, 100, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(model='cube', position=(wx, 0, wz), scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9), color=c, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        gx, gz = random.choice(free)
        wx, wz = self.grid_to_world(gx, gz)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', position=(wx, 0.15, wz), scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7), color=color.red, shader=lit_with_shadows_shader)
        self.food_entity.rotation_y = 45
        self.food_gx, self.food_gz = gx, gz

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.15 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer < interval:
            return
        self.move_timer -= interval

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x, new_z = head_x + dx, head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))
        wx, wz = self.grid_to_world(new_x, new_z)
        head_entity = Entity(model='cube', position=(wx, 0, wz), scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9), color=color.rgb(0, 220, 0), shader=lit_with_shadows_shader)
        self.snake_entities.insert(0, head_entity)

        if (new_x, new_z) == (self.food_gx, self.food_gz):
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()
        else:
            self.snake.pop()
            tail_entity = self.snake_entities.pop()
            destroy(tail_entity)

        for i, e in enumerate(self.snake_entities):
            t = i / max(len(self.snake_entities) - 1, 1)
            e.color = color.lerp(color.rgb(0, 220, 0), color.rgb(0, 80, 0), t)

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'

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
