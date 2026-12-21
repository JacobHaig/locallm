from ursina import *
import random

GRID = 20
CELL = 1.0

def cell_pos(x, z):
    return Vec3((x - GRID / 2 + 0.5) * CELL, 0.5, (z - GRID / 2 + 0.5) * CELL)

app = Ursina()
Window.title = '3D Snake'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------- Scene ----------
ground = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
                texture_scale=(GRID, GRID), color=color.from_hex('#2e7d32'),
                double_sided=True, y=0)

# checkerboard tint
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=(CELL, CELL), position=(x - GRID/2 + 0.5, 0.01, z - GRID/2 + 0.5),
                   color=color.from_hex('#388e3c'), double_sided=True)

# walls
wall_color = color.from_hex('#795548')
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -GRID/2 - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5,  GRID/2 + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-GRID/2 - 0.25, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=( GRID/2 + 0.25, 0.5, 0), color=wall_color)

camera.position = (0, 20, -16)
camera.rotation = (48, 0, 0)
DirectionLight(position=(10, 20, -10))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.4, color=color.light_gray,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=4, color=color.red, origin=(0, 0))
game_over_text.enabled = False

# ---------- Game state ----------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        mid = GRID // 2
        self.snake = [Entity(model='cube', scale=CELL * 0.9, color=color.green,
                             position=cell_pos(mid, mid + i)) for i in range(3)]
        self.positions = [(mid, mid + i) for i in range(3)]  # head first
        self.direction = Vec3(0, 0, 1)
        self.pending_dir = self.direction
        self.score = 0
        self.dead = False
        self.base_interval = 0.22
        self.interval = self.base_interval
        self.timer = 0.0
        self.food = Entity(model='cube', scale=CELL * 0.8, color=color.red,
                           texture='white_cube', texture_scale=(2, 2, 2))
        self.place_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.update_speed_text()

    def update_speed_text(self):
        speed_text.text = f'Speed: {self.interval * 1000:.0f} ms/step'

    def free_cells(self):
        occupied = set(self.positions)
        return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]

    def place_food(self):
        free = self.free_cells()
        if not free:
            self.win()
            return
        x, z = random.choice(free)
        self.food.position = cell_pos(x, z)
        self.food_pos = (x, z)

    def win(self):
        self.dead = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def die(self):
        self.dead = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def change_dir(self, d):
        # disallow reversing
        if (d.x == -self.direction.x and d.z == -self.direction.z) and d.length() > 0:
            return
        self.pending_dir = d

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.positions[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        # self collision (tail will move unless growing)
        body = self.positions[:-1] if (nx, nz) != self.positions[-1] else self.positions[:-1]
        if (nx, nz) in body:
            self.die()
            return

        # move snake
        self.positions.insert(0, (nx, nz))
        grew = False
        if (nx, nz) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            grew = True
            self.interval = max(0.08, self.interval - 0.006)
            self.update_speed_text()
            self.place_food()

        # rebuild snake visuals
        for i, seg in enumerate(self.snake):
            if i < len(self.positions):
                seg.position = cell_pos(*self.positions[i])
                seg.color = color.lerp(color.green, color.dark_green,
                                       i / max(1, len(self.positions)))
        if grew:
            new_seg = Entity(model='cube', scale=CELL * 0.9,
                             position=cell_pos(*self.positions[-1]), color=color.dark_green)
            self.snake.append(new_seg)
        else:
            tail = self.snake.pop()
            destroy(tail)

    def update(self, time):
        if self.dead:
            return
        self.timer += time
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

game = Game()

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        game.change_dir(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.change_dir(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.change_dir(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.change_dir(Vec3(1, 0, 0))
    elif key == 'r':
        for seg in game.snake:
            destroy(seg)
        game.reset()

def update():
    game.update(time.dt)

app.run()
