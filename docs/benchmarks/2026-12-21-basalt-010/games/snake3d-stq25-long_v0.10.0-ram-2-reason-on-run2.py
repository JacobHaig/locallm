from ursina import *
import random

# ----------------------------------------------------------------------
# 3D Snake - Ursina engine
# pip install ursina
# ----------------------------------------------------------------------

GRID = 20                 # 20x20 cells
BASE_INTERVAL = 0.22      # seconds per step at the start
MIN_INTERVAL = 0.07       # fastest allowed interval
INTERVAL_STEP = 0.008     # how much faster the game gets per food

BODY_COLOR = color.rgb(52, 168, 84)
HEAD_COLOR = color.rgb(120, 255, 140)
FOOD_COLOR = color.rgb(235, 60, 60)

app = Ursina()

window.title = '3D Snake  (Arrows / WASD to steer, R to restart)'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ------------------------------- camera --------------------------------
camera.position = (0, 24, 26)
camera.look_at(Vec3(0, 0, 0))

# ------------------------------- board ---------------------------------
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.21,
       color=color.rgb(38, 62, 46), texture=None)

# thin grid lines
line_color = color.rgb(80, 118, 96)
for i in range(GRID + 1):
    o = i - GRID / 2
    Entity(model='cube', scale=(0.035, 0.02, GRID), position=(o, 0.0, 0),
           color=line_color, texture=None)
    Entity(model='cube', scale=(GRID, 0.02, 0.035), position=(0, 0.0, o),
           color=line_color, texture=None)

# border walls so the edges are obvious
wall_color = color.rgb(130, 130, 155)
wall_h, wall_t = 0.8, 0.4
Entity(model='cube', scale=(GRID + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, -GRID / 2 - wall_t / 2), color=wall_color, texture=None)
Entity(model='cube', scale=(GRID + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, GRID / 2 + wall_t / 2), color=wall_color, texture=None)
Entity(model='cube', scale=(wall_t, wall_h, GRID),
       position=(-GRID / 2 - wall_t / 2, wall_h / 2, 0), color=wall_color, texture=None)
Entity(model='cube', scale=(wall_t, wall_h, GRID),
       position=(GRID / 2 + wall_t / 2, wall_h / 2, 0), color=wall_color, texture=None)

# ------------------------------- HUD -----------------------------------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.7,
                  color=color.white, font='Vera')
help_text = Text(text='Arrows / WASD  -  steer        R  -  restart',
                 position=(-0.87, -0.45), scale=1.1,
                 color=color.gray, font='Vera')
gameover_text = Text(text='GAME OVER\n\npress  R  to restart',
                     position=(0, 0), scale=3.0, origin=(0, 0),
                     color=color.rgb(255, 90, 90), font='Vera')
gameover_text.enabled = False


def cell_to_world(x, z):
    """Grid cell (0..GRID-1) -> world position of the cube centre."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.entities = []
        self.food_entity = None
        self.food = None
        self.reset()

    # -------------------------------------------------------------- reset
    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []

        if self.food_entity is not None:
            destroy(self.food_entity)
            self.food_entity = None
        self.food = None

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]  # head first
        self.direction = (1, 0)
        self.pending_dir = None
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.alive = True

        for i, cell in enumerate(self.snake):
            self.entities.append(self._make_segment(cell, head=(i == 0)))

        self.spawn_food()
        score_text.text = 'Score: 0'
        gameover_text.enabled = False

    # ---------------------------------------------------------- helpers
    def _make_segment(self, cell, head=False):
        return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=cell_to_world(*cell),
                      color=HEAD_COLOR if head else BODY_COLOR,
                      texture=None)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake and (x, z) != self.food]
        if not free:                      # board completely filled -> win-ish
            self.food = None
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            return

        self.food = random.choice(free)
        if self.food_entity is not None:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                                  position=cell_to_world(*self.food),
                                  color=FOOD_COLOR, texture=None)

    # ------------------------------------------------------------ input
    def on_key(self, key):
        if key in ('up arrow', 'w'):
            self.steer((0, 1))
        elif key in ('down arrow', 's'):
            self.steer((0, -1))
        elif key in ('left arrow', 'a'):
            self.steer((-1, 0))
        elif key in ('right arrow', 'd'):
            self.steer((1, 0))
        elif key == 'r':
            self.reset()

    def steer(self, d):
        if not self.alive:
            return
        dx, dz = self.direction
        if (d[0] == -dx and d[1] == -dz):   # no 180 degree turns
            return
        self.pending_dir = d

    # ------------------------------------------------------------- step
    def step(self):
        if self.pending_dir is not None:
            self.direction = self.pending_dir
            self.pending_dir = None

        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game()
            return

        eats = self.food is not None and (nx, nz) == self.food
        body = self.snake if eats else self.snake[:-1]

        # self collision
        if (nx, nz) in body:
            self.end_game()
            return

        # grow / move
        if self.entities:
            self.entities[0].color = BODY_COLOR
        self.entities.insert(0, self._make_segment((nx, nz), head=True))
        self.snake.insert(0, (nx, nz))

        if eats:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - INTERVAL_STEP)
            self.spawn_food()
            score_text.text = ('Score: %d    Speed: %.1f steps/s'
                               % (self.score, 1.0 / self.interval))
        else:
            self.snake.pop()
            destroy(self.entities.pop())

    def end_game(self):
        self.alive = False
        gameover_text.enabled = True
        if self.food_entity is not None:
            self.food_entity.color = color.gray

    # ----------------------------------------------------------- update
    def update(self):
        if not self.alive:
            return

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

        if self.food_entity is not None:
            self.food_entity.rotation_y += time.dt * 120
            s = 0.78 + 0.12 * (1 + math.sin(time.time() * 5)) / 2 + 0.06
            self.food_entity.scale = (s, s, s)


game = SnakeGame()


def input(key):
    game.on_key(key)


def update():
    game.update()


app.run()
