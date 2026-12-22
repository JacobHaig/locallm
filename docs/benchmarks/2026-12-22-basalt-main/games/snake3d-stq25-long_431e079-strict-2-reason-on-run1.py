from ursina import *
from collections import deque
import math
import random

GRID = 20                     # 20 x 20 board
HALF = (GRID - 1) / 2.0       # center offset so the board sits on the origin
START_DELAY = 0.28            # seconds per step (slowest / starting)
MIN_DELAY = 0.09              # fastest allowed step time
SPEEDUP = 0.006               # how much faster per apple


def cell_to_world(cell):
    """Convert grid coords (x, y) to world position."""
    return Vec3(cell[0] - HALF, 0.5, cell[1] - HALF)


class SnakeGame:
    def __init__(self):
        window.title = '3D Snake'
        camera.position = (0, 28, -28)
        camera.rotation_x = 135          # looking down at ~45 degrees
        camera.fov = 75

        self.snake_entities = []
        self.food = None
        self.food_cell = None
        self.time_acc = 0.0

        self.build_board()
        self.build_ui()
        self.reset()

    # ------------------------------------------------------------------ build
    def build_board(self):
        # floor
        Entity(model='plane', scale=GRID, position=(0, 0, 0),
               color=color.dark_gray, texture='white_cube', texture_scale=(GRID, GRID))

        # checkerboard tiles
        for x in range(GRID):
            for y in range(GRID):
                c = color.gray if (x + y) % 2 == 0 else color.dark_gray
                Entity(model='cube', scale=(1, 0.04, 1),
                       position=(x - HALF, 0.02, y - HALF), color=c)

        # walls
        w = color.brown
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -HALF - 1), color=w)
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, HALF + 1), color=w)
        Entity(model='cube', scale=(1, 1, GRID + 2), position=(-HALF - 1, 0.5, 0), color=w)
        Entity(model='cube', scale=(1, 1, GRID + 2), position=(HALF + 1, 0.5, 0), color=w)

    def build_ui(self):
        self.score_text = Text(text='', parent=camera.ui, position=(-0.85, 0.45),
                               scale=1.6, color=color.white)
        self.help_text = Text(text='Arrows / WASD to steer   |   R to restart',
                              parent=camera.ui, position=(-0.85, -0.45),
                              scale=1.2, color=color.light_gray)
        self.game_over_text = Text(text='', parent=camera.ui, origin=(0, 0),
                                   position=(0, 0.05), scale=3.2, color=color.red,
                                   enabled=False)

    # ------------------------------------------------------------------ reset
    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food is not None:
            destroy(self.food)
            self.food = None

        self.snake_entities = []
        start = GRID // 2
        self.cells = [(start, start), (start - 1, start), (start - 2, start)]
        self.direction = Vec3(1, 0)
        self.pending = deque()
        self.score = 0
        self.delay = START_DELAY
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False

        self.build_snake_visuals()
        self.spawn_food()
        self.update_ui()

    def build_snake_visuals(self):
        for i, cell in enumerate(self.cells):
            col = color.green if i else color.lime
            self.snake_entities.append(Entity(model='cube', scale=0.9,
                                              position=cell_to_world(cell),
                                              color=col))

    # ------------------------------------------------------------------- food
    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:                       # board completely filled -> you win
            self.end_game('YOU WIN!')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.9, color=color.red,
                           position=cell_to_world(self.food_cell))

    # ------------------------------------------------------------------ game
    def end_game(self, msg='GAME OVER'):
        self.game_over = True
        self.game_over_text.text = msg + '\n\nPress R to restart'
        self.game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.red

    def update_ui(self):
        self.score_text.text = 'Score: %d\nSpeed: %.1f' % (self.score, 1.0 / self.delay)

    def queue_direction(self):
        cand = None
        if held_keys['up arrow'] or held_keys['w']:
            cand = Vec3(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            cand = Vec3(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            cand = Vec3(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            cand = Vec3(1, 0)

        if cand is None:
            return
        last = self.pending[-1] if self.pending else self.direction
        if cand == last or cand == -last:
            return
        if len(self.pending) < 2:
            self.pending.append(cand)

    def step(self):
        if self.pending:
            self.direction = self.pending.popleft()

        head = self.cells[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.y))

        # wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game()
            return

        eating = (new_head == self.food_cell)
        limit = len(self.cells) if eating else len(self.cells) - 1
        # self collision (tail cell is safe to enter when not growing)
        if new_head in self.cells[:limit]:
            self.end_game()
            return

        self.cells.insert(0, new_head)

        if eating:
            self.score += 1
            self.delay = max(MIN_DELAY, self.delay - SPEEDUP)
            self.snake_entities.append(Entity(model='cube', scale=0.9,
                                              color=color.green))
            self.spawn_food()
        else:
            destroy(self.snake_entities.pop())

        for i, cell in enumerate(self.cells):
            self.snake_entities[i].position = cell_to_world(cell)

        self.update_ui()

    # ----------------------------------------------------------------- update
    def update(self):
        self.time_acc += time.dt

        if held_keys['escape']:
            application.quit()

        if held_keys['r']:
            self.reset()
            return

        if self.game_over:
            return

        self.queue_direction()

        self.timer += time.dt
        while self.timer >= self.delay:
            self.timer -= self.delay
            self.step()
            if self.game_over:
                break

        # little food animation
        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + math.sin(self.time_acc * 4.0) * 0.15


if __name__ == '__main__':
    app = Ursina()
    SnakeGame()
    app.run()
