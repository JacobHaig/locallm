from ursina import *
import random

# ----------------------------------------------------------------------
# 3D Snake — single file, Ursina engine
# 20x20 board, arrows/WASD steer, R restarts, speed ramps up as you eat
# ----------------------------------------------------------------------

GRID = 20                      # board is GRID x GRID cells
HALF = (GRID - 1) / 2.0        # centre offset so the board is around the origin

BASE_INTERVAL = 0.20           # seconds per step at the start
MIN_INTERVAL = 0.065           # fastest allowed step
START_LENGTH = 3

KEYMAP = {
    'up arrow':    (0, -1), 'w': (0, -1),
    'down arrow':  (0,  1), 's': (0,  1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1,  0), 'd': (1,  0),
}


def cell_to_world(cx, cz, y=0.0):
    """Convert grid cell (x, z) to a world position."""
    return Vec3(cx - HALF, y, cz - HALF)


# ----------------------------------------------------------------------
#  board / scenery
# ----------------------------------------------------------------------
def build_board():
    dark = Color(38, 48, 62)
    light = Color(52, 64, 82)

    Entity(model='cube', position=(0, -0.25, 0), scale=(GRID + 10, 0.1, GRID + 10),
           color=Color(18, 22, 30), shadow=False)

    for z in range(GRID):
        for x in range(GRID):
            Entity(model='cube',
                   scale=(1, 0.1, 1),
                   position=(x - HALF, -0.05, z - HALF),
                   color=light if (x + z) % 2 == 0 else dark,
                   shadow=False)

    wall = Color(120, 84, 60)
    off = GRID / 2.0 + 0.5
    Entity(model='cube', position=(0, 0.3, -off), scale=(GRID + 2, 0.6, 1), color=wall)
    Entity(model='cube', position=(0, 0.3, off),  scale=(GRID + 2, 0.6, 1), color=wall)
    Entity(model='cube', position=(-off, 0.3, 0), scale=(1, 0.6, GRID + 2), color=wall)
    Entity(model='cube', position=(off, 0.3, 0),  scale=(1, 0.6, GRID + 2), color=wall)


# ----------------------------------------------------------------------
#  snake
# ----------------------------------------------------------------------
class Snake:
    def __init__(self, game):
        self.game = game
        self.segments = []
        self.cells = []          # cells[0] == head, last == tail
        self.direction = Vec2(0, -1)
        self.pending_direction = Vec2(0, -1)
        self.timer = 0.0
        self.reset()

    # --- construction -------------------------------------------------
    def _clear(self):
        for seg in list(self.segments):
            destroy(seg)
        self.segments = []
        self.cells = []

    def _make_segment(self, cx, cz, is_head=False):
        ent = Entity(model='cube',
                     origin_y=-0.5,
                     scale=0.95 if is_head else 0.88,
                     color=color.lime if is_head else color.green,
                     position=cell_to_world(cx, cz))
        self.segments.append(ent)
        return ent

    def reset(self):
        self._clear()
        start = GRID // 2
        self.direction = Vec2(0, -1)
        self.pending_direction = Vec2(0, -1)
        self.timer = 0.0
        for i in range(START_LENGTH):
            cx, cz = start, start + i
            self.cells.append((cx, cz))
            self._make_segment(cx, cz, is_head=(i == 0))

    # --- helpers ------------------------------------------------------
    def set_direction(self, d):
        """d is a (x, z) tuple. Ignore direct reversals."""
        if d[0] == -self.direction.x and d[1] == -self.direction.y:
            return
        self.pending_direction = Vec2(d)

    def _refresh(self):
        for i, (cx, cz) in enumerate(self.cells):
            self.segments[i].position = cell_to_world(cx, cz)

    # --- one step -----------------------------------------------------
    def step(self):
        self.direction = self.pending_direction
        hx, hz = self.cells[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.y)

        game = self.game
        eating = (nx, nz) == game.food_cell

        # wall
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            game.game_over(False)
            return

        # self (tail cell frees up this tick unless we grow)
        body = self.cells if eating else self.cells[:-1]
        if (nx, nz) in body:
            game.game_over(False)
            return

        self.cells.insert(0, (nx, nz))

        if eating:
            tail = self.cells[-1]                 # keeps growing
            self._make_segment(tail[0], tail[1])
            game.eat()
        else:
            tail = self.cells.pop()
            destroy(self.segments.pop())

        self._refresh()


