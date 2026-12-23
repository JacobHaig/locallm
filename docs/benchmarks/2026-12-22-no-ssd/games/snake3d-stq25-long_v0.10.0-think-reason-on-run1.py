from ursina import *

# ----------------------------------------------------------------------
# 3D Snake  -  single file, Ursina engine
# pip install ursina
# ----------------------------------------------------------------------

GRID      = 20              # 20 x 20 board
HALF      = (GRID - 1) / 2  # cell (0,0) -> (-9.5, -9.5)
CAM_H     = 26              # camera height
CAM_BACK  = 20              # camera distance behind the board

DIRS = {
    'up':    Vec3(0, 0, 1),
    'down':  Vec3(0, 0, -1),
    'left':  Vec3(1, 0, 0),
    'right': Vec3(-1, 0, 0),
}

OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


def cell_to_world(i, j):
    """grid cell -> world position"""
    return Vec3(i - HALF, 0, j - HALF)


def random_free_cell(occupied):
    cells = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in occupied]
    if not cells:
        return None
    return random.choice(cells)


def build_board():
    Entity(model='plane', scale=(GRID + 1, GRID + 1), rotation_x=90,
           position=(0, -0.55, 0), color=color.dark_gray)
    for j in range(GRID):
        for i in range(GRID):
            if (i + j) % 2 == 0:
                Entity(model='cube', scale=(1, 0.05, 1), position=cell_to_world(i, j) + Vec3(0, -0.5, 0),
                       color=color.gray(0.35))
    walls = [(GRID // 2, -GRID // 2, GRID + 1, 1), (GRID // 2, GRID // 2, GRID + 1, 1),
             (-GRID // 2, GRID // 2, 1, GRID + 1), (GRID // 2, GRID // 2, 1, GRID + 1)]
    for (x, z, sx, sz) in walls:
        Entity(model='cube', scale=(sx, 1, sz), position=Vec3(x - 0.5, 0, z - 0.5),
               color=color.dark_grass, texture=None)


class Food(Entity):
    def __init__(self, cell):
        super().__init__(model='cube', scale=(0.8, 0.8, 0.8),
                         position=cell_to_world(*cell) + Vec3(0, 0.05, 0),
                         color=color.red)
        self.cell = cell

    def update(self):
        self.y = 0.05 + abs(sin(time() * 3)) * 0.35
        self.rotation_y += time() * 90


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.food = None
        self.direction = 'up'
        self.pending = []
        self.score = 0
        self.alive = True
        self.move_delay = 0.22
        self.timer = 0.0
        self.reset()

    # ---------------------------------------------------------------- setup
    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake.clear()
        self.direction = 'up'
        self.pending.clear()
        self.score = 0
        self.alive = True
        self.move_delay = 0.22
        self.timer = 0.0

        start = GRID // 2
        for i, j in ((start, start), (start, start - 1), (start, start - 2)):
            self.snake.append(Entity(model='cube', scale=(0.9, 0.9, 0.9),
                                     position=cell_to_world(i, j), color=color.green))
        score_text.text = 'SCORE: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.cells())
        cell = random_free_cell(occupied)
        if cell is None:
            self.win()
            return
        self.food = Food(cell)

    def cells(self):
        return [(int(round(e.position.x + HALF)), int(round(e.position.z + HALF)))
                for e in self.snake]

    # ---------------------------------------------------------------- input
    def queue_direction(self, name):
        if not self.alive:
            return
        candidate = self.pending[-1] if self.pending else self.direction
        if name == candidate or name == OPPOSITE[candidate]:
            return
        self.pending.append(name)

    # ---------------------------------------------------------------- loop
    def update(self):
        if not self.alive:
            return
        self.timer += time()
        if self.timer < self.move_delay:
            return
        self.timer = 0.0
        self.step()

    def step(self):
        if self.pending:
            self.direction = self.pending.pop(0)
        delta = DIRS[self.direction]

        head = self.snake[-1]
        i = int(round(head.position.x + HALF)) + int(delta.x)
        j = int(round(head.position.z + HALF)) + int(delta.z)

        if not (0 <= i < GRID and 0 <= j < GRID):
            self.game_over()
            return

        body = self.cells()
        growing = self.food is not None and (i, j) == self.food.cell
        if (i, j) in body[:-1] if not growing else (i, j) in body:
            self.game_over()
            return

        new_head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                          position=cell_to_world(i, j), color=color.green)
        self.snake.append(new_head)
        if not growing:
            destroy(self.snake.pop(0))
        else:
            self.score += 1
            score_text.text = f'SCORE: {self.score}'
            destroy(self.food)
            self.food = None
            self.move_delay = max(0.07, self.move_delay * 0.96)   # speed up
            self.spawn_food()

    # ---------------------------------------------------------------- states
    def game_over(self):
        self.alive = False
        for e in self.snake:
            e.color = color.orange
        game_over_text.enabled = True

    def win(self):
        self.alive = False
        score_text.text = f'YOU WIN!  SCORE: {self.score}'


# ---------------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.color = color.gray(0.12)

camera_position = (0, CAM_H, -CAM_BACK, 42)

build_board()
game = Game()

score_text = Text(text='SCORE: 0', position=(-0.86, 0.44), scale=1.6, color=color.white)
hint_text = Text(text='ARROWS / WASD  -  steer        R  -  restart',
                 position=(-0.86, -0.46), scale=1.1, color=color.gray(0.75))
game_over_text = Text(text='GAME OVER   -   press  R  to restart',
                      origin=(0, 0), scale=2.4, color=color.red)
game_over_text.enabled = False


def input(key):
    if key in ('up arrow', 'w'):
        game.queue_direction('up')
    elif key in ('down arrow', 's'):
        game.queue_direction('down')
    elif key in ('left arrow', 'a'):
        game.queue_direction('left')
    elif key in ('right arrow', 'd'):
        game.queue_direction('right')
    elif key == 'r':
        game.reset()


app.run()
