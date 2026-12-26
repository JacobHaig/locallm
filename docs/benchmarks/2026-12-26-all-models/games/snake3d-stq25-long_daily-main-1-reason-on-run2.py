from ursina import *
import random
import math

# ------------------------------------------------------------------ settings
GRID        = 20                 # board is GRID x GRID cells
HALF        = (GRID - 1) / 2     # 9.5  -> keeps the board centred on the origin
START_SPEED = 3.0                # snake steps per second
SPEED_GAIN  = 0.18               # extra steps per second for every apple eaten
MAX_SPEED   = 9.0                # speed cap

KEYMAP = {
    'up arrow':    (0,  1), 'w': (0,  1),
    'down arrow':  (0, -1), 's': (0, -1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1,  0), 'd': (1,  0),
}


def world(cell):
    """grid cell (x, z)  ->  world position"""
    return Vec3(cell[0] - HALF, 0.5, cell[1] - HALF)


# ------------------------------------------------------------------ app / window
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(24, 27, 38)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.fov = 60
camera.position = (0, 19, -17)
try:
    camera.look_at(Vec3(0, 0, 1))      # look down at the board from an angle
except Exception:
    camera.rotation_x = 45

# ------------------------------------------------------------------ board
board = Entity()
Entity(parent=board, model='plane', scale=(GRID + 3, GRID + 3),
       position=(0, -0.09, 0), color=color.rgb(52, 55, 70))

for gx in range(GRID):
    for gz in range(GRID):
        tile = color.rgb(46, 96, 60) if (gx + gz) % 2 == 0 else color.rgb(37, 81, 50)
        Entity(parent=board, model='cube', scale=(1, 0.08, 1),
               position=(gx - HALF, -0.04, gz - HALF), color=tile)

wall_color = color.rgb(205, 205, 216)
wall_pos = HALF + 1.5
for pos, scale in (((0, 0.5,  wall_pos), (GRID + 3, 1, 1)),
                   ((0, 0.5, -wall_pos), (GRID + 3, 1, 1)),
                   (( wall_pos, 0.5, 0), (1, 1, GRID + 3)),
                   ((-wall_pos, 0.5, 0), (1, 1, GRID + 3))):
    Entity(parent=board, model='cube', position=pos, scale=scale, color=wall_color)

# ------------------------------------------------------------------ ui
score_text    = Text('', position=(-0.85, 0.44), scale=1.5, color=color.white)
hint_text     = Text('WASD / ARROW KEYS  steer        R  restart',
                     position=(-0.85, -0.44), scale=1.0, color=color.gray)
over_text     = Text('', position=(0, 0.06), scale=2.6, color=color.orange)
restart_text  = Text('press  R  to play again', position=(0, -0.06),
                     scale=1.3, color=color.white)
over_text.enabled = False
restart_text.enabled = False


# ------------------------------------------------------------------ game logic
class SnakeGame(Entity):
    def __init__(self):
        super().__init__(model=None)
        self.segments = []
        self.snake = []
        self.food = None
        self.food_pos = None
        self.key_state = {}
        self.queue = []
        self.timer = 0.0
        self.reset()

    # ---------------------------------------------------------- setup / reset
    def clear(self):
        for seg in self.segments:
            destroy(seg)
        if self.food is not None:
            destroy(self.food)
        self.segments = []
        self.food = None

    def reset(self):
        self.clear()
        self.snake = [(10, 10), (10, 9), (10, 8)]     # head first
        self.direction = (0, 1)
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.alive = True
        self.queue = []
        for i, cell in enumerate(self.snake):
            self.segments.append(self.make_segment(cell, head=(i == 0)))
        self.spawn_food()
        over_text.enabled = False
        restart_text.enabled = False
        self.update_text()

    def make_segment(self, cell, head=False):
        return Entity(model='cube', position=world(cell),
                      scale=(0.95 if head else 0.9,) * 3,
                      color=color.lime if head else color.green)

    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
        if not free:                                  # board completely filled
            self.finish('YOU WIN!')
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', position=world(self.food_pos),
                           scale=0.8, color=color.red)

    def update_text(self):
        score_text.text = 'SCORE  %d        SPEED  %.1f' % (self.score, self.speed)

    def finish(self, message):
        self.alive = False
        over_text.text = message
        over_text.enabled = True
        restart_text.enabled = True
        for i, seg in enumerate(self.segments):
            seg.color = color.red if i == 0 else color.orange

    # ---------------------------------------------------------- input
    def poll_keys(self):
        for key, direction in KEYMAP.items():
            now = held_keys.get(key, 0) > 0
            if now and not self.key_state.get(key, False):
                self.queue.append(direction)
            self.key_state[key] = now
        if len(self.queue) > 3:
            del self.queue[:-3]

    def take_direction(self):
        """first buffered turn that is legal (no 180 degree reversal)"""
        while self.queue:
            d = self.queue.pop(0)
            if d == self.direction:
                continue
            if d[0] + self.direction[0] == 0 and d[1] + self.direction[1] == 0:
                continue
            return d
        return None

    # ---------------------------------------------------------- one step
    def step(self):
        d = self.take_direction()
        if d is not None:
            self.direction = d

        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.finish('GAME OVER  -  you hit a wall')

        eats = (nx, nz) == self.food_pos
        body = self.snake if eats else self.snake[:-1]   # tail frees up if not eating
        if (nx, nz) in body:
            return self.finish('GAME OVER  -  you hit yourself')

        self.snake.insert(0, (nx, nz))

        if eats:
            self.score += 1
            self.speed = min(MAX_SPEED, self.speed + SPEED_GAIN)
            self.segments.append(self.make_segment((nx, nz)))
            if self.food is not None:
                destroy(self.food)
            self.food = None
            self.food_pos = None
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

        for seg, cell in zip(self.segments, self.snake):
            seg.position = world(cell)

        self.update_text()

    # ---------------------------------------------------------- frame
    def update(self):
        if held_keys.get('r', 0) > 0:
            self.reset()
            return

        if not self.alive:
            return

        self.poll_keys()

        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.position.y = 0.5 + 0.08 * math.sin(time.realTime * 4)

        self.timer += time.dt
        interval = 1.0 / self.speed
        steps = 0
        while self.timer >= interval and self.alive and steps < 2:
            self.timer -= interval
            steps += 1
            self.step()


game = SnakeGame()
app.run()
