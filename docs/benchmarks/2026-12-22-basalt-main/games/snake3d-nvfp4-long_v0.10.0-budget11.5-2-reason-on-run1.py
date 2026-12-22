from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
scene.background_color = color.rgb(15, 15, 25)

# ---------- world ----------
floor = Entity(model='plane', scale=GRID, position=(0, -0.5, 0), color=color.rgb(45, 95, 55))

wall_color = color.rgb(90, 90, 110)
half = GRID / 2
for pos, scale in [((0, 0, -half - 0.5), (GRID + 2, 1, 1)),
                   ((0, 0, half + 0.5), (GRID + 2, 1, 1)),
                   ((-half - 0.5, 0, 0), (1, 1, GRID + 2)),
                   ((half + 0.5, 0, 0), (1, 1, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scale, color=wall_color)

# faint grid lines
for i in range(GRID + 1):
    x = -half + i
    Entity(model='plane', scale=(0.03, GRID), position=(x, -0.48, 0), rotation_y=90,
           color=color.rgba(255, 255, 255, 40))
    Entity(model='plane', scale=(0.03, GRID), position=(0, -0.48, x),
           color=color.rgba(255, 255, 255, 40))

camera.position = (0, 18, -16)
camera.look_at(Vec3(0, 0, 0))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.1, color=color.gray)
game_over_text = Text(text='GAME OVER — press R to restart',
                      origin=(0, 0), position=(0, 0.3), scale=2,
                      color=color.red, enabled=False)

# ---------- game state ----------
DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

class SnakeGame:
    def __init__(self):
        self.snake = []          # list of (x, z), head first
        self.entities = []
        self.direction = 'up'
        self.pending = 'up'
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.game_over = False
        self.food = None
        self.food_entity = None
        self.reset()

    # ----- helpers -----
    def world_pos(self, x, z):
        return Vec3(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5)

    def occupied(self):
        return set(self.snake)

    def free_cell(self):
        taken = self.occupied()
        while True:
            c = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
            if c not in taken:
                return c

    def add_segment(self, x, z, is_head=False):
        e = Entity(model='cube', scale=0.92,
                   color=color.lime if is_head else color.rgb(60, 200, 80),
                   position=self.world_pos(x, z))
        self.entities.append(e)
        return e

    def clear(self):
        for e in self.entities:
            destroy(e)
        self.entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def spawn_food(self):
        cell = self.free_cell()
        self.food = cell
        self.food_entity = Entity(model='cube', scale=0.8, color=color.red,
                                  position=self.world_pos(*cell))

    # ----- lifecycle -----
    def reset(self):
        self.clear()
        self.snake = []
        start_x = GRID // 2
        start_z = GRID // 2 - 2
        for i in range(3):
            self.snake.append((start_x, start_z - i))
        for i, c in enumerate(self.snake):
            self.add_segment(*c, is_head=(i == 0))
        self.direction = 'up'
        self.pending = 'up'
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.game_over = False
        game_over_text.enabled = False
        self.spawn_food()
        self.update_ui()

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {(0.22 - self.delay) / 0.15 * 100:.0f}% faster'

    def die(self):
        self.game_over = True
        game_over_text.enabled = True
        for e in self.entities:
            e.color = color.rgb(200, 60, 60)

    def set_direction(self, d):
        if d != OPPOSITE[self.direction]:
            self.pending = d

    # ----- one step -----
    def step(self):
        self.direction = self.pending
        dx, dz = DIRS[self.direction]
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return

        growing = ((nx, nz) == self.food)
        body = self.occupied()
        if not growing:
            body.discard(self.snake[-1])  # tail will move away

        if (nx, nz) in body:
            self.die()
            return

        # move
        self.snake.insert(0, (nx, nz))
        new_head = self.add_segment(nx, nz, is_head=True)
        self.entities.append(new_head)

        if growing:
            self.score += 1
            self.delay = max(0.07, 0.22 - self.score * 0.006)
            self.update_ui()
            self.spawn_food()
            self.food_entity.position = self.world_pos(*self.food)
            invoke(setattr, self.food_entity, 'scale', 0.8, duration=0.15)
            self.food_entity.scale = 1.3
        else:
            old = self.entities.pop(0)
            self.snake.pop()
            destroy(old)

        # keep head on top visually
        self.entities[-1].y = 0.02

    def update(self):
        # steering (continuous polling so keys feel responsive)
        if not self.game_over:
            if held_keys['up arrow'] or held_keys['w']:
                self.set_direction('up')
            if held_keys['down arrow'] or held_keys['s']:
                self.set_direction('down')
            if held_keys['left arrow'] or held_keys['a']:
                self.set_direction('left')
            if held_keys['right arrow'] or held_keys['d']:
                self.set_direction('right')

        # food animation
        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.15 + abs(sin(time.time() * 4)) * 0.3

        if self.game_over:
            return

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

def input(key):
    if key == 'r' and game.game_over:
        game.reset()
    if key == 'escape':
        application.quit()

game = SnakeGame()
app.run()
