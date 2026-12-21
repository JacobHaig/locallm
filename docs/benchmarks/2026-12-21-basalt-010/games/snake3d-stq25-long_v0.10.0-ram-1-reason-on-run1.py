from ursina import *
import random
import math
import time as pytime

# ---------------------------------------------------------------- settings
GRID = 20                     # 20 x 20 cells
START_INTERVAL = 0.18         # seconds per step (slow)
MIN_INTERVAL = 0.065          # fastest allowed
SPEEDUP = 0.0045              # interval removed per food eaten
CAMERA_DISTANCE = 34.0
CAMERA_TILT = 45.0

BODY_COLOR = color.Color(60, 200, 90)
HEAD_COLOR = color.Color(190, 255, 130)
FOOD_COLOR = color.Color(240, 70, 60)
TILE_DARK = color.Color(35, 70, 48)
TILE_LIGHT = color.Color(48, 95, 64)

app = Ursina()

try:
    window.title = 'Ursina 3D Snake'
except Exception:
    pass
try:
    window.exit_button.visible = False
    window.fps_counter.enabled = False
except Exception:
    pass

# ---------------------------------------------------------------- lighting
try:
    DirectionalLight(rotation=(55, -30, 0), color=color.Color(230, 230, 210), shadow=False)
    AmbientLight(color=color.Color(70, 80, 95))
except Exception:
    pass

# ---------------------------------------------------------------- camera
camera = Camera(field_of_view=60)


def setup_camera():
    """Place the camera above/behind the board, tilted down at it."""
    camera.rotation = (0, 0, 0)
    camera.rotation_x = CAMERA_TILT
    try:
        fwd = Vec3(camera.forward)
    except Exception:
        fwd = None
    if fwd is None or fwd.y > 0:
        camera.rotation_x = -CAMERA_TILT
        try:
            fwd = Vec3(camera.forward)
        except Exception:
            fwd = None
    if fwd is None or abs(fwd.length() if hasattr(fwd, 'length') else 0) == 0:
        fwd = Vec3(0, -0.7071, 0.7071)
    try:
        n = fwd.normalized()
    except Exception:
        n = Vec3(0, -0.7071, 0.7071)
    camera.position = Vec3(0, 0, 0) - n * CAMERA_DISTANCE


# ---------------------------------------------------------------- helpers
def cell_pos(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


def opposite(d):
    return (-d[0], -d[1])


def make_text(txt, position, scale, col):
    t = Text(text=txt, position=position, scale=scale, color=col)
    try:
        t.alignment = 'center'
    except Exception:
        pass
    return t


# ---------------------------------------------------------------- board
board = Entity()

Entity(model='cube', scale=(GRID + 2, 0.6, GRID + 2),
       position=(0, -0.3, 0), color=color.Color(25, 32, 40), parent=board)

# checkerboard tiles
for gx in range(GRID):
    for gz in range(GRID):
        Entity(model='cube', scale=(1, 0.02, 1),
               position=(gx - GRID / 2 + 0.5, 0.01, gz - GRID / 2 + 0.5),
               color=TILE_LIGHT if (gx + gz) % 2 else TILE_DARK,
               parent=board)

# walls
wall_color = color.Color(90, 100, 120)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.4, -(GRID / 2 + 0.5)),
       color=wall_color, parent=board)
Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.4, (GRID / 2 + 0.5)),
       color=wall_color, parent=board)
Entity(model='cube', scale=(1, 1.2, GRID), position=(-(GRID / 2 + 0.5), 0.4, 0),
       color=wall_color, parent=board)
Entity(model='cube', scale=(1, 1.2, GRID), position=((GRID / 2 + 0.5), 0.4, 0),
       color=wall_color, parent=board)

# ---------------------------------------------------------------- HUD
score_text = make_text('SCORE  0', (0, 0.42), 1.6, color.Color(255, 255, 255))
try:
    score_text.alignment = 'center'
except Exception:
    pass

game_over_text = make_text('GAME OVER', (0, 0.08), 3.0, color.Color(255, 90, 70))
game_over_text.visible = False
restart_text = make_text('press  R  to restart', (0, -0.06), 1.6, color.Color(255, 220, 120))
restart_text.visible = False

