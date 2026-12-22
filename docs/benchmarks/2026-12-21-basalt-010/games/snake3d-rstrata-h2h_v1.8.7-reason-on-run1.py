from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2.0

def world_pos(cell):
    return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# ---------- environment ----------
floor = Entity(model='plane', scale=GRID, color=color.from_hex('#2e5d34'), y=0)
wall_mat = color.from_hex('#223a26')
for i in range(GRID):
    x = i - OFF
    Entity(model='cube', position=(x, 0.5, -OFF - 1), scale=(1, 1, 1), color=wall_mat)
    Entity(model='cube', position=(x, 0.5,  OFF + 1), scale=(1, 1, 1), color=wall_mat)
    Entity(model='cube', position=(-OFF - 1, 0.5, x), scale=(1, 1, 1), color=wall_mat)
    Entity(model='cube', position=( OFF + 1, 0.5, x), scale=(1, 1, 1), color=wall_mat)

DirectionalLight(y=2, z=2, shadows=True)

camera.position = (0, 20, 17)
camera.rotation = (52, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.light_gray, origin=(-0.5, 0.5))
msg_text = Text(text='', position=(0, 0), scale=2.5, color=color.red, origin=(0, 0))

# ---------- game state ----------
DIRS = {
    'up':    Vec2(0, -1), 'w': Vec2(0, -1),
    'down':  Vec2(0, 1),  's': Vec2(0, 1),
    'left':  Vec2(-1, 0), 'a': Vec2(-1, 0),
    'right': Vec2(1, 0),  'd': Vec2(1, 0),
}

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food = Entity(model='cube', scale=0.8, color=color.red, y=0.5)
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        msg_text.text = ''
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.dead = False
        self.dir_queue = []
        mid = GRID // 2
        self.direction = Vec2(1, 0)
        start = [(mid + 1, mid), (mid, mid), (mid - 1, mid)]
        for i, c in enumerate(start):
            e = Entity(model='cube', position=world_pos(c), scale=0.9,
                       color=color.lime if i == 0 else color.green)
            self.snake_entities.append(e)
        self.spawn_food()
        self.update_ui()

    def cells(self):
        return [tuple(int(v) for v in (e.position.x + OFF, e.position.z + OFF))
                for e in self.snake_entities]

    def free_cell(self):
        occupied = set(self.cells())
        while True:
            c = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
            if c not in occupied:
                return c

    def spawn_food(self):
        self.food_cell = self.free_cell()
        self.food.position = world_pos(self.food_cell)

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {1 + int(self.score / 5)}'

    def queue_direction(self, key):
        if key in DIRS and not self.dead:
            new = DIRS[key]
            last = self.dir_queue[-1] if self.dir_queue else self.direction
            if new != -last and new != last:
                self.dir_queue.append(new)

    def step(self):
        if self.dir_queue:
            self.direction = self.dir_queue.pop(0)

        cells = self.cells()
        head = cells[0]
        new = (head[0] + int(self.direction.x), head[1] + int(self.direction.y))

        # wall collision
        if new[0] < 0 or new[0] >= GRID or new[1] < 0 or new[1] >= GRID:
            self.game_over()
            return

        eating = (new == self.food_cell)
        body = cells if eating else cells[:-1]  # tail vacates unless growing
        if new in body:
            self.game_over()
            return

        # move: shift each segment to the previous segment's position
        for i in range(len(self.snake_entities) - 1, 0, -1):
            self.snake_entities[i].position = world_pos(cells[i - 1])
        self.snake_entities[0].position = world_pos(new)

        if eating:
            tail = cells[-1]
            e = Entity(model='cube', position=world_pos(tail), scale=0.9, color=color.green)
            self.snake_entities.append(e)
            self.score += 1
            self.delay = max(0.06, 0.22 - self.score * 0.006)
            self.spawn_food()
            self.update_ui()

    def game_over(self):
        self.dead = True
        msg_text.text = 'GAME OVER\nPress R to restart'
        for e in self.snake_entities:
            e.color = color.from_hex('#884444')

game = SnakeGame()

# ---------- input ----------
def input(key):
    key = key.lower()
    if key in DIRS:
        game.queue_direction(key)
    if key == 'r':
        game.reset()

# ---------- update ----------
def update():
    game.food.rotation_y += time.dt * 90
    game.food.scale = 0.8 + 0.08 * sin(time.real_time * 5)
    if not game.dead:
        game.timer += time.dt
        while game.timer >= game.delay:
            game.timer -= game.delay
            game.step()
            if game.dead:
                break

app.run()
