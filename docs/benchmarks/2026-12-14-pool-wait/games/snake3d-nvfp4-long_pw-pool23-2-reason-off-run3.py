from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.from_hex('#2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, receive_shadows=True
)

wall_mat = color.from_hex('#8B4513')
for i in range(GRID_SIZE):
    pos = i - HALF + 0.5
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.3), position=(pos, 0.3, -HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, 0.6, 0.3), position=(pos, 0.3, HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, CELL_SIZE), position=(-HALF, 0.3, pos), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, 0.6, CELL_SIZE), position=(HALF, 0.3, pos), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin='center', enabled=False)

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.base_speed = 0.18
        self.move_timer = 0
        self.segment_entities = []
        self.head_entity = None
        self.init()

    def init(self):
        mid = 0
        self.snake = [(mid, 0), (mid - 1, 0), (mid - 2, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False
        self.build_snake_visuals()
        self.spawn_food()

    def build_snake_visuals(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        for i, (x, y) in enumerate(self.snake):
            wx = x - HALF + 0.5
            wz = y - HALF + 0.5
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=(wx, 0.45, wz),
                           color=color.from_hex('#00cc00'), shader=lit_with_shadows_shader,
                           collider='box')
                self.head_entity = e
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                c = color.lerp(color.from_hex('#00aa00'), color.from_hex('#004400'), min(i / 15.0, 1.0))
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, 0.43, wz),
                           color=c, shader=lit_with_shadows_shader)
            self.segment_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food = random.choice(free)
        wx = self.food[0] - HALF + 0.5
        wz = self.food[1] - HALF + 0.5
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.5, wz),
                                  color=color.red, shader=lit_with_shadows_shader)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        if self.head_entity:
            self.head_entity.color = color.red

    def get_speed(self):
        return max(0.06, self.base_speed - self.score * 0.005)

    def update(self, dt):
        if self.game_over:
            return
        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 4)

        self.move_timer += dt
        if self.move_timer < self.get_speed():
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

        if new_head == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        for i, (x, y) in enumerate(self.snake):
            wx = x - HALF + 0.5
            wz = y - HALF + 0.5
            if i < len(self.segment_entities):
                self.segment_entities[i].position = (wx, 0.45 if i == 0 else 0.43, wz)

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
        game.init()

def update(dt):
    game.update(dt)

app.run()
