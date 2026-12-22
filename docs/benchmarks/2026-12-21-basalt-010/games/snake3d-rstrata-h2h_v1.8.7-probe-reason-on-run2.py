from ursina import *
import random
import math

GRID = 20


def world_pos(gx, gy):
    """Convert grid coordinates (0..19) to world position."""
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 28)

# ---------------- Board ----------------
board = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               color=color.rgb(38, 92, 40))

# decorative checker tiles
for gx in range(GRID):
    for gy in range(GRID):
        if (gx + gy) % 2 == 0:
            Entity(model='plane', scale=0.98, y=0.01,
                   position=world_pos(gx, gy),
                   color=color.rgb(46, 110, 48))

# ---------------- Walls ----------------
half = GRID / 2
wall_color = color.rgb(130, 90, 45)
for i in range(GRID):
    wx = i - half + 0.5
    Entity(model='cube', scale=(1, 0.8, 0.4), position=(wx, 0.4, -half - 0.2), color=wall_color)
    Entity(model='cube', scale=(1, 0.8, 0.4), position=(wx, 0.4, half + 0.2), color=wall_color)
    Entity(model='cube', scale=(0.4, 0.8, GRID + 0.8), position=(-half - 0.2, 0.4, 0), color=wall_color)
    Entity(model='cube', scale=(0.4, 0.8, GRID + 0.8), position=(half + 0.2, 0.4, 0), color=wall_color)

# ---------------- Camera ----------------
editor_camera.position = (0, 20, 17)
camera.position = (0, 20, 17)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.gold, origin=(-0.5, 0.5))
msg_text = Text(text='', position=(0, 0), scale=2.5, color=color.white,
                origin=(0, 0), enabled=False)


class Game:
    def __init__(self):
        self.segments = []
        self.food = None
        self.food_cell = None
        self.reset()

    # ---------- setup ----------
    def reset(self):
        self.destroy_snake()
        self.destroy_food()

        cx, cy = GRID // 2, GRID // 2
        self.snake_cells = [(cx, cy), (cx, cy + 1), (cx, cy + 2)]
        self.segments = []
        for i, c in enumerate(self.snake_cells):
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=world_pos(*c),
                       color=color.lime if i == 0 else color.green)
            self.segments.append(e)

        self.direction = Vec3(0, 0, -1)
        self.pending_dir = self.direction
        self.score = 0
        self.speed = 0.22          # seconds per step
        self.timer = 0.0
        self.game_over = False

        score_text.text = 'Score: 0'
        msg_text.enabled = False
        self.spawn_food()

    def destroy_snake(self):
        for e in self.segments:
            destroy(e)
        self.segments = []

    def destroy_food(self):
        if self.food is not None:
            destroy(self.food)
            self.food = None
            self.food_cell = None

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake_cells]
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=world_pos(*self.food_cell),
                           color=color.red)

    # ---------- input ----------
    def set_direction(self, d):
        if d == -self.direction:
            return
        self.pending_dir = d

    # ---------- logic ----------
    def step(self):
        self.direction = self.pending_dir
        hx, hy = self.snake_cells[0]
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.z)

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            return self.die()

        eating = (nx, ny) == self.food_cell

        # self collision (tail cell is fine if not growing)
        body = self.snake_cells if eating else self.snake_cells[:-1]
        if (nx, ny) in body:
            return self.die()

        # new head
        head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=world_pos(nx, ny), color=color.lime)
        self.snake_cells.insert(0, (nx, ny))
        self.segments.insert(0, head)

        if eating:
            self.segments[0].color = color.green  # old head becomes body
            self.score += 1
            self.speed = max(0.08, self.speed - 0.008)
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()
        else:
            tail = self.segments.pop()
            destroy(tail)
            self.snake_cells.pop()

    def die(self):
        self.game_over = True
        msg_text.text = 'GAME OVER\nPress R to restart'
        msg_text.enabled = True

    def win(self):
        self.game_over = True
        msg_text.text = 'YOU WIN!\nPress R to restart'
        msg_text.enabled = True

    # ---------- per-frame ----------
    def update(self, dt):
        if self.food is not None:
            self.food.y = 0.5 + 0.15 * math.sin(time.real_time * 4)
            self.food.rotation_y += 120 * dt
            self.food.rotation_x = 30

        if self.game_over:
            return

        self.timer += dt
        if self.timer >= self.speed:
            self.timer = 0.0
            self.step()


game = Game()


def update():
    game.update(time.dt)


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec3(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec3(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()


app.run()
