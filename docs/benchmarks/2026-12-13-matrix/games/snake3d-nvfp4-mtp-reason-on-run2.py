from ursina import *
import math
import random

# ---------------------------------------------------------------- settings
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_SIZE = GRID_SIZE * CELL_SIZE
HALF_BOARD = BOARD_SIZE / 2.0

UP = (0, 1)
DOWN = (0, -1)
LEFT = (-1, 0)
RIGHT = (1, 0)

BASE_INTERVAL = 0.22          # seconds per grid step at the start
MIN_INTERVAL = 0.075          # fastest allowed step
SPEEDUP_PER_FOOD = 0.0075     # how much faster each apple makes the snake
MAX_QUEUED_TURNS = 2

SEG_SCALE = 0.92
SEG_Y = SEG_SCALE / 2.0
FOOD_SCALE = 0.66
FOOD_Y = FOOD_SCALE / 2.0 + 0.06

FLOOR_COLOR = Color(0.62, 0.35, 0.22)
TILE_COLOR = Color(0.62, 0.25, 0.32)
WALL_COLOR = Color(0.58, 0.32, 0.62)
HEAD_COLOR = Color(0.28, 0.70, 1.0)
BODY_COLOR_A = Color(0.33, 0.85, 0.80)
BODY_COLOR_B = Color(0.36, 0.95, 0.55)
FOOD_COLOR = Color(0.00, 0.85, 1.0)
DEAD_COLOR = Color(0.00, 0.90, 1.0)


def cell_to_world(cell, y=SEG_Y):
    """Convert grid coordinates (0..19) into world space."""
    gx, gy = cell
    return Vec3((gx + 0.5) * CELL_SIZE - HALF_BOARD, y, (gy + 0.5) * CELL_SIZE - HALF_BOARD)


