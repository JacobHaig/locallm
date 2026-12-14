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

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Entity(model='plane', scale=(22, 22, 1), position=(0, -0.01, 0), color=color.rgb(34, 85, 34), shader=lit_with_shadows_shader)

wall_mat = color.rgb(80, 80, 80)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.1, 0.5, GRID_SIZE * CELL_SIZE + 0.1), position=(pos, 0.25, 0), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.1, 0.5, 0.1), position=(0, 0.25, pos), color=wall_mat, shader=lit_with_shadows_shader)

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        col = color.rgb(50, 120, 50) if (x + z) % 2 == 0 else color.rgb(45, 110, 45)
        wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (z - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        Entity(model='plane', scale=(CELL_SIZE * 0.95, CELL_SIZE * 0.95, 1), position=(wx, 0.01, wz), rotation=(90, 0, 0), color=col)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0
        self.food_entity = None
        self.food_pos = None

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, seg in enumerate(self.snake):
            e = self.create_snake_segment(seg, i == 0)
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

    def create_snake_segment(self, pos, is_head=False):
        wx = (pos[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (pos[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        col = color.rgb(0, 200, 0) if is_head else color.rgb(0, 160, 0)
        e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                   position=(wx, CELL_SIZE * 0.425, wz), color=col, shader=lit_with_shadows_shader)
        return e

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx = (self.food_pos[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (self.food_pos[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(wx, CELL_SIZE * 0.35, wz), color=color.red, shader=lit_with_shadows_shader)
        self.food_entity.rotation_y = 45

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:] if self.grow_pending == 0 else self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
            new_seg = self.create_snake_segment(self.snake[-1], False)
            self.snake_entities.append(new_seg)
        else:
            self.snake.pop()

        for i, seg in enumerate(self.snake):
            wx = (seg[0] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wz = (seg[1] - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            e = self.snake_entities[i]
            e.animate_position((wx, CELL_SIZE * 0.425, wz), duration=0.05)
            if i == 0:
                e.color = color.rgb(0, 220, 0)
            else:
                e.color = color.rgb(0, 160, 0)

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
