from ursina import *
import random

GRID_SIZE = 20
CELL = 1.0
BOARD_W = GRID_SIZE * CELL
HALF = (GRID_SIZE - 1) / 2.0

BASE_STEP = 0.34          # seconds per move at score 0
MIN_STEP = 0.10           # fastest speed
SPEED_DECREASE = 0.012    # how much faster each food makes the snake

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(12, 14, 24)

# ---------------------------------------------------------------- camera ----
cam = EditorCamera(enabled=False)   # camera renders, but ignores WASD / mouse
cam.position = (0, 21, -21)
cam.rotation = (45, 0, 0)
cam.fov = 55

light = DirectionalLight(y=30, rotation=(50, -30, 0), shadow=True)
DirectionalLight(y=20, rotation=(-40, 140, 0), color=color.rgba(90, 100, 140, 1))
AmbientLight(color=color.rgb(70, 75, 95), intensity=.35)

# ------------------------------------------------------------------ board ---
board = Entity(model='plane', scale=(BOARD_W, 1, BOARD_W), y=0,
               color=color.rgb(46, 52, 70),
               shader=lit_with_shadows_shader, collider='box')

for i in range(GRID_SIZE + 1):
    offset = -BOARD_W / 2 + i * CELL
    Entity(parent=board, model='cube', position=(offset, 0.02, 0), scale=(0.035, 0.02, BOARD_W),
           color=color.rgb(72, 80, 104), unlit=True)
    Entity(parent=board, model='cube', position=(0, 0.02, offset), scale=(BOARD_W, 0.02, 0.035),
           color=color.rgb(72, 80, 104), unlit=True)

for w in (Entity(parent=board, model='cube', scale=(BOARD_W + 1.2, 1.4, 0.6),
                 position=(0, 0.7, (GRID_SIZE / 2) * CELL + 0.3),
                 color=color.rgb(92, 102, 132), shader=lit_with_shadows_shader),
          Entity(parent=board, model='cube', scale=(BOARD_W + 1.2, 1.4, 0.6),
                 position=(0, 0.7, -(GRID_SIZE / 2) * CELL - 0.3),
                 color=color.rgb(92, 102, 132), shader=lit_with_shadows_shader),
          Entity(parent=board, model='cube', scale=(0.6, 1.4, BOARD_W + 1.2),
                 position=((GRID_SIZE / 2) * CELL + 0.3, 0.7, 0),
                 color=color.rgb(92, 102, 132), shader=lit_with_shadows_shader),
          Entity(parent=board, model='cube', scale=(0.6, 1.4, BOARD_W + 1.2),
                 position=(-(GRID_SIZE / 2) * CELL - 0.3, 0.7, 0),
                 color=color.rgb(92, 102, 132), shader=lit_with_shadows_shader)):
    w.double_sided = True

# ------------------------------------------------------------------- hud ----
score_text = Text(text='Score: 0', x=-0.88, y=0.92, scale=2.4, origin=(-0.5, 0.5),
                  color=color.white, font='VeraMono.ttf', look_at=cam)
speed_text = Text(text='Speed: 1', x=0.88, y=0.92, scale=1.8, origin=(0.5, 0.5),
                  color=color.rgba(180, 220, 255, 255), font='VeraMono.ttf', look_at=cam)
center_text = Text(text='', y=0, scale=3.2, color=color.white, origin=(0, 0),
                   font='VeraMono.ttf', look_at=cam)

# ------------------------------------------------------------------ game ----
class SnakeGame:
    def __init__(self):
        self.segments = []
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.alive = True
        self.paused = False
        self.score = 0
        self.timer = 0.0
        self.start()

    # ------------------------------------------------------------- setup ----
    def start(self):
        self.clear_entities()
        self.score = 0
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.alive = True
        self.paused = False
        self.timer = 0.0

        start_row = GRID_SIZE // 2
        for i, cx in enumerate((9, 8, 7)):
            self.segments.append(self.make_segment((cx, start_row), is_head=(i == 0)))

        self.spawn_food()
        self.refresh_hud()
        center_text.text = ''

    def clear_entities(self):
        for e in list(self.segments) + ([self.food_entity] if self.food_entity else []):
            destroy(e)
        self.segments = []
        self.food_entity = None

    def make_segment(self, cell, is_head=False):
        pos = self.world(cell)
        return Entity(model='cube', scale=CELL * 0.92, position=pos,
                      color=color.rgb(70, 220, 130) if is_head else color.rgb(45, 175, 100),
                      shader=lit_with_shadows_shader)

    @staticmethod
    def world(cell):
        cx, cz = cell
        return Vec3((cx - HALF) * CELL, CELL * 0.5, (cz - HALF) * CELL)

    # --------------------------------------------------------------- food ---
    def free_cells(self):
        taken = set(self.segments_cells())
        return [c for c in ((x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE))
                if c not in taken]

    def segments_cells(self):
        return [e.cell for e in self.segments]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.win()
            return
        cell = random.choice(cells)
        self.food_entity = Entity(model='cube', scale=CELL * 0.7, position=self.world(cell),
                                  color=color.rgb(255, 80, 80),
                                  shader=lit_with_shadows_shader)

    # ---------------------------------------------------------------- input -
    def queue_direction(self, d):
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return                       # cannot reverse into yourself
        self.pending = d

    # ----------------------------------------------------------------- step --
    def step(self):
        self.direction = self.pending
        hx, hz = self.segments[0].cell
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.die('Hit the wall!')
            return

        new_cell = (nx, nz)
        growing = (self.food_entity is not None and new_cell == self.food_entity.cell)

        body = self.segments_cells()
        if new_cell in body[:len(body) - 1 if not growing else len(body)]:
            self.die('Bit yourself!')
            return

        head = self.make_segment(new_cell, is_head=True)
        head.cell = new_cell
        self.segments[0].color = color.rgb(45, 175, 100)
        self.segments.insert(0, head)

        if growing:
            self.score += 1
            self.refresh_hud()
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            tail = self.segments.pop()
            destroy(tail)

    def die(self, reason):
        self.alive = False
        for e in self.segments:
            e.color = color.rgb(200, 70, 70)
        center_text.text = 'GAME OVER\n{}\nScore: {}\n\nPress R to restart'.format(reason, self.score)

    def win(self):
        self.alive = False
        center_text.text = 'YOU WIN!\nScore: {}\n\nPress R to restart'.format(self.score)

    def refresh_hud(self):
        score_text.text = 'Score: {}'.format(self.score)
        speed_text.text = 'Speed: {:.1f}'.format(1.0 + self.score * 0.15)

    def step_interval(self):
        return max(MIN_STEP, BASE_STEP - self.score * SPEED_DECREASE)

    # -------------------------------------------------------------- update --
    def update(self):
        if not self.alive:
            return
        self.timer += time.dt
        interval = self.step_interval()
        while self.timer >= interval and self.alive and not self.paused:
            self.timer -= interval
            self.step()
            interval = self.step_interval()


def input(key):
    if key in ('up arrow', 'w'):
        game.queue_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.queue_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.queue_direction((1, 0))
    elif key == 'r':
        game.start()
    elif key == 'p':
        game.paused = not game.paused
        center_text.text = 'PAUSED' if game.paused else ''


game = SnakeGame()


def update():
    game.update()


app.run()
