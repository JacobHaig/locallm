from ursina import *
import random

GRID_SIZE = 20
START_DELAY = 0.25
MIN_DELAY = 0.07
SPEEDUP_PER_FOOD = 0.008

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# ---------------- Camera ----------------
camera.position = (0, 22, 17)
camera.rotation_x = -55
camera.fov = 55

# ---------------- Board ----------------
def make_board_texture():
    res = 512
    tex = Texture()
    import numpy as np
    from PIL import Image
    img = np.zeros((res, res, 4), dtype=np.uint8)
    img[:, :] = (40, 90, 40, 255)          # green base
    cell = res // GRID_SIZE
    for i in range(GRID_SIZE):
        if (i // 1) % 2 == 0:
            pass
        # checkerboard shading
        for cx in range(GRID_SIZE):
            if (cx + i) % 2 == 0:
                img[i*cell:(i+1)*cell, cx*cell:(cx+1)*cell] = (48, 105, 48, 255)
    # grid lines
    img[::cell, :, :] = (30, 70, 30, 255)
    img[:, ::cell, :] = (30, 70, 30, 255)
    tex.data = Image.fromarray(img)
    tex.update()
    return tex

try:
    board_tex = make_board_texture()
    floor = Entity(model='plane', scale=GRID_SIZE, texture=board_tex,
                   collider='box', double_sided=True)
except Exception:
    floor = Entity(model='plane', scale=GRID_SIZE, color=color.rgb(45, 95, 45),
                   collider='box', double_sided=True)

# border walls (visual)
wall_color = color.rgb(90, 70, 50)
half = GRID_SIZE / 2
wall_h = 0.6
Entity(model='cube', position=(0, wall_h/2 - 0.29, half),  scale=(GRID_SIZE + 0.6, wall_h, 0.3), color=wall_color)
Entity(model='cube', position=(0, wall_h/2 - 0.29, -half), scale=(GRID_SIZE + 0.6, wall_h, 0.3), color=wall_color)
Entity(model='cube', position=(half,  wall_h/2 - 0.29, 0), scale=(0.3, wall_h, GRID_SIZE + 0.6), color=wall_color)
Entity(model='cube', position=(-half, wall_h/2 - 0.29, 0), scale=(0.3, wall_h, GRID_SIZE + 0.6), color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                 position=(-0.85, -0.45), origin=(-0.5, 0.5),
                 scale=1.0, color=color.rgba(255, 255, 255, 180))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.orange, origin=(0, 0))

# ---------------- Game ----------------
def cell_to_world(cx, cy):
    return Vec3(cx - GRID_SIZE / 2 + 0.5, 0.5, cy - GRID_SIZE / 2 + 0.5)

class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.reset()

    def reset(self):
        # clear old pieces
        for e in self.segments + [self.food]:
            destroy(e)
        self.segments = []
        self.food = None
        self.score = 0
        self.dead = False
        self.delay = START_DELAY
        self.timer = 0.0
        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        game_over_text.text = ''
        score_text.text = 'Score: 0'

        cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
        for i in range(3):
            self.add_segment((cx - i, cy))
        self.spawn_food()

    def add_segment(self, cell):
        seg = Entity(model='cube', scale=0.92,
                     position=cell_to_world(*cell),
                     color=color.lerp(color.green, color.darkgreen,
                                      len(self.segments) / 20.0))
        self.segments.append(seg)

    def head_cell(self):
        p = self.segments[0].position
        return (int(round(p.x + GRID_SIZE / 2 - 0.5)),
                int(round(p.z + GRID_SIZE / 2 - 0.5)))

    def occupied(self):
        return {self.head_cell()} | set(
            (int(round(s.position.x + GRID_SIZE / 2 - 0.5)),
             int(round(s.position.z + GRID_SIZE / 2 - 0.5)))
            for s in self.segments)

    def spawn_food(self):
        taken = set(self.head_cell() for s in self.segments)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in taken]
        if not free:
            self.win()
            return
        cx, cy = random.choice(free)
        self.food = Entity(model='cube', scale=0.7, color=color.red,
                           position=cell_to_world(cx, cy),
                           rotation_y=45)
        self.food.cell = (cx, cy)

    def steer(self, new_dir):
        # ignore direct reversal
        if new_dir == -self.direction:
            return
        self.pending = new_dir

    def step(self):
        self.direction = self.pending
        hx, hy = self.head_cell()
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.z)

        # wall collision
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.game_over()
            return

        new_head_pos = cell_to_world(nx, ny)
        ate = self.food and (nx, ny) == self.food.cell

        # self collision (tail moves away unless we grow)
        body_cells = set()
        for s in self.segments:
            body_cells.add((int(round(s.position.x + GRID_SIZE / 2 - 0.5)),
                            int(round(s.position.z + GRID_SIZE / 2 - 0.5))))
        if not ate:
            tail = self.segments[-1]
            tail_cell = (int(round(tail.position.x + GRID_SIZE / 2 - 0.5)),
                         int(round(tail.position.z + GRID_SIZE / 2 - 0.5)))
            body_cells.discard(tail_cell)
        if (nx, ny) in body_cells:
            self.game_over()
            return

        head = Entity(model='cube', scale=0.95, color=color.light_green,
                      position=new_head_pos)
        self.segments.insert(0, head)

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.delay = max(MIN_DELAY, START_DELAY - self.score * SPEEDUP_PER_FOOD)
            destroy(self.food)
            self.food = None
            self.add_segment(self.head_cell())  # grow (extra tail segment)
            self.spawn_food()
        else:
            destroy(self.segments.pop())

    def game_over(self):
        self.dead = True
        for s in self.segments:
            s.color = color.rgb(200, 50, 50)
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.y = 0
        if self.food:
            destroy(self.food)
            self.food = None

    def win(self):
        self.dead = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'

    def update(self):
        if self.dead:
            return
        if self.food:
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.15
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0
            self.step()

game = SnakeGame()

# ---------------- Input ----------------
def input(key):
    if key in ('up arrow', 'w'):
        game.steer(Vec3(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.steer(Vec3(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.steer(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.steer(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()

app.run()
