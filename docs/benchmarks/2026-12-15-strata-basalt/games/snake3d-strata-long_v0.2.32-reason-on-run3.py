from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import io
import PIL.Image

GRID = 20
OFF = GRID // 2

# ---------------- checkerboard texture ----------------
def make_checker_texture():
    cell = 32
    img = PIL.Image.new('RGB', (GRID * cell, GRID * cell))
    px = img.load()
    for cy in range(GRID):
        for cx in range(GRID):
            col = (70, 70, 80) if (cx + cy) % 2 == 0 else (50, 50, 58)
            for y in range(cy * cell, (cy + 1) * cell):
                for x in range(cx * cell, (cx + 1) * cell):
                    px[x, y] = col
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    buf.seek(0)
    return Texture(PIL.Image.open(buf), name='checker')

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 28)

camera.position = (0, 17, -13)
camera.rotation_x = 52

floor = Entity(model='plane', scale=(GRID, 1, GRID), texture=make_checker_texture())

# ---------------- walls ----------------
wall_h = 1.0
wall_t = 0.5
wall_color = color.rgb(90, 60, 60)
Entity(model='cube', position=(0, wall_h / 2, -OFF - wall_t / 2), scale=(GRID + wall_t * 2, wall_h, wall_t), color=wall_color)
Entity(model='cube', position=(0, wall_h / 2,  OFF + wall_t / 2), scale=(GRID + wall_t * 2, wall_h, wall_t), color=wall_color)
Entity(model='cube', position=(-OFF - wall_t / 2, wall_h / 2, 0), scale=(wall_t, wall_h, GRID), color=wall_color)
Entity(model='cube', position=( OFF + wall_t / 2, wall_h / 2, 0), scale=(wall_t, wall_h, GRID), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5), scale=2.2, color=color.white)
controls_text = Text(text='WASD / Arrows to steer   R to restart', position=(-0.85, -0.45), origin=(-0.5, 0.5), scale=1.4, color=color.gray)
game_over_text = Text(text='', position=(0, 0.1), origin=(0.5, 0.5), scale=4, color=color.red, enabled=False)

# ---------------- game state ----------------
DIRS = {
    'up':    Vec3(0, 0, 1),
    'down':  Vec3(0, 0, -1),
    'left':  Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

class Game:
    def __init__(self):
        self.snake = []          # list of (gx, gz) cells, head first
        self.parts = []          # entities
        self.direction = DIRS['up']
        self.pending_dir = DIRS['up']
        self.score = 0
        self.delay = 0.18
        self.timer = 0.0
        self.game_over = False
        self.food = None
        self.food_entity = Entity(model='cube', color=color.rgb(220, 60, 60), scale=0.8, y=0.5)
        self.reset()

    def cell_pos(self, cell):
        return Vec3(cell[0] - OFF + 0.5, 0.5, cell[1] - OFF + 0.5)

    def add_segment(self, cell, is_head=False):
        e = Entity(model='cube', scale=0.9, color=color.lime if is_head else color.green,
                   position=self.cell_pos(cell), y=0.5)
        self.parts.append(e)
        return e

    def reset(self):
        for e in self.parts:
            destroy(e)
        self.snake = [(OFF, OFF - 1), (OFF, OFF - 2), (OFF, OFF - 3)]
        self.parts = []
        for i, cell in enumerate(self.snake):
            self.add_segment(cell, is_head=(i == 0))
        self.direction = DIRS['up']
        self.pending_dir = DIRS['up']
        self.score = 0
        self.delay = 0.18
        self.timer = 0.0
        self.game_over = False
        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food = random.choice(free)
        self.food_entity.position = self.cell_pos(self.food)

    def set_direction(self, d):
        # ignore 180-degree turns
        if d.x == -self.direction.x and d.z == -self.direction.z:
            return
        self.pending_dir = d

    def end_game(self, msg):
        self.game_over = True
        game_over_text.text = msg + '\nScore: {}\nPress R to restart'.format(self.score)
        game_over_text.enabled = True

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[0]
        new = (head[0] + self.direction.x, head[1] + self.direction.z)

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.end_game('GAME OVER')
            return

        # self collision (tail cell is safe if not growing)
        check = self.snake if new == self.food else self.snake[:-1]
        if new in check:
            self.end_game('GAME OVER')
            return

        # move head
        head_entity = self.parts[0]
        head_entity.color = color.green
        old_tail = self.snake[-1]

        self.snake.insert(0, new)
        head_entity = Entity(model='cube', scale=0.9, color=color.lime,
                             position=self.cell_pos(new), y=0.5)
        self.parts.insert(0, head_entity)

        if new == self.food:
            self.score += 1
            score_text.text = 'Score: {}'.format(self.score)
            self.delay = max(0.06, 0.18 - self.score * 0.004)
            self.spawn_food()
        else:
            self.snake.pop()
            tail_entity = self.parts.pop()
            destroy(tail_entity)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        if held_keys['w'] or held_keys['up arrow']:
            self.set_direction(DIRS['up'])
        if held_keys['s'] or held_keys['down arrow']:
            self.set_direction(DIRS['down'])
        if held_keys['a'] or held_keys['left arrow']:
            self.set_direction(DIRS['left'])
        if held_keys['d'] or held_keys['right arrow']:
            self.set_direction(DIRS['right'])

        # animate food
        self.food_entity.rotation_y += time.dt * 90
        self.food_entity.y = 0.5 + sin(time.time() * 5) * 0.15

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

game = Game()

def update():
    game.update()

app.run()
