from ursina import *
from itertools import product
import random

# ---------------------------------------------------------------- settings
GRID = 20                      # 20 x 20 cells
CENTER = (GRID - 1) / 2        # so cell (9,9) sits at world (0, 0, 0)
BASE_STEP_TIME = 0.18          # seconds per move at the start
MIN_STEP_TIME = 0.06           # fastest the snake ever gets
SPEEDUP_PER_FOOD = 0.008

# the camera stands on the +z side of the board, so "-z" is the top of the
# screen -> pressing UP moves the snake towards smaller grid y values
DIR_UP    = (0, -1)
DIR_DOWN  = (0,  1)
DIR_LEFT  = (-1, 0)
DIR_RIGHT = (1,  0)

KEY_TO_DIRECTION = {
    'up arrow': DIR_UP,          'w': DIR_UP,
    'down arrow': DIR_DOWN,      's': DIR_DOWN,
    'left arrow': DIR_LEFT,      'a': DIR_LEFT,
    'right arrow': DIR_RIGHT,    'd': DIR_RIGHT,
}


def cell_to_world(cell, y=0.5):
    """grid cell (x, y) -> world position on the board"""
    return Vec3(cell[0] - CENTER, y, cell[1] - CENTER)


# ---------------------------------------------------------------- the game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.food = None
        self.food_cell = None
        self.snake_parts = []
        self.dead = False
        self.build_level()
        self.build_hud()
        self.setup_camera()
        self.reset()

    # ---------------------------------------------------------- scene
    def build_level(self):
        half = GRID / 2

        # floor
        Entity(model='cube', scale=(GRID, 1, GRID), position=(0, -0.5, 0),
               color=color.hex('#1f5130'), parent=self)

        # grid lines
        line_col = color.rgba(255, 255, 255, 45)
        for i in range(GRID + 1):
            p = i - half
            Entity(model='cube', scale=(0.035, 0.02, GRID), position=(p, 0.02, 0),
                   color=line_col, parent=self)
            Entity(model='cube', scale=(GRID, 0.02, 0.035), position=(0, 0.02, p),
                   color=line_col, parent=self)

        # border walls
        wall = color.hex('#7a5c3a')
        for pos, scl in (
            ((0, 0.35, -(half + 0.3)), (GRID + 1.2, 0.7, 0.6)),
            ((0, 0.35,  (half + 0.3)), (GRID + 1.2, 0.7, 0.6)),
            ((-(half + 0.3), 0.35, 0), (0.6, 0.7, GRID + 1.2)),
            (( (half + 0.3), 0.35, 0), (0.6, 0.7, GRID + 1.2)),
        ):
            Entity(model='cube', scale=scl, position=pos, color=wall, parent=self)

        DirectionalLight(rotation=(55, -25, 0), parent=self)

    def build_hud(self):
        self.score_text = Text(text='', position=(-0.87, 0.44), scale=1.8,
                               color=color.white, parent=camera)
        self.speed_text = Text(text='', position=(-0.87, 0.37), scale=1.1,
                               color=color.azure, parent=camera)
        Text(text='Arrows / WASD to steer   |   R to restart',
             position=(-0.87, -0.45), scale=1.1, color=color.gray, parent=camera)
        self.center_text = Text(text='', position=(0, 0.03), scale=2.4,
                                color=color.orange, parent=camera)

    def setup_camera(self):
        camera.position = Vec3(0, 22, 20)
        try:
            camera.look_at(Vec3(0, 0, 0))
        except Exception:
            camera.rotation_x = 48

    # ---------------------------------------------------------- state
    def reset(self):
        for part in self.snake_parts:
            destroy(part)
        self.snake_parts = []
        mid = GRID // 2
        self.path = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = DIR_RIGHT
        self.next_direction = DIR_RIGHT
        self.score = 0
        self.dead = False
        self.step_time = BASE_STEP_TIME
        self.step_timer = 0.0
        self.center_text.text = ''
        self.spawn_food()
        self.refresh_snake()
        self.update_hud()

    def spawn_food(self):
        occupied = set(self.path)
        free = [c for c in product(range(GRID), repeat=2) if c not in occupied]
        if not free:                       # board completely filled
            self.end_game('YOU FILLED THE WHOLE BOARD!')
            return
        self.food_cell = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', color=color.red, scale=0.7, parent=self)
        self.food.position = cell_to_world(self.food_cell, 0.55)

    # ---------------------------------------------------------- visuals
    def refresh_snake(self):
        while len(self.snake_parts) < len(self.path):
            self.snake_parts.append(Entity(model='cube', scale=0.9,
                                           color=color.lime, parent=self))
        while len(self.snake_parts) > len(self.path):
            destroy(self.snake_parts.pop())

        for i, (part, cell) in enumerate(zip(self.snake_parts, self.path)):
            part.position = cell_to_world(cell)
            if i == 0:
                part.color = color.hex('#00ff66')
                part.scale = 0.95
            else:
                part.color = color.lime if i % 2 else color.hex('#3fae2a')
                part.scale = 0.85

    def update_hud(self):
        self.score_text.text = f'SCORE  {self.score}'
        self.speed_text.text = f'SPEED  {BASE_STEP_TIME / self.step_time:.2f}x'

    # ---------------------------------------------------------- logic
    def end_game(self, reason):
        self.dead = True
        self.center_text.text = f'GAME OVER\n{reason}\n\npress R to play again'
        for part in self.snake_parts:
            part.color = color.red
        if self.food is not None:
            self.food.color = color.gray

    def step(self):
        self.direction = self.next_direction
        head = self.path[0]
        new_cell = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall
        if not (0 <= new_cell[0] < GRID and 0 <= new_cell[1] < GRID):
            self.end_game('YOU CRASHED INTO A WALL')
            return
        # self (the tail cell is freed on the same step, so ignore it)
        if new_cell in self.path[:-1]:
            self.end_game('YOU BIT YOURSELF')
            return

        self.path.insert(0, new_cell)

        if new_cell == self.food_cell:
            self.score += 1
            self.step_time = max(MIN_STEP_TIME,
                                 BASE_STEP_TIME - SPEEDUP_PER_FOOD * self.score)
            self.spawn_food()
            self.update_hud()
        else:
            self.path.pop()

        self.refresh_snake()

    # ---------------------------------------------------------- loop
    def update(self):
        if self.dead:
            if held_keys['r']:
                self.reset()
            return

        # steering (arrow keys + WASD), reversals are ignored
        for key, direction in KEY_TO_DIRECTION.items():
            if held_keys[key] and direction != (-self.direction[0], -self.direction[1]):
                self.next_direction = direction
                break

        # step by step movement, getting faster as the score grows
        self.step_timer += time.dt
        if self.step_timer >= self.step_time:
            self.step_timer = 0.0
            self.step()

        # little pulse on the food
        if not self.dead and self.food is not None:
            s = 0.7 + 0.12 * sin(time() * 5)
            self.food.scale = (s, s, s)


if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'
    window.size = (1200, 800)
    window.color = color.rgb(18, 22, 30)
    SnakeGame()
    run()
