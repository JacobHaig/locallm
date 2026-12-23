"""
3D Snake for the Ursina engine.
Install with:  pip install ursina

Controls:  Arrow keys / WASD to steer,  R to restart,  ESC to quit.
"""

from ursina import *
import random

# ---------------------------------------------------------------- settings
GRID = 20                       # 20 x 20 cells
CELL = 1.0                       # world units per cell
HALF = (GRID - 1) / 2.0

START_STEP = 0.30                # seconds per move at the beginning
MIN_STEP = 0.075                 # fastest allowed move time
FASTER_BY = 0.012                # speed-up per food eaten

OPPOSITE = {(0, 1): (0, -1), (0, -1): (0, 1),
            (1, 0): (-1, 0), (-1, 0): (1, 0)}


def cell_position(col, row):
    """grid coordinates -> world position (snake mid-height above the floor)"""
    return Vec3((col - HALF) * CELL, 0.5, (row - HALF) * CELL)


# ---------------------------------------------------------------- board
def build_board():
    Entity(model='cube', scale=(GRID, 0.1, GRID),
           color=color.rgb(32, 36, 46), position=(0, -0.05, 0))

    line = color.rgb(78, 92, 112)
    for i in range(GRID + 1):
        p = i - GRID / 2
        Entity(model='cube', scale=(0.05, 0.02, GRID + 0.1),
               color=line, position=(p, 0.02, 0))
        Entity(model='cube', scale=(GRID + 0.1, 0.02, 0.05),
               color=line, position=(0, 0.02, p))

    t, h = 0.8, 1.4
    off = GRID / 2 + t / 2
    wall = color.rgb(120, 132, 155)
    Entity(model='cube', scale=(GRID + 2 * t, h, t), color=wall, position=(0, h / 2, -off))
    Entity(model='cube', scale=(GRID + 2 * t, h, t), color=wall, position=(0, h / 2, off))
    Entity(model='cube', scale=(t, h, GRID), color=wall, position=(-off, h / 2, 0))
    Entity(model='cube', scale=(t, h, GRID), color=wall, position=(off, h / 2, 0))


# ---------------------------------------------------------------- game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.segments = []          # [(col, row), ...]  index 0 == head
        self.parts = []             # cube entities matching segments
        self.food = None
        self.food_cell = None
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.dead = False
        self.step_time = START_STEP
        self.timer = 0.0

        self.score_text = Text(text='Score: 0', position=(-0.86, 0.45),
                               scale=1.6, color=color.white)
        self.hint_text = Text(text='Arrows / WASD to move   |   R to restart',
                              position=(-0.86, -0.45), scale=1.0, color=color.gray)
        self.over_text = None
        self.reset()

    # ---------------------------------------------------------- setup
    def reset(self):
        for p in self.parts:
            destroy(p)
        self.parts = []
        if self.food:
            destroy(self.food)
            self.food = None
        if self.over_text:
            destroy(self.over_text)
            self.over_text = None

        self.score = 0
        self.dead = False
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.step_time = START_STEP
        self.timer = 0.0

        row = GRID // 2
        col = GRID // 2
        self.segments = [(col, row - i) for i in range(3)]
        for i in range(len(self.segments)):
            self.add_segment(head=(i == 0))

        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def add_segment(self, head=False):
        c, r = self.segments[-1]
        e = Entity(model='cube', scale=CELL * 0.9,
                   color=color.white if head else color.lime,
                   position=cell_position(c, r))
        self.parts.append(e)

    def spawn_food(self):
        occupied = set(self.segments)
        free = [(c, r) for c in range(GRID) for r in range(GRID)
                if (c, r) not in occupied]
        if not free:
            self.end_game(won=True)
            return
        self.food_cell = random.choice(free)
        c, r = self.food_cell
        self.food = Entity(model='cube', scale=CELL * 0.7,
                           color=color.orange, position=cell_position(c, r))

    # ---------------------------------------------------------- logic
    def turn(self, direction):
        if self.dead:
            return
        if OPPOSITE[direction] == self.direction:
            return
        self.next_direction = direction

    def step(self):
        self.direction = self.next_direction
        hc, hr = self.segments[0]
        dc, dr = self.direction
        nc, nr = hc + dc, hr + dr

        if not (0 <= nc < GRID and 0 <= nr < GRID):      # wall
            self.end_game()
            return

        eats = (nc, nr) == self.food_cell
        body = self.segments if eats else self.segments[:-1]
        if (nc, nr) in body:                              # self
            self.end_game()
            return

        self.segments.insert(0, (nc, nr))
        if eats:
            self.score += 1
            self.score_text.text = 'Score: {}'.format(self.score)
            self.step_time = max(MIN_STEP, self.step_time - FASTER_BY)
            if self.food:
                destroy(self.food)
                self.food = None
            self.add_segment()          # grow: keep the tail cell
            self.spawn_food()
        else:
            self.segments.pop()

        for i, (c, r) in enumerate(self.segments):
            self.parts[i].position = cell_position(c, r)

    def end_game(self, won=False):
        self.dead = True
        msg = 'YOU WIN!' if won else 'GAME OVER'
        col = color.lime if won else color.red
        self.over_text = Text(text='{}\nPress R to restart'.format(msg),
                              position=(0, 0), scale=3.0, color=col,
                              align='center')

    # ---------------------------------------------------------- loop
    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
        if self.dead:
            return
        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()

    def input(self, key):
        handle_input(key)


# ---------------------------------------------------------------- input
game = None


def handle_input(key):
    if game is None:
        return
    k = key.lower()
    if game.dead:
        if k == 'r':
            game.reset()
        return
    if k in ('up arrow', 'w'):
        game.turn((0, 1))
    elif k in ('down arrow', 's'):
        game.turn((0, -1))
    elif k in ('left arrow', 'a'):
        game.turn((-1, 0))
    elif k in ('right arrow', 'd'):
        game.turn((1, 0))
    elif k == 'r':
        game.reset()


def input(key):
    handle_input(key)


# ---------------------------------------------------------------- main
def main():
    global game
    app = Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(18, 20, 26)

    DirectionalLight()
    build_board()

    camera.position = (0, 21, -18)
    camera.look_at(Vec3(0, 0, 0))

    game = SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
