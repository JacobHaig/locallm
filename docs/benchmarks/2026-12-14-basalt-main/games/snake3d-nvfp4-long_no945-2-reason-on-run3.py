from ursina import *
import random
import math
import time as _pytime

# ------------------------------------------------------------------ config
GRID = 20                 # 20 x 20 board
CELL = 1.0                # world size of one cell
BOARD = GRID * CELL
HALF = BOARD / 2.0
SNAKE_Y = 0.45
FOOD_Y = 0.55
WALL_H = 1.2

START_INTERVAL = 0.20     # seconds per step (start speed)
MIN_INTERVAL = 0.055      # fastest allowed step
SPEED_STEP = 0.008        # how much faster each apple makes you

KEYMAP = {
    'w':           (0, 1),
    'up arrow':    (0, 1),
    'up':          (0, 1),
    's':           (0, -1),
    'down arrow':  (0, -1),
    'down':        (0, -1),
    'a':           (-1, 0),
    'left arrow':  (-1, 0),
    'left':        (-1, 0),
    'd':           (1, 0),
    'right arrow': (1, 0),
    'right':       (1, 0),
}


def key_held(name):
    """Safe access to ursina's held_keys dictionary."""
    try:
        return bool(held_keys[name])
    except Exception:
        return False


def cell_position(i, j):
    """Grid cell -> world (x, z)."""
    return (i + 0.5) * CELL - HALF, (j + 0.5) * CELL - HALF


