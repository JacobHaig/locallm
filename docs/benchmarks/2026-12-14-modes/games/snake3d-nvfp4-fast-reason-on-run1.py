"""
3D Snake for the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:  Arrow keys / WASD  -> steer      R -> restart after a crash
The snake walks one cell at a time on a 20x20 board, eats red cubes to grow,
and every apple makes it a little faster.  Hitting a wall or your own body
ends the game.
"""

from ursina import *
from math import sin
from random import choice

# --------------------------------------------------------------------------
# configuration
# --------------------------------------------------------------------------
GRID        = 20                    # board is GRID x GRID cells
CELL        = 1.0                   # world size of one cell
OFFSET      = (GRID - 1) / 2.0      # keeps the board centred on the origin
BOARD_HALF  = GRID / 2.0

START_DELAY = 0.20                  # seconds per step at score 0
MIN_DELAY   = 0.055                 # fastest the snake is allowed to go
SPEED_UP    = 0.006                 # delay removed per apple eaten

FLOOR_COLOR = color.rgb(28, 32, 42)
GRID_COLOR  = color.rgb(58, 66, 84)
WALL_COLOR  = color.rgb(96, 108, 132)
BODY_COLOR  = color.rgb(70, 190, 105)
HEAD_COLOR  = color.rgb(180, 255, 140)
FOOD_COLOR  = color.rgb(235, 65, 75)

UP_KEYS    = ('w', 'up arrow')
DOWN_KEYS  = ('s', 'down arrow')
LEFT_KEYS  = ('a', 'left arrow')
RIGHT_KEYS = ('d', 'right arrow')


