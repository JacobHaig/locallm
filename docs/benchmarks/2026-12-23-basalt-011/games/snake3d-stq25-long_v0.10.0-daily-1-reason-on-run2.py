from ursina import *
import random
import math

# ---------------------------------------------------------------- config ---
GRID_SIZE = 20          # 20 x 20 cells
CELL = 1.0              # world units per cell
HALF = (GRID_SIZE - 1) / 2.0

BASE_STEP_TIME = 0.22   # seconds per move at the start
MIN_STEP_TIME = 0.07    # fastest allowed
STEP_DECREASE = 0.006   # how much faster it gets per food eaten


def cell_to_world(cx, cz):
    """Grid cell -> world position (cube centre, y = 0.5)."""
    return ((cx - HALF) * CELL, 0.5, (cz - HALF) * CELL)


def ui_text(text, **kwargs):
    """Create a Text object that is drawn as on-screen UI, wherever the
    installed Ursina version keeps its ui canvas."""
    try:
        return Text(text=text, parent=camera.ui, **kwargs)
    except AttributeError:
        try:
            return Text(text=text, parent=scene.ui, **kwargs)
        except AttributeError:
            return Text(text=text, **kwargs)


# ----------------------------------------------------------------- board ---
class Board(Entity):
    def __init__(self):
        super().__init__()

        # big ground slab
        Entity(parent=self, model='cube', scale=(GRID_SIZE + 2, 1, GRID_SIZE + 2),
               y=-0.5, color=color.rgb(22, 38, 26))

        # checkerboard tiles
        light = color.rgb(70, 140, 78)
        dark = color.rgb(48, 104, 58)
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                wx, _, wz = cell_to_world(x, z)
                Entity(parent=self, model='cube', scale=(0.98, 0.08, 0.98),
                       position=(wx, 0.04, wz),
                       color=light if (x + z) % 2 == 0 else dark)

        # walls around the play field
        wall = color.rgb(190, 200, 210)
        Entity(parent=self, model='cube', scale=(1, 1, GRID_SIZE + 2),
               position=(-(HALF + 1), 0.5, 0), color=wall)
        Entity(parent=self, model='cube', scale=(1, 1, GRID_SIZE + 2),
               position=(HALF + 1, 0.5, 0), color=wall)
        Entity(parent=self, model='cube', scale=(GRID_SIZE, 1, 1),
               position=(0, 0.5, -(HALF + 1)), color=wall)
        Entity(parent=self, model='cube', scale=(GRID_SIZE, 1, 1),
               position=(0, 0.5, HALF + 1), color=wall)