# ------------------------------------------------------------------- game
class SnakeGame(Entity):

    def __init__(self):
        super().__init__()
        self.build_board()
        self.build_hud()
        self.build_eyes()
        self.best_score = 0
        self._last = _pytime.perf_counter()
        self.new_game()

    # ---------------------------------------------------------- build
    def build_board(self):
        Entity(model='cube', color=color.rgb(16, 22, 30),
               scale=(BOARD + 4, 0.6, BOARD + 4), y=-0.3)

        # alternating floor strips
        for j in range(GRID):
            _, z = cell_position(0, j)
            col = color.rgb(42, 74, 50) if j % 2 == 0 else color.rgb(33, 60, 41)
            Entity(model='cube', color=col, scale=(BOARD, 0.05, CELL),
                   position=(0, 0.02, z))

        # walls
        t = 0.6
        walls = (
            ((0, WALL_H / 2,  HALF + t / 2), (BOARD + 2 * t, WALL_H, t)),
            ((0, WALL_H / 2, -HALF - t / 2), (BOARD + 2 * t, WALL_H, t)),
            (( HALF + t / 2, WALL_H / 2, 0), (t, WALL_H, BOARD)),
            ((-HALF - t / 2, WALL_H / 2, 0), (t, WALL_H, BOARD)),
        )
        for pos, scale in walls:
            Entity(model='cube', color=color.rgb(74, 96, 128),
                   scale=scale, position=pos)

    def build_hud(self):
        ui = getattr(camera, 'ui', None)
        kw = {'parent': ui} if ui is not None else {}
        self.score_text = Text(text='Score: 0   Best: 0',
                               position=(-0.86, 0.44), scale=1.6,
                               color=color.white, **kw)
        self.hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                              position=(-0.86, -0.45), scale=1.1,
                              color=color.gray, **kw)
        self.center_text = Text(text='', position=(0, 0), scale=2.2,
                                color=color.orange, enabled=False, **kw)

    def build_eyes(self):
        self.eyes = [Entity(model='sphere', scale=0.18, color=color.white)
                     for _ in range(2)]

    # ------------------------------------------------------- new game
    def new_game(self):
        for e in getattr(self, 'segments', []):
            destroy(e)
        self.segments = []
        if getattr(self, 'food', None) is not None:
            destroy(self.food)
        self.food = None

        mid = GRID // 2
        self.cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.input_queue = []
        self.score = 0
        self.interval = START_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.won = False

        self.center_text.enabled = False
        self.score_text.text = 'Score: 0   Best: %d' % self.best_score

        self.spawn_food()
        self.sync_segments()

    # ---------------------------------------------------------- food
    def spawn_food(self):
        occupied = set(self.cells)
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in occupied]
        if not free:
            self.won = True
            self.end_game()
            return

        cell = random.choice(free)
        self.food_cell = cell
        x, z = cell_position(*cell)

        if self.food is None:
            self.food = Entity(model='cube', color=color.rgb(255, 70, 70),
                               scale=0.55, position=(x, FOOD_Y, z))
        else:
            self.food.x = x
            self.food.z = z
            self.food.y = FOOD_Y

    # --------------------------------------------------------- input
    def read_input(self):
        for name, d in KEYMAP.items():
            if key_held(name):
                self.queue_direction(d)
                break

    def queue_direction(self, d):
        last = self.input_queue[-1] if self.input_queue else self.direction
        if d == last:
            return
        if d[0] == -last[0] and d[1] == -last[1]:
            return                     # no 180 degree turns
        if len(self.input_queue) >= 2:
            return
        self.input_queue.append(d)

    # ---------------------------------------------------------- step
    def step(self):
        if self.input_queue:
            self.direction = self.input_queue.pop(0)

        hx, hy = self.cells[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall
        if nx < 0 or ny < 0 or nx >= GRID or ny >= GRID:
            self.cells[0] = (max(0, min(GRID - 1, nx)), max(0, min(GRID - 1, ny)))
            self.sync_segments()
            self.end_game()
            return

        eating = (nx == self.food_cell and ny == self.food_cell[1])
        body = self.cells if eating else self.cells[:-1]
        if (nx, ny) in body:
            self.end_game()
            return

        self.cells.insert(0, (nx, ny))

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, START_INTERVAL - self.score * SPEED_STEP)
            self.score_text.text = 'Score: %d   Best: %d' % (self.score, self.best_score)
            self.spawn_food()
            if self.game_over:
                return
        else:
            self.cells.pop()

        self.sync_segments()

    # -------------------------------------------------------- drawing
    def sync_segments(self):
        segs = self.segments

        while len(segs) < len(self.cells):
            segs.append(Entity(model='cube', color=color.green,
                               scale=(0.9, 0.9, 0.9)))
        while len(segs) > len(self.cells):
            destroy(segs.pop())

        total = max(1, len(self.cells))
        for idx, (ent, cell) in enumerate(zip(segs, self.cells)):
            x, z = cell_position(*cell)
            ent.x, ent.z = x, z
            ent.y = SNAKE_Y

            if idx == 0:
                ent.color = color.rgb(150, 255, 140)
                ent.scale = (0.98, 0.98, 0.98)
            else:
                t = idx / float(total)
                ent.color = color.rgb(int(70 - 40 * t),
                                      int(210 - 100 * t),
                                      int(90 - 45 * t))
                s = 0.9 - 0.3 * t
                ent.scale = (s, s, s)

        # eyes on the head
        hx, hz = cell_position(*self.cells[0])
        fx, fz = self.direction
        rx, rz = -fz, fx
        for eye, sign in zip(self.eyes, (-1, 1)):
            eye.x = hx + fx * 0.3 + rx * 0.22 * sign
            eye.z = hz + fz * 0.3 + rz * 0.22 * sign
            eye.y = SNAKE_Y + 0.3

    # ----------------------------------------------------- game over
    def end_game(self):
        if self.game_over:
            return
        self.game_over = True
        self.best_score = max(self.best_score, self.score)
        for ent in self.segments:
            ent.color = color.rgb(180, 60, 60)
        if self.won:
            self.center_text.text = 'YOU WIN!  Score %d  -  Press R' % self.score
        else:
            self.center_text.text = 'GAME OVER  -  Score %d  -  Press R' % self.score
        self.center_text.enabled = True

    # -------------------------------------------------------- update
    def update(self):
        now = _pytime.perf_counter()
        dt = now - self._last
        self._last = now
        if dt > 0.25:
            dt = 0.25

        # spinning / bobbing apple
        if self.food is not None:
            self.food.rotation_y += 140 * dt
            self.food.y = FOOD_Y + math.sin(now * 4.0) * 0.1

        if key_held('r'):
            self.new_game()
            return

        if self.game_over:
            return

        self.read_input()

        self.timer += dt
        while self.timer >= self.interval and not self.game_over:
            self.timer -= self.interval
            self.step()


# ------------------------------------------------------------------ main
if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(8, 10, 18)

    camera.position = (0, 22, -22)
    camera.rotation = (45, 0, 0)
    camera.fov = 60

    try:
        Entity(model=DirectionalLight(shadows=False),
               position=(0, 30, -20), rotation=(55, -25, 0))
    except Exception:
        pass

    SnakeGame()

    app.run()
