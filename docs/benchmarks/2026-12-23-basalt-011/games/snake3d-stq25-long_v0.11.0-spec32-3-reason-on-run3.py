from ursina import *
from ursina.shaders import lit_with_shadows_shader

# ---------------- tunables ----------------
GRID = 20          # 20 x 20 board
CELL = 1.0         # size of one cell in world units
START_SPEED = 4.0  # steps per second at the beginning
MAX_SPEED = 11.0   # fastest the snake will ever go
FOOD_COLOR = color.red
SNAKE_COLOR = color.lime
HEAD_COLOR = color.azure

WALLS = ((GRID * CELL) / 2) * (GRID - 1) / GRID   # 9.5 -> outer ring of cells

# a few direction keys are shared with the built-in editor camera,
# so make sure it cannot steal them
try:
    held_keys = set()
except Exception:
    pass

app = Ursina()

Window.title = '3D Snake'
window.borderless = False
window.exit_on_esc = False
scene.clear_color = color.rgb(24, 26, 34)
scene.fog_density = 0

camera.position = (0, 22, -21)
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation = (46, 0, 0)

sun = DirectionalLight()
sun.look_at(Vec3(1, -2, -1))
sky = Sky(color=color.rgb(30, 40, 70))

# ---------------- board ----------------
board = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL), y=-0.02,
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(70, 80, 100), shader=lit_with_shadows_shader)

for i in range(GRID):
    p = (i - (GRID - 1) / 2) * CELL
    Entity(model='cube', scale=(GRID * CELL + 1, 0.6, 0.5), y=0.2, z=WALLS + 0.4,
           color=color.rgb(200, 120, 70))
    Entity(model='cube', scale=(GRID * CELL + 1, 0.6, 0.5), y=0.2, z=-WALLS - 0.4,
           color=color.rgb(200, 120, 70))
    Entity(model='cube', scale=(0.5, 0.6, GRID * CELL + 1), y=0.2, x=WALLS + 0.4,
           color=color.rgb(200, 120, 100))
    Entity(model='cube', scale=(0.5, 0.6, GRID * CELL + 1), y=0.2, x=-WALLS - 0.4,
           color=color.rgb(200, 120, 100))

# ---------------- ui ----------------
score_text = Text(text='Score: 0', x=-0.46, y=0.45, scale=1.2, color=color.white,
                  parent=camera.ui)
speed_text = Text(text='Speed: 4.0', x=0.22, y=0.45, scale=1.2, color=color.white,
                  parent=camera.ui)
hint_text = Text(text='Arrows / WASD to steer   -   R to restart',
                 x=-0.46, y=-0.46, scale=1.0, color=color.gray, parent=camera.ui)
over_text = Text(text='GAME OVER', x=0, y=0.06, scale=3, anchor=Vec2(0.5, 0.5),
                 color=color.orange, parent=camera.ui)
over_text.enabled = False


def world_pos(cell):
    return Vec3((cell[0] - (GRID - 1) / 2) * CELL, 0.5,
                (cell[1] - (GRID - 1) / 2) * CELL)


def random_free_cell(occupied):
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in occupied]
    return random.choice(free) if free else None


# ---------------- game ----------------
class SnakeGame(Entity):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.snake = []
        self.segments = []
        self.food = None
        self.direction = Vec2(0, 1)
        self.pending = self.direction
        self.speed = START_SPEED
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.new_game()

    # ---------- setup ----------
    def new_game(self):
        for s in self.segments:
            destroy(s)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.snake = [(GRID // 2, GRID // 2 - 1), (GRID // 2, GRID // 2 - 2),
                      (GRID // 2, GRID // 2 - 3)]
        self.direction = Vec2(0, 1)
        self.pending = self.direction
        self.speed = START_SPEED
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        over_text.enabled = False
        for cell in self.snake:
            self._add_segment(cell, head=(cell == self.snake[0]))
        self.spawn_food()
        self.update_ui()

    def _add_segment(self, cell, head=False):
        seg = Entity(model='cube', scale=(CELL * 0.92,) * 3,
                     position=world_pos(cell),
                     color=HEAD_COLOR if head else SNAKE_COLOR,
                     shader=lit_with_shadows_shader)
        self.segments.append(seg)
        return seg

    def spawn_food(self):
        cell = random_free_cell(set(self.snake))
        if cell is None:
            return
        self.food = Entity(model='cube', scale=(CELL * 0.7,) * 3,
                           position=world_pos(cell), color=FOOD_COLOR,
                           shader=lit_with_shadows_shader)
        self.food_cell = cell

    def update_ui(self):
        score_text.text = 'Score: %d' % self.score
        speed_text.text = 'Speed: %.1f' % self.speed

    # ---------- input ----------
    def input(self, key):
        if key == 'r':
            self.new_game()
            return
        if self.game_over:
            return
        dirs = {'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
                'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
                'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
                'right arrow': Vec2(1, 0), 'd': Vec2(1, 0)}
        new = dirs.get(key.lower())
        if new is None:
            return
        # never allow an instant 180 degree turn
        if new + self.direction == Vec2(0, 0):
            return
        self.pending = new

    # ---------- logic ----------
    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        step = 1.0 / self.speed
        while self.timer >= step:
            self.timer -= step
            self._step()
            if self.game_over:
                break
        if self.food:
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + math.sin(time.time() * 4) * 0.15

    def _step(self):
        self.direction = self.pending
        head = self.snake[0]
        nxt = (head[0] + int(self.direction.x), head[1] + int(self.direction.y))

        # wall
        if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID):
            self._die()
            return

        grew = nxt == getattr(self, 'food_cell', None)

        # self (the tail cell is freed this step unless we grow)
        cells = self.snake if grew else self.snake[:-1]
        if nxt in cells:
            self._die()
            return

        self.snake.insert(0, nxt)
        self.segments.insert(0, self._add_segment(nxt, head=True))
        self.segments[1].color = SNAKE_COLOR
        self.segments[-1].color = HEAD_COLOR

        if grew:
            self.score += 1
            self.speed = min(MAX_SPEED, self.speed + 0.25)
            self.update_ui()
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            last = self.snake.pop()
            destroy(self.segments.pop())

    def _die(self):
        self.game_over = True
        over_text.enabled = True
        for s in self.segments:
            s.color = color.rgb(200, 60, 60)


game = SnakeGame()

app.run()
