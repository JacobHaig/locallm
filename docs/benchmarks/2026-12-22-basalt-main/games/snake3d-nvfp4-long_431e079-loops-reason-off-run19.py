from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.from_hex('#2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, receive_shadows=True
)

wall_mat = color.from_hex('#8B4513')
for i in range(GRID_SIZE):
    offset = i - HALF + 0.5
    Entity(model='cube', scale=(CELL_SIZE, 0.5, 0.3), position=(offset, 0.25, -HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, 0.5, 0.3), position=(offset, 0.25, HALF - 1), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.5, CELL_SIZE), position=(-HALF, 0.25, offset - 0.5), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.5, CELL_SIZE), position=(HALF - 1, 0.25, offset - 0.5), color=wall_mat, shader=lit_with_shadows_shader)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = i - HALF
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE), position=(offset, 0.01, 0), color=color.from_hex('#1a3a1a'), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02), position=(0, 0.01, offset - HALF), color=color.from_hex('#1a3a1a'), parent=grid_lines)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.light_gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = [(HALF, HALF), (HALF - 1, HALF), (HALF - 2, HALF)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed_level = 1

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.create_snake_visuals()
        self.spawn_food()

    def grid_to_world(self, gx, gy):
        return (gx - HALF + 0.5, 0.5, gy - HALF + 0.5)

    def create_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wy, wz = self.grid_to_world(gx, gy)
            if i == 0:
                col = color.from_hex('#00cc00')
            else:
                col = color.from_hex('#009900')
            e = Entity(
                model='cube', scale=(0.9, 0.9, 0.9),
                position=(wx, wy, wz), color=col,
                shader=lit_with_shadows_shader, cast_shadows=True
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx, wy, wz = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.position = (wx, wy, wz)
        else:
            self.food_entity = Entity(
                model='cube', scale=(0.8, 0.8, 0.8),
                position=(wx, wy, wz), color=color.red,
                shader=lit_with_shadows_shader, cast_shadows=True
            )
        self.food_anim_timer = 0

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def update_speed(self):
        self.speed_level = 1 + self.score // 3
        interval = max(0.06, self.base_speed - self.speed_level * 0.015)
        speed_text.text = f'Speed: {self.speed_level}'
        return interval

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_anim_timer += dt
            self.food_entity.y = 0.5 + 0.15 * abs(sin(self.food_anim_timer * 4))
            self.food_entity.rotation_y += 90 * dt

        self.move_timer += dt
        interval = self.update_speed()

        if self.move_timer >= interval:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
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

        ate = (new_head == self.food_pos)
        if not ate:
            self.snake.pop()

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            e = Entity(
                model='cube', scale=(0.9, 0.9, 0.9),
                position=(0, 0.5, 0), color=color.from_hex('#009900'),
                shader=lit_with_shadows_shader, cast_shadows=True
            )
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wy, wz = self.grid_to_world(gx, gy)
            self.snake_entities[i].position = (wx, wy, wz)
            if i == 0:
                self.snake_entities[i].color = color.from_hex('#00ff00')
                self.snake_entities[i].scale = (0.95, 0.95, 0.95)
            else:
                brightness = max(0.3, 1.0 - i * 0.03)
                g = int(153 * brightness)
                self.snake_entities[i].color = color.rgb(0, g, 0)
                self.snake_entities[i].scale = (0.85, 0.85, 0.85)

    def set_direction(self, d):
        if self.game_over:
            return
        opposite = (-d[0], -d[1])
        if d != opposite:
            self.next_direction = d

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

def update(dt):
    game.update(dt)

app.run()
