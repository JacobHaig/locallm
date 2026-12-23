from ursina import *
import random
import math

# ---------------------------------------------------------------- board setup
GRID = 20              # board is GRID x GRID cells
CELL = 1.0             # size of one cell in world units
HALF = GRID / 2
WALL_H = 0.55          # height of the border walls

DIRECTIONS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}

# ------------------------------------------------------------------- entities
board = Entity(name='board', model='cube',
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.hex('#2e4d3a'),
               scale=(GRID * CELL, 0.1, GRID * CELL),
               position=(0, -0.05, 0), collider=None)

walls = []
for sx, sz, px, pz in ((GRID + 0.6, CELL, 0, -(HALF + 0.3)),
                       (GRID + 0.6, CELL, 0, HALF + 0.3),
                       (CELL, GRID + 0.6, -(HALF + 0.3), 0),
                       (CELL, GRID + 0.6, HALF + 0.3, 0)):
    walls.append(Entity(model='cube', color=color.hex('#f2c14e'),
                        scale=(sx, WALL_H, sz),
                        position=(px, WALL_H / 2 - 0.05, pz), collider=None))

score_text = Text(text='', font='Vera', position=(-0.47, 0.45),
                  scale=1.4, color=color.white)
hint_text = Text(text='ARROWS / WASD to steer      R to restart',
                 font='Vera', origin=(-0.5, 0), position=(-0.47, -0.45),
                 scale=1.0, color=color.gray)

# ----------------------------------------------------------------------- game
class SnakeGame:
    def __init__(self):
        self.snake = []
        self.food = None
        self.direction = (0, 1)
        self.queue = []
        self.alive = False
        self.score = 0
        self.speed = 5.0
        self._step = 0.0
        self.reset()

    # ------------------------------------------------------------- helpers
    @staticmethod
    def cell_position(cx, cy, y=0.5):
        return ((cx - HALF + 0.5) * CELL, y, (cy - HALF + 0.5) * CELL)

    def free_cells(self):
        taken = set(self.snake)
        return [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]

    def spawn_food(self):
        free = self.free_cells()
        if not free:                      # board full -> you win, just restart
            self.game_over()
            return
        cx, cy = random.choice(free)
        if self.food is not None:
            destroy(self.food)
        self.food = Entity(model='cube', color=color.hex('#ff4d6d'),
                           scale=(0.75, 0.75, 0.75),
                           position=self.cell_position(cx, cy, 0.45),
                           collider=None)
        self.food.cell = (cx, cy)

    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food is not None:
            destroy(self.food)
            self.food = None

        self.snake = []
        cx, cy = GRID // 2, GRID // 2
        for i in range(3):                # head, body..., tail
            seg = Entity(model='cube', color=color.hex('#7ee081' if i == 0 else '#3fae5a'),
                         scale=(0.9, 0.9, 0.9),
                         position=self.cell_position(cx, cy - i),
                         collider=None)
            self.snake.append(seg)

        self.direction = (0, 1)
        self.queue = []
        self.score = 0
        self.speed = 5.0
        self.alive = True
        self.spawn_food()
        self.update_score()

    def update_score(self):
        score_text.text = 'SCORE  %d      SPEED  %.1f' % (self.score, self.speed)

    # --------------------------------------------------------------- input
    def steer(self, name):
        new = DIRECTIONS[name]
        last = self.queue[-1] if self.queue else self.direction
        if new == last:
            return
        if (new[0] == -last[0] and new[1] == -last[1]):
            return                        # no 180 degree turns
        if len(self.queue) < 3:
            self.queue.append(new)

    def key(self, key):
        if key in ('up arrow', 'w'):
            self.steer('up')
        elif key in ('down arrow', 's'):
            self.steer('down')
        elif key in ('left arrow', 'a'):
            self.steer('left')
        elif key in ('right arrow', 'd'):
            self.steer('right')
        elif key == 'r':
            self.reset()

    # -------------------------------------------------------------- update
    def update(self, time):
        if self.alive:
            self._step += time * self.speed
            while self._step >= 1.0:
                self._step -= 1.0
                self.step()
        # gentle food bobbing
        if self.food is not None:
            self.food.rotation_y += time * 90
            self.food.y = 0.45 + math.sin(time.time() * 4) * 0.08

    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)

        head = self.snake[0]
        hx = int(round(head.x / CELL + HALF - 0.5))
        hy = int(round(head.z / CELL + HALF - 0.5))
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.game_over()
            return

        new_cell = (nx, ny)
        grows = (self.food is not None and new_cell == self.food.cell)

        body = self.snake[:-1] if not grows else self.snake
        if new_cell in [(int(round(e.x / CELL + HALF - 0.5)),
                         int(round(e.z / CELL + HALF - 0.5))) for e in body]:
            self.game_over()
            return

        # move body
        for i, seg in enumerate(self.snake):
            if i == 0:
                seg.position = self.cell_position(nx, ny)
            else:
                prev = self.snake[i - 1]
                seg.position = prev.position

        if grows:
            tail = self.snake[-1]
            new_seg = Entity(model='cube', color=color.hex('#3fae5a'),
                             scale=(0.9, 0.9, 0.9),
                             position=tail.position, collider=None)
            self.snake.append(new_seg)
            self.score += 1
            self.speed = min(12.0, self.speed + 0.15)   # speed increases gradually
            self.update_score()
            self.spawn_food()

    def game_over(self):
        self.alive = False
        score_text.text = 'SCORE  %d          GAME OVER  -  press R to restart' % self.score
        score_text.color = color.hex('#ff4d6d')
        for seg in self.snake:
            seg.color = color.hex('#c94f4f')


# --------------------------------------------------------------------- start
app = Ursina()
window.title = '3D Snake  -  20x20'
window.exit_button.visible = False
window.fps_counter.enabled = False
window.color = color.hex('#101418')

DirectionalLight(direction=(0.4, -1, 0.5), shadow=False)
AmbientLight(color=color.Color(90, 90, 100))

camera.position = (0, 24, -24)
try:                                        # aim the camera at the board centre
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation_x = 45

game = SnakeGame()
run_method(game.update, interval=0.001)
InputHandler(game.key)

app.run()