# ---------------------------------------------------------------- snake game
class SnakeGame:
    def __init__(self):
        self.snake = []
        self.head_entity = None
        self.body_entities = []
        self.food_entity = None
        self.food_pos = None
        self.direction = (0, 1)
        self.pending = []
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.interval = START_INTERVAL
        self.reset()

    # ---- setup / reset -------------------------------------------------
    def clear(self):
        if self.head_entity is not None:
            destroy(self.head_entity)
            self.head_entity = None
        for e in self.body_entities:
            destroy(e)
        self.body_entities = []
        if self.food_entity is not None:
            destroy(self.food_entity)
            self.food_entity = None

    def reset(self):
        self.clear()
        self.snake = [(10, 10), (10, 9), (10, 8)]      # head first, tail last
        self.direction = (0, 1)
        self.pending = []
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.interval = START_INTERVAL

        self.head_entity = Entity(model='cube', scale=(0.94, 0.94, 0.94),
                                  position=cell_pos(*self.snake[0]),
                                  color=HEAD_COLOR, parent=board)
        for cell in self.snake[1:]:
            self.body_entities.append(
                Entity(model='cube', scale=(0.86, 0.86, 0.86),
                       position=cell_pos(*cell), color=BODY_COLOR, parent=board))

        self.spawn_food()
        score_text.text = 'SCORE  0'
        game_over_text.visible = False
        restart_text.visible = False

    # ---- food ----------------------------------------------------------
    def spawn_food(self):
        occupied = set(self.snake)
        free = [(gx, gz) for gx in range(GRID) for gz in range(GRID)
                if (gx, gz) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  position=cell_pos(*self.food_pos),
                                  color=FOOD_COLOR, parent=board)

    # ---- input ---------------------------------------------------------
    def steer(self, d):
        last = self.pending[-1] if self.pending else self.direction
        if d == last or d == opposite(last):
            return
        if len(self.pending) < 3:
            self.pending.append(d)

    # ---- one grid step -------------------------------------------------
    def step(self):
        while self.pending:
            d = self.pending.pop(0)
            if d != self.direction and d != opposite(self.direction):
                self.direction = d
                break

        old_head = self.snake[0]
        nx = old_head[0] + self.direction[0]
        nz = old_head[1] + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return

        eating = (nx, nz) == self.food_pos
        body_to_check = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body_to_check:
            self.die()
            return

        self.snake.insert(0, (nx, nz))
        self.head_entity.position = cell_pos(nx, nz)

        # old head becomes the neck
        self.body_entities.insert(0, Entity(model='cube', scale=(0.86, 0.86, 0.86),
                                            position=cell_pos(*old_head),
                                            color=BODY_COLOR, parent=board))

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP)
            if self.food_entity is not None:
                destroy(self.food_entity)
                self.food_entity = None
            score_text.text = 'SCORE  %d' % self.score
            self.spawn_food()
        else:
            tail = self.snake.pop()
            destroy(self.body_entities.pop())

    def die(self):
        self.alive = False
        self.head_entity.color = color.Color(255, 80, 70)
        game_over_text.visible = True
        restart_text.visible = True

    def win(self):
        self.alive = False
        game_over_text.text = 'YOU WIN!'
        game_over_text.visible = True
        restart_text.visible = True

    # ---- per frame -----------------------------------------------------
    def update(self):
        if self.food_entity is not None:
            t = pytime.time()
            self.food_entity.rotation_y += 90 * pytime.dt if False else 0
            self.food_entity.rotation_y = (self.food_entity.rotation_y + 100 * (pytime.time() - self._last)) if False else self.food_entity.rotation_y
            self.food_entity.rotation_y += 120 * (pytime.time() - getattr(self, '_prev', pytime.time()))
            self._prev = pytime.time()
            self.food_entity.y = 0.45 + math.sin(t * 3.0) * 0.12

        if not self.alive:
            return

        self.timer += pytime.time() - getattr(self, '_prev_time', pytime.time())
        self._prev_time = pytime.time()

        steps = 0
        while self.timer >= self.interval and self.alive and steps < 4:
            self.timer -= self.interval
            self.step()
            steps += 1


game = SnakeGame()
game._prev = pytime.time()
game._prev_time = pytime.time()
setup_camera()

# ---------------------------------------------------------------- keys
KEYMAP = {
    'up': (0, 1), 'w': (0, 1),
    'down': (0, -1), 's': (0, -1),
    'left': (-1, 0), 'a': (-1, 0),
    'right': (1, 0), 'd': (1, 0),
}


def input(key):
    if key == 'escape':
        application.quit()
        return
    if key == 'r':
        game.reset()
        return
    d = KEYMAP.get(key.lower() if isinstance(key, str) else key)
    if d is not None and game.alive:
        game.steer(d)


def update():
    game.update()


app.run()
