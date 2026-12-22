# ============================================================================
#  URSINA 3D SNAKE
#  pip install ursina
#  run:  python snake3d.py
#
#  20 x 20 board, isometric camera, arrows / WASD steering, random food,
#  growing snake, wall + self collision, score display, R to restart and a
#  speed that increases with every snake you eat.
# ============================================================================

import random

from ursina import *
from ursina.prefabs.button import Button

# ---------------------------------------------------------------- settings --
GRID_SIZE   = 20          # board is GRID_SIZE x GRID_SIZE cells
SPEED       = 0.15        # seconds per move (lower = faster)
MAX_SPEED   = 0.05        # fastest (harder) step time
SPEED_STEP  = 0.008       # how much faster you get per snake eaten
FOOD_SCALE  = 0.5

AXES    = ('x', 'z')                      # the two board axes
OPPOSITE = {'x': -1, 'z': 1}              # +1 / -1 per axis
AXIS    = {'x': Vec3(1, 0, 0), 'z': Vec3(0, 0, 1)}

UPPER_LEFT = Vec3(-GRID_SIZE // 2 + 0.5, 0, GRID_SIZE // 2 - 0.5)  # row 0 / col 0
H = GRID_SIZE - 1

COLORS = {'snake_head': color.green, 'snake_body': color.azure,
          'snake_food': color.orange, 'snake_wall': color.gray,
          'snake_ground': color.dark_gray, 'snake_grid': color.gray}

# ------------------------------------------------------------------ helpers --
def cell_to_world(cell):
    """grid cell (row, col) -> world position on the board"""
    return Vec3(cell[1] + UPPER_LEFT.x, 0, cell[0] + UPPER_LEFT.z)


def world_to_cell(position):
    """world position -> grid cell, or None when outside the board"""
    col = int(round(position.x - UPPER_LEFT.x))
    row = int(round(position.z - UPPER_LEFT.z))
    if 0 <= row <= H and 0 <= col <= H:
        return (row, col)
    return None


def random_free_cell(occupied):
    """pick a random cell that is not used by the snake / walls / food"""
    free = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)
            if (r, c) not in occupied]
    return random.choice(free) if free else None


def make_label(text, position, size=0.035, bg=True):
    return Label(text=text, font='VeraMono.ttf', fontSize=size, color=color.white,
                 origin=(-0.5, 0), parent=camera.ui, position=position,
                 background=bool(bg), look=(0, 0, -1))


class SnakeGame(Entity):
    """All game logic lives here (it is also an Entity so it can be parented)."""

    def __init__(self, ui, on_change=None):
        super().__init__(parent=scene)
        self.ui = ui
        self.on_change = on_change
        self.restart()

    # ------------------------------------------------------------- state ---
    def restart(self):
        self.score = 0
        self.snakes = 0
        self.move_speed = SPEED
        self.game_over = False
        self.paused = False
        self.timer = 0.0

        self.walls = []
        for i in range(GRID_SIZE):                      # solid border cells
            self.walls.append((0, i))
            self.walls.append((GRID_SIZE - 1, i))
            self.walls.append((i, 0))
            self.walls.append((i, GRID_SIZE - 1))
        self.walls_set = set(self.walls)

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid, mid + 1), (mid, mid + 2)]   # head first
        self.direction = 'right'
        self.pending = 'right'
        self.food = None
        self.spawn_food()
        self.update_ui()

    def occupied(self):
        """cells that may never contain food"""
        return set(self.snake) | self.walls_set | ({self.food} if self.food else set())

    def spawn_food(self):
        cell = random_free_cell(self.occupied())
        if cell is None:                    # board is full -> you win!
            self.win()
            return
        self.food = cell
        if self.on_change:
            self.on_change()

    # ---------------------------------------------------------- controls ---
    def steer(self, direction):
        """queue a turn (90 degrees only, never straight into yourself)"""
        if self.game_over or direction is None:
            return
        if OPPOSITE.get(direction, 0) == OPPOSITE.get(self.pending, 0):
            return
        self.pending = direction

    def toggle_pause(self):
        if not self.game_over:
            self.paused = not self.paused

    # ------------------------------------------------------------- update --
    def update(self):
        if self.game_over or self.paused:
            return
        self.timer += time()
        if self.timer >= self.move_speed:
            self.timer = 0
            self.step()

    def step(self):
        self.direction = self.pending

        head_row, head_col = self.snake[0]
        dr = 1 if self.direction == 'up' else (-1 if self.direction == 'down' else 0)
        dc = 1 if self.direction == 'right' else (-1 if self.direction == 'left' else 0)
        new_head = (head_row + dr, head_col + dc)

        # wall / self collision -------------------------------------------
        if new_head in self.walls_set or new_head in self.snake:
            self.die()
            return

        self.snake.insert(0, new_head)

        # food -------------------------------------------------------------
        if new_head == self.food:
            self.score += 1
            self.snakes += 1
            self.move_speed = max(MAX_SPEED, SPEED - self.snakes * SPEED_STEP)
            self.spawn_food()
            self.update_ui()
        else:
            self.snake.pop()          # normal move: tail is removed

    # ------------------------------------------------------------- end -----
    def die(self):
        self.game_over = True
        self.ui.show_game_over()

    def win(self):
        self.game_over = True
        self.ui.show_win()

    # --------------------------------------------------------------- ui ----
    def update_ui(self):
        self.ui.update_info(self.score, self.snakes, self.move_speed)


