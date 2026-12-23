from ursina import *
import random
import math

GRID = 20                 # 20 x 20 board
HALF = GRID / 2.0
BASE_INTERVAL = 0.22      # seconds per step at the start
MIN_INTERVAL = 0.075      # fastest allowed step time
SPEEDUP_PER_FOOD = 0.008  # how much faster each food makes the snake

KEY_TO_DIR = {
    'up arrow': (0, 1), 'w': (0, 1), 'up': (0, 1),
    'down arrow': (0, -1), 's': (0, -1), 'down': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0), 'left': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0), 'right': (1, 0),
}


def cell_to_world(cell):
    """Convert grid cell (gx, gy) to a world position (cell centre)."""
    gx, gy = cell
    return Vec3(gx - HALF + 0.5, 0.5, gy - HALF + 0.5)


class SnakeGame(App):
    def __init__(self):
        super().__init__(title='3D Snake - Ursina', fullscreen=False)

        window.size = (1280, 800)
        window.color = color.rgb(16, 18, 26)
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # camera looking down at the board from an angle
        camera.fov = 55
        camera.position = (0, 15, -16)
        camera.rotation = (43, 0, 0)

        light = DirectionalLight()
        light.rotation = (55, -35, 0)

        self.food = None
        self.segment_entities = []
        self.prev_cells = []

        self.build_arena()
        self.build_hud()
        self.reset()

    # ------------------------------------------------------------------ world
    def build_arena(self):
        Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
               color=color.rgb(34, 78, 46))

        grid_col = color.rgb(58, 116, 78)
        for i in range(GRID + 1):
            x = -HALF + i
            Entity(model='cube', scale=(0.04, 0.02, GRID),
                   position=(x, 0.02, 0), color=grid_col)
            Entity(model='cube', scale=(GRID, 0.02, 0.04),
                   position=(0, 0.02, x), color=grid_col)

        t = 0.8          # wall thickness
        h = 1.2          # wall height
        wall_col = color.rgb(96, 102, 122)
        Entity(model='cube', scale=(GRID + 2 * t, h, t),
               position=(0, h / 2 - 0.2, -HALF - t / 2), color=wall_col)
        Entity(model='cube', scale=(GRID + 2 * t, h, t),
               position=(0, h / 2 - 0.2, HALF + t / 2), color=wall_col)
        Entity(model='cube', scale=(t, h, GRID),
               position=(-HALF - t / 2, h / 2 - 0.2, 0), color=wall_col)
        Entity(model='cube', scale=(t, h, GRID),
               position=(HALF + t / 2, h / 2 - 0.2, 0), color=wall_col)

    def build_hud(self):
        self.score_text = Text(text='Score: 0', position=(-0.86, 0.44),
                               scale=1.7, color=color.white)
        self.speed_text = Text(text='', position=(-0.86, 0.36),
                               scale=1.1, color=color.gray)
        Text(text='Arrows / WASD to steer    |    R restart    |    ESC quit',
             position=(-0.86, -0.45), scale=1.1, color=color.gray)
        self.over_text = Text(text='', position=(0, 0.06), scale=3.2,
                              color=color.orange)

    # ----------------------------------------------------------------- states
    def reset(self):
        for ent in self.segment_entities:
            destroy(ent)
        self.segment_entities = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

        start = (GRID // 2, GRID // 2)
        self.cells = [start, (start[0], start[1] - 1), (start[0], start[1] - 2)]
        self.prev_cells = list(self.cells)
        self.direction = (0, 1)
        self.pending = None
        self.score = 0
        self.game_over = False
        self.move_interval = BASE_INTERVAL
        self.move_timer = BASE_INTERVAL

        for i, cell in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            ent = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                         position=cell_to_world(cell), color=col)
            self.segment_entities.append(ent)

        self.over_text.text = ''
        self.spawn_food()
        self.refresh_hud()

    def spawn_food(self):
        taken = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]
        if not free:
            self.game_over = True
            self.over_text.text = 'BOARD FULL - YOU WIN!\nPress R to play again'
            return
        if self.food is not None:
            destroy(self.food)
        cell = random.choice(free)
        self.food_cell = cell
        self.food = Entity(model='cube', scale=0.8, rotation=(0, 45, 0),
                           position=cell_to_world(cell),
                           color=color.rgb(255, 140, 40))

    def die(self, message):
        self.game_over = True
        self.over_text.text = message + '\nPress R to play again'

    # ------------------------------------------------------------------ logic
    def step(self):
        if self.pending is not None:
            self.direction = self.pending
            self.pending = None

        dx, dy = self.direction
        hx, hy = self.cells[0]
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            return self.die('You hit the wall!')

        eating = (nx, ny) == self.food_cell
        body = self.cells if eating else self.cells[:-1]
        if (nx, ny) in body:
            return self.die('You hit yourself!')

        self.prev_cells = list(self.cells)
        self.cells.insert(0, (nx, ny))

        if eating:
            self.score += 1
            self.move_interval = max(MIN_INTERVAL,
                                     BASE_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            tail_entity = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                                 color=color.green,
                                 position=cell_to_world(self.cells[-1]))
            self.segment_entities.append(tail_entity)
            self.spawn_food()
            self.refresh_hud()
        else:
            destroy(self.segment_entities.pop())

    def refresh_hud(self):
        self.score_text.text = 'Score: %d' % self.score
        self.speed_text.text = 'Speed: %.1f steps/s' % (1.0 / self.move_interval)

    # ------------------------------------------------------------------ input
    def input(self, key):
        key = key.lower()
        if key == 'escape':
            application.quit()
            return
        if key == 'r':
            self.reset()
            return
        if self.game_over:
            return
        direction = KEY_TO_DIR.get(key)
        if direction is None:
            return
        cur = self.direction
        # ignore direct reversal
        if direction[0] + cur[0] == 0 and direction[1] + cur[1] == 0:
            return
        self.pending = direction

    # ----------------------------------------------------------------- update
    def update(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + math.sin(time.time() * 4.0) * 0.1

        if self.game_over or not self.segment_entities:
            return

        self.move_timer -= time.dt
        t = clamp(1.0 - self.move_timer / self.move_interval, 0, 1)

        last_prev = len(self.prev_cells) - 1
        for i, ent in enumerate(self.segment_entities):
            target = cell_to_world(self.cells[i])
            prev = cell_to_world(self.prev_cells[min(i, last_prev)])
            ent.position = prev if t >= 1.0 else lerp(prev, target, t)

        if self.move_timer <= 0:
            self.move_timer = self.move_interval
            self.step()


if __name__ == '__main__':
    SnakeGame().run()