# ------------------------------------------------------------------ game ---
class SnakeGame:
    def __init__(self):
        self.board = Board()
        self.food = Entity(model='cube', scale=0.75, color=color.red,
                           rotation=(0, 45, 0))
        self.food_base = Vec3(0, 0.6, 0)

        self.segments = []
        self.body = []
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.food_cell = (0, 0)

        self.score = 0
        self.step_time = BASE_STEP_TIME
        self.timer = 0.0
        self.alive = True

        self.score_text = ui_text('Score: 0', position=(-0.85, 0.45),
                                  scale=2, color=color.white)
        self.hint_text = ui_text('Arrows / WASD - steer   |   R - restart',
                                 position=(-0.85, 0.40), scale=1.2,
                                 color=color.gray)
        self.message_text = ui_text('', position=(0, 0.30), origin=(0, 0),
                                    scale=2.2, color=color.red)
        self.message_text.enabled = False

        self.reset()

    # ---------------------------------------------------------- lifecycle ---
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []

        start = GRID_SIZE // 2
        self.body = [(start, start), (start - 1, start), (start - 2, start)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.step_time = BASE_STEP_TIME
        self.timer = 0.0
        self.alive = True

        self.food.enabled = True
        self.spawn_food()
        self.sync_segments(snap=True)

        self.score_text.text = 'Score: 0'
        self.message_text.enabled = False
        self.message_text.text = ''

    def spawn_food(self):
        occupied = set(self.body)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end_game('YOU WIN!  press R to play again')
            self.food.enabled = False
            return
        self.food_cell = random.choice(free)
        wx, _, wz = cell_to_world(*self.food_cell)
        self.food_base = Vec3(wx, 0.6, wz)
        self.food.position = self.food_base

    # ------------------------------------------------------------- input ---
    def read_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            return (0, 1)
        if held_keys['down arrow'] or held_keys['s']:
            return (0, -1)
        if held_keys['left arrow'] or held_keys['a']:
            return (-1, 0)
        if held_keys['right arrow'] or held_keys['d']:
            return (1, 0)
        return None

    def set_direction(self, d):
        cur = self.direction
        pend = self.pending_direction
        if (d[0] == -cur[0] and d[1] == -cur[1]):
            return                       # would reverse the snake
        if (d[0] == -pend[0] and d[1] == -pend[1]):
            return                       # double turn within one step
        self.pending_direction = d

    # ------------------------------------------------------------- logic ---
    def step(self):
        self.direction = self.pending_direction
        hx, hz = self.body[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.end_game('CRASHED INTO A WALL!  press R to restart')
            return

        eating = (nx, nz) == self.food_cell
        # the tail cell frees up this turn unless we grow
        cells_to_check = self.body if eating else self.body[:-1]
        if (nx, nz) in cells_to_check:
            self.end_game('YOU BIT YOURSELF!  press R to restart')
            return

        self.body.insert(0, (nx, nz))

        if eating:
            self.score += 1
            self.score_text.text = 'Score: {}'.format(self.score)
            self.step_time = max(MIN_STEP_TIME,
                                 BASE_STEP_TIME - self.score * STEP_DECREASE)
            self.spawn_food()
        else:
            self.body.pop()

    def end_game(self, message):
        self.alive = False
        self.message_text.text = message
        self.message_text.enabled = True
        n = max(1, len(self.segments))
        for i, e in enumerate(self.segments):
            e.color = color.lerp(color.red, color.maroon, i / n)

    # ---------------------------------------------------------- visuals ---
    def sync_segments(self, snap=False):
        n = len(self.body)
        while len(self.segments) > n:
            destroy(self.segments.pop())
        while len(self.segments) < n:
            e = Entity(model='cube', scale=0.9, color=color.green)
            e.position = Vec3(cell_to_world(*self.body[-1]))
            self.segments.append(e)

        speed = CELL / max(self.step_time, 0.0001)
        for i, e in enumerate(self.segments):
            target = Vec3(cell_to_world(*self.body[i]))
            if snap:
                e.position = target
            else:
                e.position = Vec3.moveTowards(e.position, target,
                                              speed * time.dt)
            if self.alive:
                if i == 0:
                    e.color = color.lime
                else:
                    e.color = color.lerp(color.green, color.teal,
                                         min(1.0, i / max(1, n)))

    # ------------------------------------------------------------ update ---
    def update(self):
        if self.alive:
            d = self.read_input()
            if d is not None:
                self.set_direction(d)

            self.timer += time.dt
            if self.timer >= self.step_time:
                self.timer = 0.0
                self.step()

            self.sync_segments()
        else:
            self.sync_segments()
            if held_keys['r']:
                self.reset()

        # food animation
        if self.food.enabled:
            self.food.rotation_y += 120 * time.dt
            self.food.position = self.food_base + Vec3(
                0, math.sin(time.time() * 3.0) * 0.12, 0)


# ------------------------------------------------------------------ app ----
app = Ursina(title='3D Snake', size=(1280, 720))

window.exit_button.visible = False
window.fps_counter.enabled = False

camera.fov = 60
camera.position = (0, 20, -22)
camera.rotation = (45, 0, 0)

light = DirectionalLight()
light.rotation = (55, -25, 0)

game = SnakeGame()


def update():
    game.update()


def input(key):
    if key == 'escape':
        application.quit()
    if key == 'r' and not game.alive:
        game.reset()


app.run()
