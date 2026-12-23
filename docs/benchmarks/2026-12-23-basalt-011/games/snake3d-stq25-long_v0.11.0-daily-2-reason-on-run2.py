from ursina import *
import random

GRID = 20                     # 20x20 board
OFF = (GRID - 1) / 2          # grid -> world offset (cells are centred on 0)

UP    = (0, 1)     # +z
DOWN  = (0, -1)    # -z
LEFT  = (-1, 0)    # -x
RIGHT = (1, 0)     # +x

BASE_SPEED = 0.24   # seconds per step (start)
MIN_SPEED  = 0.075  # fastest allowed


class SnakeGame:
    def __init__(self):
        window.title = '3D Snake'
        window.color = color.color(230, 0.35, 0.08)
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # camera looking down at the board from an angle
        camera.position = (0, 18, -18)
        camera.rotation = (45, 0, 0)
        camera.fov = 60

        self.build_board()

        self.score_text = Text(text='', position=(-0.86, 0.45), scale=1.4,
                               color=color.white, font='Vera.ttf')
        self.hint_text = Text(text='Arrows / WASD to steer   |   R restart',
                              position=(-0.5, -0.46), scale=1,
                              color=color.rgba(255, 255, 255, 140), font='Vera.ttf')
        self.over_text = Text(text='', position=(0, 0), scale=2.2, anchor_center=True,
                              color=color.orange, font='Vera.ttf')

        self.snake_visuals = []
        self.food = Entity(model='cube', scale=0.9, color=color.red, texture=None)
        self.reset()

    # ---------- board ----------
    def build_board(self):
        Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.02, 0),
               rotation_x=90, color=color.color(120, 0.45, 0.28), texture=None)
        w = GRID / 2 + 0.5
        for pos, scl in (((0, 0.25, -w - 0.25), (GRID + 1, 0.5, 0.5)),
                         ((0, 0.25, w + 0.25), (GRID + 1, 0.5, 0.5)),
                         ((-w - 0.25, 0.25, 0), (0.5, 0.5, GRID + 1)),
                         ((w + 0.25, 0.25, 0), (0.5, 0.5, GRID + 1))):
            Entity(model='cube', position=pos, scale=scl, color=color.white, texture=None)

    # ---------- helpers ----------
    @staticmethod
    def cell_pos(cell):
        return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)

    def free_cells(self):
        taken = set(self.snake)
        cells = [(x, z) for x in range(GRID) for z in range(GRID)
                 if (x, z) not in taken]
        return cells

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.win()
            return
        self.food_cell = random.choice(cells)
        self.food.position = self.cell_pos(self.food_cell)
        self.food.scale = 0.1

    # ---------- state ----------
    def reset(self):
        self.snake = [(GRID // 2, GRID // 2), (GRID // 2, GRID // 2 - 1),
                      (GRID // 2, GRID // 2 - 2)]
        self.direction = UP
        self.pending = UP
        self.grow = 0
        self.score = 0
        self.alive = True
        self.timer = 0.0

        for e in self.snake_visuals:
            destroy(e)
        self.snake_visuals = []
        for i, cell in enumerate(self.snake):
            self.make_segment(i)

        self.over_text.text = ''
        self.spawn_food()
        self.update_score()

    def make_segment(self, i):
        head = (i == 0)
        e = Entity(model='cube', scale=0.92, texture=None,
                   color=color.lime_green if head else color.green,
                   position=self.cell_pos(self.snake[i]))
        self.snake_visuals.append(e)
        return e

    def sync_visuals(self):
        while len(self.snake_visuals) < len(self.snake):
            self.make_segment(len(self.snake_visuals))
        for i, e in enumerate(self.snake_visuals):
            e.position = self.cell_pos(self.snake[i])
            e.color = color.lime_green if i == 0 else color.green
        for e in self.snake_visuals[len(self.snake):]:
            destroy(e)
        self.snake_visuals = self.snake_visuals[:len(self.snake)]

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def speed(self):
        return max(MIN_SPEED, BASE_SPEED - self.score * 0.008)

    # ---------- game over ----------
    def game_over(self):
        self.alive = False
        self.over_text.text = 'GAME  OVER\n\npress  R  to restart'
        for i, e in enumerate(self.snake_visuals):
            e.color = color.red if i == 0 else color.maroon

    def win(self):
        self.alive = False
        self.over_text.text = 'YOU  WIN!\n\npress  R  to restart'

    # ---------- input ----------
    def read_input(self):
        k = held_keys
        wanted = None
        if k['left arrow'] or k['a']:
            wanted = LEFT
        elif k['right arrow'] or k['d']:
            wanted = RIGHT
        elif k['up arrow'] or k['w']:
            wanted = UP
        elif k['down arrow'] or k['s']:
            wanted = DOWN
        if wanted and wanted != (self.direction[0] * -1, self.direction[1] * -1):
            self.pending = wanted

    # ---------- stepping ----------
    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        head = self.snake[0]
        nx, nz = head[0] + dx, head[1] + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return
        new_head = (nx, nz)
        body = self.snake[:-1] if self.grow == 0 else self.snake
        if new_head in body:
            self.game_over()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_cell:
            self.score += 1
            self.grow += 1
            self.update_score()
            self.spawn_food()

        if self.grow > 0:
            self.grow -= 1
        else:
            self.snake.pop()

        self.sync_visuals()

    # ---------- main loop ----------
    def update(self):
        self.read_input()

        # food pulse / spin
        self.food.rotation_y += 90 * time.dt
        self.food.scale = lerp(0.75, 1.0, (sin(time.time() * 4) + 1) / 2)

        if not self.alive:
            return

        self.timer += time.dt
        while self.timer >= self.speed():
            self.timer -= self.speed()
            self.step()
            if not self.alive:
                break


def input(key):
    if game is None:
        return
    if key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


game = None
app = Ursina()
game = SnakeGame()
app.run()