def cell_position(x, y):
    """World position of the centre of grid cell (x, y)."""
    return Vec3((x - OFFSET) * CELL, 0.5, (y - OFFSET) * CELL)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food = None
        self.anim_time = 0.0
        self._build_board()

        # on screen HUD (parented to the camera so it always faces the player)
        self.score_text = Text(text='SCORE 0', position=(-2.4, 1.6, 5),
                               font_size=20, scale=0.9,
                               color=color.white, parent=camera)
        self.info_text = Text(text='', position=(-2.4, 0.9, 5),
                              font_size=16, scale=0.7,
                              color=color.rgb(255, 225, 120), parent=camera)

        self.reset()

    # ---------------------------------------------------------------- board
    def _build_board(self):
        # floor (a flat cube, so its orientation is unambiguous)
        Entity(model='cube', scale=(GRID + 2, 1, GRID + 2),
               position=(0, -0.5, 0), color=FLOOR_COLOR)

        # grid lines
        for i in range(GRID + 1):
            t = -BOARD_HALF + i * CELL
            Entity(model='cube', scale=(0.05, 0.03, GRID),
                   position=(t, 0.02, 0), color=GRID_COLOR)
            Entity(model='cube', scale=(GRID, 0.03, 0.05),
                   position=(0, 0.02, t), color=GRID_COLOR)

        # walls marking the border of the play field
        w = 0.6
        Entity(model='cube', scale=(w, 1.3, GRID + 2 * w),
               position=(BOARD_HALF + w / 2, 0.15, 0), color=WALL_COLOR)
        Entity(model='cube', scale=(w, 1.3, GRID + 2 * w),
               position=(-BOARD_HALF - w / 2, 0.15, 0), color=WALL_COLOR)
        Entity(model='cube', scale=(GRID + 2 * w, 1.3, w),
               position=(0, 0.15, BOARD_HALF + w / 2), color=WALL_COLOR)
        Entity(model='cube', scale=(GRID + 2 * w, 1.3, w),
               position=(0, 0.15, -BOARD_HALF - w / 2), color=WALL_COLOR)

    # ---------------------------------------------------------------- reset
    def reset(self):
        for entity in self.snake_entities:
            destroy(entity)
        if self.food is not None:
            destroy(self.food)

        self.snake_entities = []
        self.food = None

        self.cells = [(9, 10), (8, 10), (7, 10)]          # last one is the head
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.delay = START_DELAY
        self.step_timer = 0.0
        self.game_over = False

        for i, (cx, cy) in enumerate(self.cells):
            entity = Entity(model='cube', scale=0.85,
                            position=cell_position(cx, cy),
                            color=HEAD_COLOR if i == len(self.cells) - 1 else BODY_COLOR)
            self.snake_entities.append(entity)

        self._spawn_food()
        self._refresh_hud()
        self.info_text.text = 'ARROW KEYS / WASD TO STEER'

    # ----------------------------------------------------------------- food
    def _spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:                                   # board completely filled
            self._end_game('YOU FILLED THE BOARD')
            return

        self.food_position = choice(free)
        self.food = Entity(model='cube', scale=0.75,
                           position=cell_position(*self.food_position),
                           color=FOOD_COLOR)

    # ---------------------------------------------------------------- input
    def _handle_input(self):
        if 'r' in held_keys and self.game_over:
            self.reset()
            return
        if self.game_over:
            return

        wanted = None
        if any(k in held_keys for k in UP_KEYS):
            wanted = Vec3(0, 0, 1)
        elif any(k in held_keys for k in DOWN_KEYS):
            wanted = Vec3(0, 0, -1)
        elif any(k in held_keys for k in LEFT_KEYS):
            wanted = Vec3(-1, 0, 0)
        elif any(k in held_keys for k in RIGHT_KEYS):
            wanted = Vec3(1, 0, 0)

        if wanted is None:
            return

        if self.info_text.text:
            self.info_text.text = ''

        # forbid reversing straight into the neck
        reverse = wanted.x * self.direction.x + wanted.z * self.direction.z
        if reverse < -0.5:
            return

        self.next_direction = wanted

    # ----------------------------------------------------------------- step
    def _step(self):
        self.direction = self.next_direction

        head_x, head_y = self.cells[-1]
        nx, ny = head_x + self.direction.x, head_y + self.direction.z

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self._end_game('YOU RAN INTO A WALL')
            return

        eating = ((nx, ny) == self.food_position)
        body = self.cells if eating else self.cells[:-1]   # tail cell frees up

        # self collision
        if (nx, ny) in body:
            self._end_game('YOU BIT YOURSELF')
            return

        self.cells.append((nx, ny))
        new_head = Entity(model='cube', scale=0.85,
                          position=cell_position(nx, ny), color=HEAD_COLOR)
        if len(self.snake_entities) > 1:
            self.snake_entities[-1].color = BODY_COLOR
        self.snake_entities.append(new_head)

        if eating:
            if self.food is not None:
                destroy(self.food)
            self.food = None
            self.score += 1
            self.delay = max(MIN_DELAY, START_DELAY - self.score * SPEED_UP)
            self._spawn_food()
        else:
            tail = self.snake_entities.pop(0)
            destroy(tail)
            self.cells.pop(0)

        self._refresh_hud()

    # ------------------------------------------------------------ end state
    def _end_game(self, reason):
        self.game_over = True
        self.info_text.text = reason + '   |   PRESS  R  TO RESTART'

    def _refresh_hud(self):
        self.score_text.text = 'SCORE  %d      LENGTH  %d' % (self.score, len(self.cells))

    # --------------------------------------------------------------- update
    def update(self):
        self._handle_input()

        if not self.game_over:
            self.step_timer += time.dt
            if self.step_timer >= self.delay:
                self.step_timer = 0.0
                self._step()

        # gentle food animation
        self.anim_time += time.dt
        if self.food is not None:
            self.food.rotation_y += time.dt * 90
            s = 0.72 + 0.10 * sin(self.anim_time * 7.0)
            self.food.scale = (s, s, s)


def main():
    app = Ursina()

    window.title = '3D Snake'
    window.exit_button.visible = False
    camera.background_color = color.rgb(12, 14, 20)

    # camera looking down at the board from an angle
    camera.position = Vec3(0, 21, -18)
    camera.rotation = (50, 0, 0)

    game = SnakeGame()

    def update():
        game.update()

    app.run()


if __name__ == '__main__':
    main()
