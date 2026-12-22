import math
import random
from ursina import *

# ------------------------------------------------------------------ config
GRID         = 20          # 20 x 20 board
TILE         = 1.0
BOARD        = GRID * TILE
START_LEN    = 4
BASE_DELAY   = 0.22        # seconds per step at the start
MIN_DELAY    = 0.065       # fastest allowed step time
SPEEDUP      = 0.005       # speed gained per food eaten

HEAD_COLOR   = color.rgb(140, 255, 130)
BODY_COLOR   = color.rgb(40, 175, 95)
FOOD_COLOR   = color.rgb(255, 95, 60)
DEAD_COLOR   = color.rgb(210, 70, 70)


def cell_to_world(gx, gz, y=0.5):
    """Grid cell (gx, gz) -> world position."""
    return Vec3((gx - (GRID - 1) / 2) * TILE, y, (gz - (GRID - 1) / 2) * TILE)


# ------------------------------------------------------------------ app / window
app = Ursina()
window.title = '3D Snake'
window.size = (1280, 720)
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(15, 18, 28)

DirectionalLight(y=40, rotation=(50, -30, 0))

# camera looking down at the board from an angle
def setup_camera():
    cam_y, cam_z = 26.0, 24.0
    camera.position = (0, cam_y, -cam_z)
    camera.fov = 65
    pitch = math.degrees(math.atan2(cam_y, cam_z))
    for r in (pitch, -pitch):                 # pick whichever convention looks down
        camera.rotation = (r, 0, 0)
        try:
            if camera.forward.y < 0:
                break
        except AttributeError:
            camera.rotation = (pitch, 0, 0)
            break

setup_camera()

# ------------------------------------------------------------------ board
Entity(model='cube', scale=(BOARD + 1.0, 0.4, BOARD + 1.0), y=-0.2,
       color=color.rgb(38, 66, 46))

line_color = color.rgba(255, 255, 255, 45)
for i in range(GRID + 1):
    p = (i - GRID / 2) * TILE
    Entity(model='cube', scale=(0.02, 0.02, BOARD), position=(p, 0.015, 0),
           color=line_color, unlit=True)
    Entity(model='cube', scale=(BOARD, 0.02, 0.02), position=(0, 0.015, p),
           color=line_color, unlit=True)

wall_t, wall_h = 0.45, 0.9
half = BOARD / 2
for s, p in (
    ((BOARD + 2 * wall_t, wall_h, wall_t), (0, wall_h / 2, -(half + wall_t / 2))),
    ((BOARD + 2 * wall_t, wall_h, wall_t), (0, wall_h / 2,  (half + wall_t / 2))),
    ((wall_t, wall_h, BOARD), (-(half + wall_t / 2), wall_h / 2, 0)),
    ((wall_t, wall_h, BOARD), ( (half + wall_t / 2), wall_h / 2, 0)),
):
    Entity(model='cube', scale=s, position=p, color=color.rgb(70, 92, 122))

# ------------------------------------------------------------------ ui
score_text = Text(text='', position=(-0.7, 0.44), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD : steer      R : restart',
                 position=(0, -0.45), scale=1.0, color=color.rgba(255, 255, 255, 170))
game_over_text = Text(text='', position=(0, 0.08), scale=2.2, color=color.orange)


# ------------------------------------------------------------------ game
class SnakeGame:
    def __init__(self):
        self.segments = []
        self.body = []
        self.food_entity = None
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.food = None
        self.score = 0
        self.state = 'playing'
        self.move_timer = 0.0
        self.reset()

    # ---------------- state helpers
    @property
    def delay(self):
        return max(MIN_DELAY, BASE_DELAY - self.score * SPEEDUP)

    def clear_board(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def reset(self):
        self.clear_board()
        self.body = [(GRID // 2, GRID // 2 - i) for i in range(START_LEN)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.state = 'playing'
        self.move_timer = 0.0
        game_over_text.text = ''
        for i, c in enumerate(self.body):
            e = Entity(model='cube',
                       scale=0.95 if i == 0 else 0.9,
                       position=cell_to_world(c[0], c[1], 0.5 if i == 0 else 0.45),
                       color=HEAD_COLOR if i == 0 else BODY_COLOR)
            self.segments.append(e)
        self.spawn_food()
        self.update_score_text()

    def update_score_text(self):
        score_text.text = 'Score: {}'.format(self.score)

    def spawn_food(self):
        occupied = set(self.body)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.food = None
            self.win()
            return
        self.food = random.choice(free)
        if self.food_entity is None:
            self.food_entity = Entity(model='cube', scale=0.72, color=FOOD_COLOR)
        self.food_entity.position = cell_to_world(self.food[0], self.food[1], 0.5)

    # ---------------- input
    def turn(self, dx, dz):
        if self.state != 'playing':
            return
        if (dx, dz) == (-self.direction[0], -self.direction[1]):
            return                              # no 180 degree turns
        if (dx, dz) == self.direction:
            return
        self.next_direction = (dx, dz)

    # ---------------- end states
    def die(self, message):
        self.state = 'dead'
        for e in self.segments:
            e.color = DEAD_COLOR
        game_over_text.text = ('GAME OVER\n{}\nScore: {}\n\nPress  R  to restart'
                               .format(message, self.score))

    def win(self):
        self.state = 'won'
        game_over_text.text = 'YOU WIN!\nScore: {}\n\nPress  R  to play again'.format(self.score)

    # ---------------- one grid step
    def step(self):
        self.direction = self.next_direction
        hx, hz = self.body[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die('You crashed into a wall!')
            return

        eating = (self.food == (nx, nz))
        obstacles = self.body if eating else self.body[:-1]
        if (nx, nz) in obstacles:
            self.die('You ran into yourself!')
            return

        self.body.insert(0, (nx, nz))
        self.segments.insert(0, Entity(model='cube', scale=0.95,
                                       position=cell_to_world(nx, nz, 0.5),
                                       color=HEAD_COLOR))
        if eating:
            self.score += 1
            self.update_score_text()
            self.spawn_food()
        else:
            self.body.pop()
            destroy(self.segments.pop())

    # ---------------- per frame
    def update(self):
        if self.state == 'playing':
            self.move_timer += time.dt
            if self.move_timer >= self.delay:
                self.move_timer = 0.0
                self.step()

        if self.food_entity is not None and self.state == 'playing':
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.5 + math.sin(time.time() * 5) * 0.12


game = SnakeGame()


# ------------------------------------------------------------------ hooks
def input(key):
    k = key.lower()
    if k in ('up arrow', 'w'):
        game.turn(0, 1)
    elif k in ('down arrow', 's'):
        game.turn(0, -1)
    elif k in ('left arrow', 'a'):
        game.turn(-1, 0)
    elif k in ('right arrow', 'd'):
        game.turn(1, 0)
    elif k in ('r', 'space'):
        game.reset()


def update():
    game.update()


app.run()