# --------------------------------------------------------------------- ui ---
class GameUI(Entity):
    def __init__(self, game):
        super().__init__(parent=scene)
        self.game = game
        self.info = make_label('', (0.5, 0.47), size=0.032)
        self.help = make_label('ARROWS / WASD  steer    SPACE  pause    R  restart',
                               (-0.5, -0.47), size=0.028, bg=False)
        self.overlay = None
        self.update_info(game.score, game.snakes, game.move_speed)

    def update_info(self, score, snakes, speed):
        self.info.text = f'SCORE  {score}     SNAKES  {snakes}     SPEED  {1 / speed:.1f}/s'

    def _clear_overlay(self):
        if self.overlay is not None:
            destroy(self.overlay)
            self.overlay = None

    def show_game_over(self):
        self._clear_overlay()
        self.overlay = Entity(parent=camera.ui)
        Label(text='GAME  OVER', font='VeraMono.ttf', fontSize=0.09,
              color=color.red, origin=(0, 0), position=(0, 0.08),
              parent=self.overlay, look=(0, 0, -1))
        Label(text=f'score  {self.game.score}', font='VeraMono.ttf', fontSize=0.045,
              color=color.white, origin=(0, 0), position=(0, -0.04),
              parent=self.overlay, look=(0, 0, -1))
        Button(text='RESTART  (R)', scale=(0.3, 0.07), origin=(0, 0),
               position=(0, -0.16), parent=self.overlay,
               on_click=self.game.restart, style={'hover_color': color.light_gray})

    def show_win(self):
        self._clear_overlay()
        self.overlay = Entity(parent=camera.ui)
        Label(text='YOU  WIN!', font='VeraMono.ttf', fontSize=0.09,
              color=color.green, origin=(0, 0), position=(0, 0.08),
              parent=self.overlay, look=(0, 0, -1))
        Label(text=f'score  {self.game.score}', font='VeraMono.ttf', fontSize=0.045,
              color=color.white, origin=(0, 0), position=(0, -0.04),
              parent=self.overlay, look=(0, 0, -1))
        Button(text='PLAY  AGAIN  (R)', scale=(0.35, 0.07), origin=(0, 0),
               position=(0, -0.16), parent=self.overlay,
               on_click=self.game.restart, style={'hover_color': color.light_gray})


# ------------------------------------------------------------------- scene --
app = Ursina()
window.title = 'Ursina 3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
Scene.background_color = color.hex('#101018')

# camera looking down at the board from an angle ------------------------------
camera.position = (0, 24, -22)
try:
    camera.look_at(Vec3(0, 0, 0))
except AttributeError:
    camera.rotation_x = 47
DirectionalLight(rotation=(45, -30, 0))
AmbientLight(color=color.rgba(120, 120, 140, 255))

# board -----------------------------------------------------------------------
Entity(model='plane', scale=GRID_SIZE, texture='white_cube', color=COLORS['snake_ground'],
       collider=None)

grid_mesh = Mesh(vertices=[(c - GRID_SIZE / 2, 0.02, r - GRID_SIZE / 2)
                           for r in range(GRID_SIZE + 1) for c in range(GRID_SIZE + 1)],
                 triangles=[], mode='lines')
Entity(model=grid_mesh, color=COLORS['snake_grid'], collider=None)

wall_mesh = Mesh(vertices=[cell_to_world(c) + Vec3(0, 0.5, 0) for c in range(GRID_SIZE)],
                 triangles=[])
walls = Entity(model=wall_mesh, color=COLORS['snake_wall'], scale=(1, 1, 1))

# food ------------------------------------------------------------------------
food = Entity(model='cube', scale=FOOD_SCALE, color=COLORS['snake_food'])

# the snake -------------------------------------------------------------------
snake_body_mesh = Mesh(vertices=[(0, 0.5, 0)], triangles=[], mode='instances')
snake_head_mesh = Mesh(vertices=[(0, 0.5, 0)], triangles=[], mode='instances')
snake_body = Entity(model=snake_body_mesh, color=COLORS['snake_body'])
snake_head = Entity(model=snake_head_mesh, color=COLORS['snake_head'])


# ------------------------------------------------------- snake mesh helpers --
def rebuild_snake_mesh(snake):
    """one instanced cube per body segment / head, positioned on the board"""
    head, body = snake[0], snake[1:]
    snake_head_mesh.vertices = [cell_to_world(head) + Vec3(0, 0.5, 0)]
    snake_body_mesh.vertices = [cell_to_world(c) + Vec3(0, 0.5, 0) for c in body]


# ------------------------------------------------------------ game / glue ----
game = SnakeGame(GameUI=None) if False else None      # placeholder (created below)

ui = GameUI(None)
game = SnakeGame(ui, on_change=lambda: None)
ui.game = game


def refresh_visuals():
    rebuild_snake_mesh(game.snake)
    if game.food:
        food.world_position = cell_to_world(game.food)
    else:
        food.world_position = Vec3(0, -50, 0)


def restart_game():
    game.restart()
    refresh_visuals()
    ui.overlay = None
    if ui.overlay is not None:
        destroy(ui.overlay)
    ui.update_info(game.score, game.snakes, game.move_speed)


game.on_change = refresh_visuals
game.ui = ui
restart_game()


# -------------------------------------------------------------- input -------
def input(key):
    if key in ('up arrow', 'w'):
        game.steer('up')
    elif key in ('down arrow', 's'):
        game.steer('down')
    elif key in ('left arrow', 'a'):
        game.steer('left')
    elif key in ('right arrow', 'd'):
        game.steer('right')
    elif key == 'space bar':
        game.toggle_pause()
    elif key == 'r':
        restart_game()
    elif key == 'escape':
        application.quit()


def update():
    refresh_visuals()


app.run()