# ----------------------------------------------------------------------
#  game logic
# ----------------------------------------------------------------------
class Game:
    def __init__(self):
        self.food = Entity(model='cube', scale=0.75, origin_y=-0.5,
                           color=color.red, rotation_y=45)
        self.snake = Snake(self)
        self.score = 0
        self.interval = BASE_INTERVAL
        self.state = 'playing'
        self.food_cell = None
        self.spawn_food()

        self.hud_score = Text(text='', parent=camera.ui, position=(-0.87, 0.44),
                              scale=1.7, origin=(-0.5, 0.5), color=color.white)
        self.hud_speed = Text(text='', parent=camera.ui, position=(-0.87, 0.37),
                              scale=1.0, origin=(-0.5, 0.5), color=color.light_gray)
        self.hud_help = Text(text='ARROWS / WASD  steer      R  restart      ESC  quit',
                             parent=camera.ui, position=(0, -0.45), scale=1.1,
                             origin=(0.5, 0.5), color=color.gray)
        self.overlay = Text(text='', parent=camera.ui, position=(0, 0.04),
                            scale=3.4, origin=(0.5, 0.5), color=color.orange)
        self.overlay_sub = Text(text='', parent=camera.ui, position=(0, -0.06),
                                scale=1.4, origin=(0.5, 0.5), color=color.white)
        self.update_hud()

    # --- food ---------------------------------------------------------
    def spawn_food(self):
        occupied = set(self.snake.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.game_over(True)
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(self.food_cell[0], self.food_cell[1])

    def eat(self):
        self.score += 1
        self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.005)
        self.spawn_food()

    # --- states -------------------------------------------------------
    def game_over(self, won=False):
        if self.state != 'playing':
            return
        self.state = 'won' if won else 'over'
        self.overlay.text = 'YOU WIN!' if won else 'GAME OVER'
        self.overlay.color = color.lime if won else color.orange
        self.overlay_sub.text = 'score {}   —   press R to restart'.format(self.score)
        self.update_hud()

    def restart(self):
        self.snake.reset()
        self.score = 0
        self.interval = BASE_INTERVAL
        self.state = 'playing'
        self.overlay.text = ''
        self.overlay_sub.text = ''
        self.food.rotation_y = 45
        self.spawn_food()
        self.update_hud()

    def update_hud(self):
        self.hud_score.text = 'SCORE  {}'.format(self.score)
        self.hud_speed.text = 'length {}     speed {:.1f}'.format(
            len(self.snake.cells), 1.0 / self.interval)

    # --- frame --------------------------------------------------------
    def update(self):
        dt = time_delta()
        if self.state == 'playing':
            self.snake.timer += dt
            while self.state == 'playing' and self.snake.timer >= self.interval:
                self.snake.timer -= self.interval
                self.snake.step()
            self.update_hud()

        self.food.rotation_y += dt * 80.0
        self.food.position.y = 0.10 + abs(sin(time.time() * 3.0)) * 0.18


# ----------------------------------------------------------------------
#  setup
# ----------------------------------------------------------------------
app = Ursina()
window.title = '3D Snake'
window.size = (1280, 720)
window.color = Color(14, 16, 22)
window.exit_button.visible = False
window.fps_counter.enabled = False

AmbientLight(color=color.rgb(90, 95, 110))
DirectionalLight(rotation=(50, -30, 0), color=color.white, shadows=True)

camera.position = (0, 20, 20)
camera.rotation = (45, 0, 0)
camera.fov = 60

build_board()
game = Game()


def input(key):
    k = key.lower()
    if k in KEYMAP:
        game.snake.set_direction(KEYMAP[k])
    elif k == 'r':
        game.restart()
    elif k == 'escape':
        application.quit()


app.run()
