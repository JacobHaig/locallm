"""
3D Snake - a complete, playable snake game in a single file.
Engine: Ursina   (pip install ursina)

Controls:  Arrow keys / WASD  -> steer
           R                   -> restart
           ESC                 -> quit
"""

from ursina import *
import random
import math

# ------------------------------------------------------------------ settings
GRID = 20                 # 20 x 20 cells
BASE_SPEED = 5.0          # cells per second at the start
SPEED_GAIN = 0.25         # extra cells per second for every food eaten
MAX_SPEED = 13.0          # speed cap

KEYMAP = {
    'up':    (0,  1),  'w': (0,  1),
    'down':  (0, -1),  's': (0, -1),
    'left':  (-1, 0),  'a': (-1, 0),
    'right': (1,  0),  'd': (1,  0),
}
# yaw that makes the head "look" in the direction of travel
DIR_ROTATION = {(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270}

HEAD_COLOR = color.hex('#8ff54b')
TAIL_COLOR = color.hex('#137a45')
FOOD_COLOR = color.hex('#ff3b3b')


def cell_position(gx, gz):
    """Grid cell (x, z) -> world position. The board is centred on the origin."""
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


# --------------------------------------------------------------- environment
def build_environment():
    # floor
    Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
           color=color.hex('#2f4a2f'))

    # grid lines
    line_color = color.hex('#4c704c')
    for i in range(GRID + 1):
        p = -GRID / 2 + i
        Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.02, p),
               color=line_color)
        Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.02, 0),
               color=line_color)

    # walls around the board
    wall_color = color.hex('#6b4f2a')
    off = GRID / 2 + 0.25
    h = 1.0
    Entity(model='cube', scale=(GRID + 1, h, 0.5), position=(0, h / 2,  off), color=wall_color)
    Entity(model='cube', scale=(GRID + 1, h, 0.5), position=(0, h / 2, -off), color=wall_color)
    Entity(model='cube', scale=(0.5, h, GRID + 1), position=( off, h / 2, 0), color=wall_color)
    Entity(model='cube', scale=(0.5, h, GRID + 1), position=(-off, h / 2, 0), color=wall_color)


# ------------------------------------------------------------------- game
class Snake3D(Entity):
    def __init__(self):
        super().__init__(parent=scene)

        self.head = Entity(model='cube', scale=0.92, color=HEAD_COLOR)
        self.segments = []
        self.food = Entity(model='cube', scale=0.75, color=FOOD_COLOR)

        self.score_text = Text(text='SCORE  0', position=(-0.62, 0.45),
                               scale=1.4, parent=camera.ui, color=color.white)
        self.title_text = Text(text='3 D    S N A K E', position=(0, 0.46),
                               scale=1.2, parent=camera.ui, color=color.gold)
        self.help_text = Text(text='ARROWS / WASD to steer      R to restart      ESC to quit',
                              position=(0, -0.45), scale=1.0,
                              parent=camera.ui, color=color.gray)
        self.message_text = Text(text='', position=(0, 0.02), scale=2.2,
                                 parent=camera.ui, color=color.hex('#ff6a5e'))

        self.restart()

    # ------------------------------------------------------------ lifecycle
    def restart(self):
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]   # head first
        self.direction = (1, 0)
        self.next_direction = None
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.clock = 0.0
        self.food_cell = None

        self.head.color = HEAD_COLOR
        self.head.position = cell_position(*self.snake[0])
        self.head.rotation_y = DIR_ROTATION[self.direction]
        self.message_text.text = ''
        self.sync_body()
        self.update_score()
        self.spawn_food()

    def die(self, reason):
        self.alive = False
        self.head.color = color.hex('#ff4444')
        self.message_text.text = 'GAME OVER   {}   press R to restart'.format(reason)

    def update_score(self):
        speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_GAIN)
        self.score_text.text = 'SCORE  {}        SPEED  {:.1f}'.format(self.score, speed)

    # ----------------------------------------------------------------- food
    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:                      # board completely filled -> win
            self.alive = False
            self.message_text.text = 'YOU WIN!   press R to play again'
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_position(*self.food_cell)

    # ----------------------------------------------------------------- body
    def sync_body(self):
        needed = len(self.snake) - 1
        while len(self.segments) > needed:
            destroy(self.segments.pop())
        while len(self.segments) < needed:
            self.segments.append(Entity(model='cube', scale=0.8, parent=scene))
        for i, seg in enumerate(self.segments):
            seg.position = cell_position(*self.snake[i + 1])
            t = i / max(1, needed)
            seg.color = color.lerp(HEAD_COLOR, TAIL_COLOR, min(1.0, t))

    # ----------------------------------------------------------------- step
    def step(self):
        if self.next_direction is not None:
            self.direction = self.next_direction
            self.next_direction = None

        hx, hz = self.snake[0]
        nx = hx + self.direction[0]
        nz = hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die('you hit a wall')
            return

        eats = (nx, nz) == self.food_cell
        body_to_check = self.snake if eats else self.snake[:-1]   # tail cell frees up
        if (nx, nz) in body_to_check:
            self.die('you hit yourself')
            return

        old_tail = self.snake.pop()
        self.snake.insert(0, (nx, nz))
        if eats:
            self.snake.append(old_tail)        # grow by one cell
            self.score += 1
            self.update_score()
            self.spawn_food()

        self.head.position = cell_position(*self.snake[0])
        self.head.rotation_y = DIR_ROTATION[self.direction]
        self.sync_body()

    # --------------------------------------------------------------- update
    def update(self):
        self.clock += time.dt

        # decorative food animation
        self.food.rotation_y += 110 * time.dt
        self.food.rotation_x += 70 * time.dt
        self.food.y = 0.5 + 0.12 * abs(math.sin(self.clock * 3.0))

        if not self.alive:
            return

        self.timer += time.dt
        while self.alive and self.timer > 0:
            interval = 1.0 / min(MAX_SPEED, BASE_SPEED + self.score * SPEED_GAIN)
            if self.timer < interval:
                break
            self.timer -= interval
            self.step()

    # ---------------------------------------------------------------- input
    def input(self, key):
        if key == 'r':
            self.restart()
            return
        if key == 'escape':
            application.quit()
            return
        if not self.alive:
            return

        new_dir = KEYMAP.get(key)
        if new_dir is None:
            return
        current = self.next_direction if self.next_direction is not None else self.direction
        if new_dir == current or new_dir == (-current[0], -current[1]):
            return                      # ignore same / 180 degree turn
        self.next_direction = new_dir


# --------------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
try:
    window.color = color.hex('#0f1424')
except Exception:
    pass
window.fps_counter.enabled = False
window.exit_button.visible = False

# camera looking down at the board from an angle
camera.position = (0, 22, -18)
camera.rotation_x = 50
camera.fov = 60

main_light = DirectionalLight()
main_light.rotation = (55, -35, 0)
main_light.color = color.white

fill_light = DirectionalLight()
fill_light.rotation = (-35, 150, 0)
fill_light.color = color.hex('#5a6b8c')

build_environment()
game = Snake3D()

app.run()
