from ursina import *
import random

GRID = 20          # 20x20 board
CELL = 1.0         # world units per cell
START_SPEED = 0.16 # seconds per move
MIN_SPEED = 0.06   # fastest move interval

KEYMAP = {
    'up':    ['w', 'arrow_up'],
    'down':  ['s', 'arrow_down'],
    'left':  ['a', 'arrow_left'],
    'right': ['d', 'arrow_right'],
}

DIRS = {
    'up':    (0, 1),
    'down':  (0, -1),
    'left':  (-1, 0),
    'right': (1, 0),
}


def cell_pos(gx, gz):
    return ((gx - GRID / 2 + 0.5) * CELL, 0.5, (gz - GRID / 2 + 0.5) * CELL)


class Game(Entity):
    def __init__(self):
        super().__init__()

        self.timer = 0
        self.interval = START_SPEED
        self.queue = []
        self.game_over = False
        self.score = 0

        # checkerboard floor
        for x in range(GRID):
            for z in range(GRID):
                col = color.rgb(40, 58, 40) if (x + z) % 2 == 0 else color.rgb(32, 48, 32)
                Entity(parent=self, model='cube',
                       position=(cell_pos(x, z)[0], 0, cell_pos(x, z)[2]),
                       scale=(CELL, 0.05, CELL), color=col)

        # walls
        t = 0.6
        h = 1.2
        span = GRID * CELL + 2 * t
        for p, s in [
            (( GRID * CELL / 2 + t / 2, h / 2, 0), (t, h, span)),
            ((-GRID * CELL / 2 - t / 2, h / 2, 0), (t, h, span)),
            ((0, h / 2,  GRID * CELL / 2 + t / 2), (span, h, t)),
            ((0, h / 2, -GRID * CELL / 2 - t / 2), (span, h, t)),
        ]:
            Entity(parent=self, model='cube', position=p, scale=s,
                   color=color.rgb(90, 95, 120))

        # snake (head first, moving right)
        mid = GRID // 2
        self.cells = [(mid + 2, mid), (mid + 1, mid), (mid, mid)]
        self.dir = (1, 0)
        self.segments = []
        for i, c in enumerate(self.cells):
            self.segments.append(Entity(parent=self, model='cube',
                                        position=cell_pos(*c),
                                        scale=(0.9, 0.9, 0.9),
                                        color=color.lime if i == 0 else color.green))

        self.score_text = Text(parent=self, text='Score: 0',
                               position=(-0.85, 0.45), scale=2, color=color.white)

        self.food = None
        self.food_cell = None
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.show_message('YOU WIN! Press R to restart')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(parent=self, model='cube',
                           position=cell_pos(*self.food_cell),
                           scale=(0.8, 0.8, 0.8), color=color.red)

    def show_message(self, text):
        Text(parent=self, text=text, origin=(-0.5, -0.5),
             position=(0, 0.02), scale=2.2, color=color.orange)

    def input(self, key):
        if key == 'r':
            destroy(self)
            Game()
            return
        if self.game_over:
            return
        for d, keys in KEYMAP.items():
            if key in keys:
                nd = DIRS[d]
                last = self.queue[-1] if self.queue else self.dir
                if nd != (-last[0], -last[1]) and nd != last:
                    self.queue.append(nd)

    def update(self):
        if self.food:
            self.food.rotation_y += 120 * time.dt
            self.food.y = 0.5 + abs(sin(time.time() * 3)) * 0.3
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0
            self.step()

    def step(self):
        if self.queue:
            nd = self.queue.pop(0)
            if nd != (-self.dir[0], -self.dir[1]):
                self.dir = nd

        hx, hz = self.cells[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        hit_wall = nx < 0 or nx >= GRID or nz < 0 or nz >= GRID
        hit_self = (nx, nz) in self.cells
        if hit_wall or hit_self:
            self.game_over = True
            self.show_message('GAME OVER - press R to restart')
            return

        self.cells.insert(0, (nx, nz))
        self.segments.insert(0, Entity(parent=self, model='cube',
                                       position=cell_pos(nx, nz),
                                       scale=(0.9, 0.9, 0.9),
                                       color=color.lime))
        self.segments[1].color = color.green
        self.segments[-1].color = color.green

        if (nx, nz) == self.food_cell:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.interval = max(MIN_SPEED, START_SPEED - self.score * 0.004)
        else:
            tail = self.segments.pop()
            destroy(tail)
            self.cells.pop()


def app():
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False
    window.color = color.rgb(15, 18, 25)

    camera.position = (0, 18, -15)
    camera.rotation = (48, 0, 0)

    Game()


if __name__ == '__main__':
    app().run()