class Snake3D(Entity):
    def __init__(self):
        super().__init__()

        self.board_root = Entity(name='board')
        self.snake_root = Entity(parent=self.board_root, name='snake_root')

        self.snake = []            # list of (gx, gy), head first
        self.segments = []         # matching list of cube entities
        self.food = None
        self.food_cell = None

        self.direction = RIGHT
        self.turn_queue = []
        self.score = 0
        self.interval = BASE_INTERVAL
        self.accumulator = 0.0
        self.game_over = False
        self.won = False

        self.build_board()
        self.build_ui()
        self.new_game()

    # ------------------------------------------------------------ building
    def build_board(self):
        Entity(parent=self.board_root, model='cube', position=(0, -0.5, 0),
               scale=(BOARD_SIZE + 2.4, 1, BOARD_SIZE + 2.4), color=FLOOR_COLOR)

        # checkerboard tiles
        for gx in range(GRID_SIZE):
            for gy in range(GRID_SIZE):
                if (gx + gy) % 2 == 0:
                    Entity(parent=self.board_root, model='cube',
                           position=cell_to_world((gx, gy), 0.03),
                           scale=(CELL_SIZE, 0.06, CELL_SIZE), color=TILE_COLOR)

        # border walls
        wall_h, wall_t = 0.8, 0.7
        specs = [
            ((0, wall_h / 2, HALF_BOARD + wall_t / 2), (BOARD_SIZE + 2 * wall_t, wall_h, wall_t)),
            ((0, wall_h / 2, -HALF_BOARD - wall_t / 2), (BOARD_SIZE + 2 * wall_t, wall_h, wall_t)),
            ((HALF_BOARD + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, BOARD_SIZE)),
            ((-HALF_BOARD - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, BOARD_SIZE)),
        ]
        for pos, scl in specs:
            Entity(parent=self.board_root, model='cube', position=pos,
                   scale=scl, color=WALL_COLOR)

    def build_ui(self):
        self.overlay = Entity(parent=camera.ui, model='quad',
                              color=Color(0, 0, 0, 0.6),
                              scale=(2, 0.42), position=(0, 0.06), enabled=False)
        self.message_text = Text(parent=camera.ui, text='', origin=(0, 0),
                                 scale=2.0, color=Color(0, 0, 1), position=(0, 0.06))
        self.score_text = Text(parent=camera.ui, text='SCORE  0', origin=(0, 0),
                               scale=1.7, color=Color(0, 0, 1), position=(-0.78, 0.44))
        self.info_text = Text(parent=camera.ui, text='', origin=(0, 0),
                              scale=1.1, color=Color(0, 0, 0.8), position=(-0.78, 0.38))
        self.hint_text = Text(parent=camera.ui,
                              text='ARROW KEYS / WASD to steer     R to restart',
                              origin=(0, 0), scale=1.0, color=Color(0, 0, 0.75),
                              position=(0, -0.45))

    # ------------------------------------------------------------ game flow
    def new_game(self):
        for seg in self.segments:
            seg.destroy()
        self.segments = []

        if self.food is not None:
            self.food.destroy()
            self.food = None

        c = GRID_SIZE // 2
        self.snake = [(c, c), (c - 1, c), (c - 2, c)]
        self.direction = RIGHT
        self.turn_queue = []
        self.score = 0
        self.interval = BASE_INTERVAL
        self.accumulator = 0.0
        self.game_over = False
        self.won = False

        self.overlay.enabled = False
        self.message_text.text = ''

        self.sync_snake()
        self.spawn_food()
        self.update_ui()

    def make_segment(self, index):
        if index == 0:
            col = HEAD_COLOR
        elif index % 2 == 0:
            col = BODY_COLOR_A
        else:
            col = BODY_COLOR_B
        return Entity(parent=self.snake_root, model='cube', scale=SEG_SCALE, color=col)

    def sync_snake(self):
        while len(self.segments) < len(self.snake):
            self.segments.append(self.make_segment(len(self.segments)))
        while len(self.segments) > len(self.snake):
            self.segments.pop().destroy()
        for i, cell in enumerate(self.snake):
            self.segments[i].position = cell_to_world(cell)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]

        if not free:                      # board completely filled
            self.food_cell = None
            if self.food is not None:
                self.food.destroy()
                self.food = None
            return

        self.food_cell = random.choice(free)
        if self.food is None:
            self.food = Entity(parent=self.board_root, model='cube',
                               scale=FOOD_SCALE, color=FOOD_COLOR)
        self.food.position = cell_to_world(self.food_cell, FOOD_Y)

    def end_game(self, won):
        if self.game_over:
            return
        self.game_over = True
        self.won = won
        if self.segments:
            self.segments[0].color = DEAD_COLOR
        self.overlay.enabled = True
        self.message_text.text = ('YOU WIN!' if won else 'GAME OVER') + \
                                 '     -     press  R  to play again'
        self.update_ui()

    def update_ui(self):
        speed = BASE_INTERVAL / self.interval
        self.score_text.text = 'SCORE  {}'.format(self.score)
        self.info_text.text = 'LENGTH  {}      SPEED  x{:.2f}'.format(len(self.snake), speed)

    # ------------------------------------------------------------ input
    def queue_turn(self, new_dir):
        last = self.turn_queue[-1] if self.turn_queue else self.direction
        if new_dir == last:
            return
        if new_dir == (-last[0], -last[1]):      # no 180 degree turns
            return
        if len(self.turn_queue) >= MAX_QUEUED_TURNS:
            return
        self.turn_queue.append(new_dir)

    def read_input(self):
        if hold_keys.get('up arrow') or hold_keys.get('w'):
            self.queue_turn(UP)
        if hold_keys.get('down arrow') or hold_keys.get('s'):
            self.queue_turn(DOWN)
        if hold_keys.get('left arrow') or hold_keys.get('a'):
            self.queue_turn(LEFT)
        if hold_keys.get('right arrow') or hold_keys.get('d'):
            self.queue_turn(RIGHT)

    # ------------------------------------------------------------ logic
    def step(self):
        if self.turn_queue:
            self.direction = self.turn_queue.pop(0)

        hx, hy = self.snake[0]
        dx, dy = self.direction
        new_head = (hx + dx, hy + dy)

        # wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game(False)
            return

        eats = (new_head == self.food_cell)
        # self collision (tail cell is vacated unless the snake grows)
        body = self.snake if eats else self.snake[:-1]
        if new_head in body:
            self.end_game(False)
            return

        self.snake.insert(0, new_head)

        if eats:
            self.score += 1
            self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            self.spawn_food()
            if self.food_cell is None:          # nothing left to eat -> win
                self.sync_snake()
                self.end_game(True)
                return
        else:
            self.snake.pop()

        self.sync_snake()
        self.update_ui()

    # ------------------------------------------------------------ update
    def update(self):
        if hold_keys.get('r'):
            self.new_game()
            return

        if self.food is not None:
            self.food.rotation_y += time.dt * 110
            self.food.rotation_x += time.dt * 55
            self.food.y = FOOD_Y + math.sin(time.realTime * 4.0) * 0.12

        if self.game_over:
            return

        self.read_input()

        self.accumulator += min(time.dt, 0.05)
        steps = 0
        while self.accumulator >= self.interval and steps < 3 and not self.game_over:
            self.accumulator -= self.interval
            steps += 1
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake  -  20x20 Grid'

    scene.background_color = Color(0.63, 0.42, 0.16)

    camera.position = (0, 22, -20)
    camera.rotation = (50, 0, 0)
    camera.fov = 62

    Snake3D()

    app.run()


if __name__ == '__main__':
    main()
