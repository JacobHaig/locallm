from ursina import *
import random
import math

# ---------------------------------------------------------------- config ---
GRID = 20                 # 20 x 20 cells
START_LEN = 3             # starting snake length
BASE_STEP = 0.20          # seconds per step at score 0
MIN_STEP = 0.075          # fastest allowed step time
STEP_DECREASE = 0.006     # how much faster the game gets per food eaten
MAX_PENDING = 2           # buffered turns (so quick double turns work)

DIRS = {
    'up':    (0, -1),
    'down':  (0, 1),
    'left':  (-1, 0),
    'right': (1, 0),
}

KEYMAP = {
    'w': 'up',          'up arrow': 'up',
    's': 'down',        'down arrow': 'down',
    'a': 'left',        'left arrow': 'left',
    'd': 'right',       'right arrow': 'right',
}


def cell_world(x, z, y=0.5):
    """Grid cell -> world position (board is centred on the origin)."""
    return Vec3(x - GRID / 2 + 0.5, y, z - GRID / 2 + 0.5)


def stripe_color(i):
    if i == 0:
        return color.rgb(205, 255, 130)          # head
    return color.rgb(88, 208, 108) if i % 2 else color.rgb(45, 160, 80)


# ------------------------------------------------------------------ game ---
class Snake3D(App):

    def __init__(self):
        super().__init__()

        window.title = '3D Snake  (Ursina)'
        window.color = color.rgb(12, 14, 22)
        window.exit_button.visible = False

        # camera looking down at an angle
        camera.position = (0, 19, 19)
        camera.rotation = (45, 0, 0)
        camera.fov = 60

        self.build_board()
        self.build_hud()

        self.food = Entity(model='sphere', scale=(0.6, 0.6, 0.6),
                           color=color.rgb(235, 85, 85))
        self.food_pos = Vec3(0, 0.45, 0)
        self.food_cell = (0, 0)

        self.segments = []
        self.best = 0
        self.clock = 0.0
        self.reset()

    # ------------------------------------------------------------- world --
    def build_board(self):
        # ground slab (top surface at y = 0)
        Entity(model='cube', scale=(GRID, 0.4, GRID), position=(0, -0.2, 0),
               color=color.rgb(28, 56, 40))

        # grid lines
        line = color.rgb(70, 112, 82)
        for i in range(GRID + 1):
            p = i - GRID / 2
            Entity(model='cube', scale=(0.035, 0.02, GRID),
                   position=(p, 0.01, 0), color=line)
            Entity(model='cube', scale=(GRID, 0.02, 0.035),
                   position=(0, 0.01, p), color=line)

        # walls
        wall = color.rgb(150, 110, 85)
        Entity(model='cube', scale=(0.4, 0.8, GRID + 0.8),
               position=(-GRID / 2 - 0.2, 0.35, 0), color=wall)
        Entity(model='cube', scale=(0.4, 0.8, GRID + 0.8),
               position=(GRID / 2 + 0.2, 0.35, 0), color=wall)
        Entity(model='cube', scale=(GRID + 0.8, 0.8, 0.4),
               position=(0, 0.35, -GRID / 2 - 0.2), color=wall)
        Entity(model='cube', scale=(GRID + 0.8, 0.8, 0.4),
               position=(0, 0.35, GRID / 2 + 0.2), color=wall)

    def build_hud(self):
        self.score_text = Text(text='SCORE  0', position=(-0.88, 0.45), scale=1.5,
                               color=color.rgb(205, 255, 180), parent=camera.ui)
        self.info_text = Text(text='', position=(-0.88, 0.40), scale=1.0,
                              color=color.gray, parent=camera.ui)
        Text(text='3 D    S N A K E', position=(-0.17, 0.45), scale=1.5,
             color=color.rgb(120, 200, 140), parent=camera.ui)
        Text(text='Arrows / WASD - steer     R - restart     ESC - quit',
             position=(-0.44, -0.46), scale=1.0, color=color.gray, parent=camera.ui)
        self.overlay = Text(text='', position=(0, 0), scale=2.0, align='center',
                            color=color.rgb(255, 120, 120), parent=camera.ui,
                            visible=False)

    # ---------------------------------------------------------- lifecycle -
    def step_interval(self):
        return max(MIN_STEP, BASE_STEP - self.score * STEP_DECREASE)

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []

        mid = GRID // 2
        self.cells = [(mid + START_LEN - 1 - i, mid) for i in range(START_LEN)]
        self.cells_set = set(self.cells)
        self.prev_cells = list(self.cells)

        self.dir = DIRS['right']
        self.pending = []
        self.score = 0
        self.timer = 0.0
        self.clock = 0.0
        self.dead = False

        self.spawn_food()
        self.sync_segments()
        self.update_hud()
        self.overlay.visible = False

    def finish(self, message):
        self.dead = True
        self.best = max(self.best, self.score)
        for e in self.segments:
            e.color = color.rgb(215, 80, 80)
        self.overlay.text = ('GAME  OVER\n' + message +
                             '\n\nscore  ' + str(self.score) +
                             '        best  ' + str(self.best) +
                             '\n\npress   R   to restart')
        self.overlay.visible = True
        self.update_hud()

    # ------------------------------------------------------------- gameplay
    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells_set]
        if not free:                       # board completely filled
            self.food.visible = False
            self.finish('The board is full - YOU WIN!')
            return
        self.food_cell = random.choice(free)
        self.food.visible = True
        self.food_pos = cell_world(self.food_cell[0], self.food_cell[1], y=0.45)
        self.food.position = self.food_pos

    def step(self):
        if self.pending:
            self.dir = self.pending.pop(0)

        hx, hz = self.cells[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.finish('You crashed into a wall!')
            return

        eats = (nx, nz) == self.food_cell
        body = self.cells if eats else self.cells[:-1]   # tail cell vacates
        if (nx, nz) in body:
            self.finish('You ran into yourself!')
            return

        self.prev_cells = list(self.cells)
        self.cells.insert(0, (nx, nz))
        self.cells_set.add((nx, nz))

        if eats:
            self.score += 1
            self.spawn_food()
        else:
            tail = self.cells.pop()
            self.cells_set.discard(tail)

        self.sync_segments()
        self.update_hud()

    def sync_segments(self):
        while len(self.segments) < len(self.cells):
            self.segments.append(Entity(model='cube'))
        while len(self.segments) > len(self.cells):
            destroy(self.segments.pop())

        for i, (e, cell) in enumerate(zip(self.segments, self.cells)):
            target = cell_world(cell[0], cell[1])
            if i < len(self.prev_cells):
                prev = cell_world(self.prev_cells[i][0], self.prev_cells[i][1])
            else:
                prev = target                       # brand new segment
            e.prev_pos = prev
            e.target_pos = target
            e.color = stripe_color(i)
            e.scale = (1.0, 1.0, 1.0) if i == 0 else (0.88, 0.88, 0.88)

    def update_hud(self):
        self.score_text.text = 'SCORE  ' + str(self.score)
        mult = BASE_STEP / self.step_interval()
        self.info_text.text = ('length ' + str(len(self.cells)) +
                               '     speed ' + ('%.1f' % mult) + 'x' +
                               '     best ' + str(max(self.best, self.score)))

    # --------------------------------------------------------------- input -
    def input(self, key):
        if key in ('r', 'R'):
            self.reset()
            return
        if key == 'escape':
            application.quit()
            return
        if self.dead:
            return

        d = KEYMAP.get(key)
        if d is None:
            return
        new = DIRS[d]
        last = self.pending[-1] if self.pending else self.dir
        if new == last:                                        # same direction
            return
        if new[0] == -last[0] and new[1] == -last[1]:          # reversal
            return
        if len(self.pending) < MAX_PENDING:
            self.pending.append(new)

    # ------------------------------------------------------------- mainloop
    def update(self):
        interval = self.step_interval()

        if not self.dead:
            self.clock += time.dt
            self.timer += time.dt
            while self.timer >= interval and not self.dead:
                self.timer -= interval
                self.step()
                interval = self.step_interval()

        # smooth glide between grid cells
        t = clamp(self.timer / interval, 0, 1)
        for e in self.segments:
            e.position = Vec3.lerp(e.prev_pos, e.target_pos, t)

        # food animation
        if self.food.visible:
            self.food.rotation_y += 110 * time.dt
            bob = 0.12 * math.sin(self.clock * 3.5)
            self.food.position = self.food_pos + Vec3(0, bob, 0)


if __name__ == '__main__':
    game = Snake3D()
    game.run()
