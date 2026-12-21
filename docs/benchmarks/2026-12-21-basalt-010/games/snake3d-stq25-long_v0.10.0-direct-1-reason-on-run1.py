from ursina import *
import random

# ------------------------------------------------------------------ config
GRID = 20                      # 20 x 20 board
CELL = 1.0
HALF = (GRID - 1) / 2.0

START_SPEED = 0.30             # seconds per step
MIN_SPEED = 0.09               # fastest allowed
SPEED_DECAY = 0.012            # speed gain per apple

BODY_COLOR = Color(0.30, 0.85, 0.35)
HEAD_COLOR = Color(0.95, 0.95, 0.30)
FOOD_COLOR = Color(0.95, 0.22, 0.28)
GROUND_COLOR = Color(0.16, 0.24, 0.18)
LINE_COLOR = Color(0.30, 0.40, 0.32)
WALL_COLOR = Color(0.55, 0.40, 0.28)

DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}

KEY_PRIORITY = [
    ('up arrow', 'up'), ('down arrow', 'down'),
    ('left arrow', 'left'), ('right arrow', 'right'),
    ('w', 'up'), ('s', 'down'), ('a', 'left'), ('d', 'right'),
]

CAM_POS = (0, 24, -24)
CAM_ROT = (45, 0, 0)


def cell_to_world(cx, cy):
    """Grid cell -> world position (board centred on the origin)."""
    return ((cx - HALF) * CELL, 0.5, (cy - HALF) * CELL)


def frame_dt():
    """Seconds since the last frame (ursina's clock, with a safe fallback)."""
    try:
        return time.dt
    except Exception:
        return 1.0 / 60.0


def build_board():
    board = Entity(name='board')

    Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
           color=GROUND_COLOR, parent=board)

    # thin grid lines so the cells are easy to read
    for i in range(GRID + 1):
        p = -GRID / 2 + i
        Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.02, 0),
               color=LINE_COLOR, parent=board)
        Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, p),
               color=LINE_COLOR, parent=board)

    # walls around the board
    edge = GRID / 2 + 0.5
    Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(-edge, 0.6, 0),
           color=WALL_COLOR, parent=board)
    Entity(model='cube', scale=(1, 1.2, GRID + 2), position=(edge, 0.6, 0),
           color=WALL_COLOR, parent=board)
    Entity(model='cube', scale=(GRID, 1.2, 1), position=(0, 0.6, -edge),
           color=WALL_COLOR, parent=board)
    Entity(model='cube', scale=(GRID, 1.2, 1), position=(0, 0.6, edge),
           color=WALL_COLOR, parent=board)
    return board


class SnakeGame(Entity):

    def __init__(self):
        super().__init__()

        self.blocks = []          # snake segment entities (head first)
        self.cells = []           # snake cells (x, y) (head first)
        self.pool = []            # recycled cubes (no destroy needed)

        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.alive = True
        self.food_cell = None
        self.restart_held = False

        build_board()

        self.food = Entity(model='cube', scale=0.8, color=FOOD_COLOR,
                           position=(0, 0.5, 0))

        self.score_text = Text(text='SCORE: 0', position=(-0.85, 0.42),
                               scale=1.5, color=color.white, parent=camera)
        self.speed_text = Text(text='SPEED: 1.0x', position=(-0.85, 0.35),
                               scale=1.0, color=color.gray, parent=camera)
        self.hint_text = Text(text='Steer with ARROW KEYS or WASD    |    press R to restart',
                              position=(-0.45, -0.44), scale=1.0,
                              color=color.gray, parent=camera)
        self.over_text = Text(text='GAME OVER', position=(-0.30, 0.06),
                              scale=2.4, color=Color(1, 0.25, 0.25), parent=camera)
        self.reason_text = Text(text='', position=(-0.35, -0.06),
                                scale=1.3, color=color.white, parent=camera)
        self.over_text.enabled = False
        self.reason_text.enabled = False

        self.reset()

    # ------------------------------------------------------------- helpers
    def take_block(self, x, y, is_head):
        block = self.pool.pop() if self.pool else Entity(model='cube')
        block.enabled = True
        self.place_block(block, x, y, is_head)
        return block

    def place_block(self, block, x, y, is_head):
        block.position = cell_to_world(x, y)
        block.scale = 0.98 if is_head else 0.9
        block.color = HEAD_COLOR if is_head else BODY_COLOR

    # -------------------------------------------------------------- state
    def reset(self):
        for block in self.blocks:
            block.enabled = False
            self.pool.append(block)
        self.blocks = []
        self.cells = []

        start = GRID // 2
        mid = GRID // 2
        for i in range(3):
            x = start - i
            self.cells.append((x, mid))
            self.blocks.append(self.take_block(x, mid, i == 0))

        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.alive = True

        self.score_text.text = 'SCORE: 0'
        self.speed_text.text = 'SPEED: 1.0x'
        self.over_text.enabled = False
        self.reason_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        taken = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]
        if not free:
            self.game_over('You filled the entire board!')
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(*self.food_cell)

    def game_over(self, reason=''):
        if not self.alive:
            return
        self.alive = False
        self.over_text.enabled = True
        self.reason_text.enabled = True
        self.reason_text.text = reason

    # --------------------------------------------------------------- input
    def read_input(self):
        for key, direction in KEY_PRIORITY:
            if held_keys.get(key):
                if direction != OPPOSITE[self.direction]:
                    self.next_direction = direction
                return

    def check_restart(self):
        pressed = bool(held_keys.get('r'))
        if pressed and not self.restart_held:
            self.reset()
        self.restart_held = pressed

    # --------------------------------------------------------------- logic
    def step(self):
        new_dir = self.next_direction
        if new_dir == OPPOSITE[self.direction]:
            new_dir = self.direction
        self.direction = new_dir

        dx, dy = DIRS[self.direction]
        hx, hy = self.cells[0]
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.game_over('You hit a wall!')
            return

        eating = self.food_cell is not None and (nx, ny) == self.food_cell
        body_to_check = self.cells if eating else self.cells[:-1]
        if (nx, ny) in body_to_check:
            self.game_over('You bit yourself!')
            return

        self.blocks.insert(0, self.take_block(nx, ny, True))
        self.cells.insert(0, (nx, ny))

        if eating:
            self.score += 1
            self.speed = max(MIN_SPEED, self.speed - SPEED_DECAY)
            self.score_text.text = 'SCORE: {}'.format(self.score)
            self.speed_text.text = 'SPEED: {:.1f}x'.format(START_SPEED / self.speed)
            self.place_block(self.blocks[1], self.cells[1][0], self.cells[1][1], False)
            self.spawn_food()
        else:
            tail = self.blocks.pop()
            self.cells.pop()
            tail.enabled = False
            self.pool.append(tail)

    # -------------------------------------------------------------- update
    def update(self):
        dt = frame_dt()
        self.check_restart()

        if self.alive:
            self.read_input()
            self.timer += dt
            while self.timer >= self.speed and self.alive:
                self.timer -= self.speed
                self.step()

        if self.food is not None:
            self.food.rotation_y += 140 * dt

        # keep the camera locked on the board
        camera.position = CAM_POS
        camera.rotation = CAM_ROT


def main():
    app = Ursina(title='3D Snake')
    camera.position = CAM_POS
    camera.rotation = CAM_ROT
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
