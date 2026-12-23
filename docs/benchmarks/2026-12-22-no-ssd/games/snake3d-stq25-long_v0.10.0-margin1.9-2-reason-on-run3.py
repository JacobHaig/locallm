from ursina import *
import random

# ---------------------------------------------------------------
# 3D Snake - Ursina engine (pip install ursina)
# ---------------------------------------------------------------

GRID = 20                    # 20 x 20 cells
OFF = (GRID - 1) / 2.0       # keeps the board centred on the origin

START_STEP = 0.22            # seconds per move at the beginning
MIN_STEP = 0.07              # fastest allowed step
SPEEDUP = 0.006              # step time removed for every food eaten

# The camera sits at -z looking toward +z, therefore on screen
# +z = "up/away" and -x = "right"
DIRS = {
    'up':    Vec2(0, 1),
    'down':  Vec2(0, -1),
    'left':  Vec2(1, 0),
    'right': Vec2(-1, 0),
}


def to_world(col, row):
    """grid cell -> world position (board lies flat on y = 0)"""
    return Vec3(col - OFF, 0.5, row - OFF)


class SnakeGame(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_board()

        self.score_text = Text(text='Score: 0', position=(-0.86, 0.44), scale=2,
                               color=color.white, parent=camera.ui)
        self.help_text = Text(text='Arrows / WASD to steer   -   R to restart',
                              position=(0, -0.45), scale=1.3, color=color.light_gray,
                              anchor_x='center', parent=camera.ui)
        self.over_text = Text(text='', position=(0, 0), scale=4, color=color.red,
                              anchor_x='center', anchor_y='center', parent=camera.ui)

        self.reset()

    # ---------------------------------------------------------- board
    def build_board(self):
        Entity(model='cube', scale=(GRID + 2, .4, GRID + 2),
               position=(0, -.2, 0), color=color.hex('#222b3d'))
        w = .5
        edge = OFF + .5 + w / 2
        for scale, pos in (((GRID + 2 * w, 1, w), (0, .5, edge)),
                           ((GRID + 2 * w, 1, w), (0, .5, -edge)),
                           ((w, 1, GRID + 2 * w), (edge, .5, 0)),
                           ((w, 1, GRID + 2 * w), (-edge, .5, 0))):
            Entity(model='cube', scale=scale, position=pos, color=color.hex('#3d7ea6'))

    # ---------------------------------------------------------- state
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        if self.food:
            destroy(self.food)
        self.food = None

        self.snake = [Vec2(10, 10), Vec2(10, 9), Vec2(10, 8)]
        for i, cell in enumerate(self.snake):
            e = Entity(model='cube', scale=.95, position=to_world(cell.x, cell.y),
                       color=color.lerp(color.green, color.green.dark, i / 6))
            self.segments.append(e)

        self.direction = DIRS['up']
        self.pending = self.direction
        self.turn_used = False
        self.score = 0
        self.alive = True
        self.step_time = START_STEP
        self.timer = 0.0
        self.score_text.text = 'Score: 0'
        self.over_text.text = ''
        self.spawn_food()

    def free_cells(self):
        taken = set(self.snake)
        return [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in taken]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.win()
            return
        c, r = random.choice(cells)
        self.food_pos = (c, r)
        self.food = Entity(model='cube', scale=.8, position=to_world(c, r),
                           color=color.hex('#ff3b3b'))

    # ---------------------------------------------------------- input
    def read_input(self):
        for name, key in (('up', 'up arrow'), ('down', 'down arrow'),
                          ('right', 'right arrow'), ('left', 'left arrow')):
            if held_keys[key]:
                self.steer(name)
                return
        for name, key in (('up', 'w'), ('down', 's'), ('right', 'd'), ('left', 'a')):
            if held_keys[key]:
                self.steer(name)
                return

    def steer(self, name):
        d = DIRS[name]
        if self.turn_used:                      # one turn per step
            return
        if d == -self.direction:                # no 180 degree turns
            return
        self.pending = d
        self.turn_used = True

    # ---------------------------------------------------------- logic
    def step(self):
        self.direction = self.pending
        self.turn_used = False

        head = self.snake[0] + self.direction
        eats = (head.x, head.y) == self.food_pos
        body = self.snake if eats else self.snake[:-1]

        hit_wall = not (0 <= head.x < GRID and 0 <= head.y < GRID)
        if hit_wall or head in body:
            self.die()
            return

        self.snake.insert(0, head)
        self.segments.insert(0, Entity(model='cube', scale=.95,
                                       position=to_world(head.x, head.y),
                                       color=color.lerp(color.green, color.green.dark, 0)))
        if not eats:
            destroy(self.segments.pop())

        if eats:
            self.score += 1
            self.step_time = max(MIN_STEP, self.step_time - SPEEDUP)
            self.score_text.text = 'Score: %d' % self.score
            self.spawn_food()

    def die(self):
        self.alive = False
        self.over_text.text = 'GAME OVER\npress R to restart'

    def win(self):
        self.alive = False
        self.over_text.text = 'YOU WIN!'

    # ---------------------------------------------------------- loop
    def update(self):
        if held_keys['r']:
            self.reset()
            return

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.rotation_x += time.dt * 60
            self.food.scale = .8 + .08 * sin(time.time() * 6)

        if not self.alive:
            return

        self.read_input()

        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer -= self.step_time
            self.step()


# --------------------------------------------------------------- app
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -26)
camera.rotation_x = 45

try:                                             # make sure we really look down
    if camera.forward.y > 0:
        camera.rotation_x = -camera.rotation_x
except AttributeError:
    pass

SnakeGame()

app.run()
