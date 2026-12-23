import random

from ursina import *
from ursina.shaders import lit_with_shadows_shader

# ----------------------------------------------------------------------------
# 3D Snake
#   grid  : 20 x 20 cells (1 world unit each)
#   keys  : arrows / WASD steer, R restarts, ESC quits
# ----------------------------------------------------------------------------

GRID = 20                      # board is GRID x GRID cells
CAMERA_HEIGHT = 22.0           # camera distance -> zoom level
START_SPEED = 0.24             # seconds per step at the beginning
MIN_SPEED = 0.075              # fastest the game ever gets
SPEED_PER_FOOD = 0.01          # how much faster every apple makes it

# movement is only allowed on these two grid axes
AXES = ((0, 1), (1, 0))


def random_free_cell(occupied):
    """return a random (x, y) cell that is not in `occupied`"""
    taken = set(occupied)
    free = [(x, y) for x in range(GRID) for y in range(GRID)
            if (x, y) not in taken]
    if not free:
        return None
    return random.choice(free)


def cell_to_world(cell):
    """grid cell -> world position of the cube representing it"""
    x, y = cell
    return (x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        # ---------------- board ----------------
        self.board = Entity(model='plane', scale=GRID, texture='white_cube',
                            texture_scale=(GRID, GRID), color=color.color(125, 45, 190),
                            shader=lit_with_shadows_shader, double_sided=True)
        Entity(model='plane', scale=GRID + 6, y=-0.06, color=color.color(40, 25, 90),
               shader=lit_with_shadows_shader, double_sided=True)

        Entity(model='sphere', color=color.orange, y=45, scale=8)      # "sun"
        sky = Entity(model='sphere', scale=300, double_sided=True,
                     color=color.color(200, 55, 95))

        # ---------------- camera ----------------
        camera.position = (0, CAMERA_HEIGHT, -CAMERA_HEIGHT)
        camera.look_at(Vec3(0, 0, 0))     # looks down at the board from an angle

        # ---------------- hud ----------------
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.gold)
        Text(text='Arrows / WASD to steer   -   R to restart',
             position=(-0.85, -0.45), scale=1.2, color=color.white)
        self.over_text = Text(text='', position=(0, 0.30), scale=4,
                              color=color.red, origin=(0, 0))

        # ---------------- snake ----------------
        start = GRID // 2 - 1
        self.snake = [(start, i) for i in range(2, -1, -1)]   # head = last item
        self.segments = []
        for cell in self.snake:
            e = Entity(model='cube', scale=0.9, shader=lit_with_shadows_shader)
            e.position = cell_to_world(cell)
            e.color = color.lime if cell == self.snake[-1] else color.green
            self.segments.append(e)

        self.direction = (0, 1)          # heading "away" from the camera
        self.pending_direction = self.direction
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.elapsed = 0.0
        self.spawn_food()

    # ------------------------------------------------------------ helpers
    @property
    def speed(self):
        return max(MIN_SPEED, START_SPEED - self.score * SPEED_PER_FOOD)

    @property
    def head(self):
        return self.snake[-1]

    def spawn_food(self):
        cell = random_free_cell(self.snake)
        if cell is None:                 # board completely filled -> you win
            self.game_over = True
            self.over_text.text = 'You filled the whole board!'
            return
        self.food = cell
        self.food_entity = Entity(model='cube', scale=0.8, y=0.5,
                                  color=color.red,
                                  shader=lit_with_shadows_shader)
        self.food_entity.position = cell_to_world(cell)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    # ------------------------------------------------------------ input
    def request(self, direction):
        if self.game_over:
            return
        current = self.direction
        if direction == (-current[0], -current[1]):
            return                       # no 180 degree turns
        self.pending_direction = direction

    # ------------------------------------------------------------ steps
    def step(self):
        self.direction = self.pending_direction
        dx, dy = self.direction
        hx, hy = self.head
        new_head = (hx + dx, hy + dy)

        # wall
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            return self.die()

        # self (the tail cell is freed again when we do not eat)
        body = self.snake[:-1] if new_head == self.food else self.snake
        if new_head in body:
            return self.die()

        self.snake.append(new_head)
        e = Entity(model='cube', scale=0.9, shader=lit_with_shadows_shader)
        e.position = cell_to_world(new_head)
        e.color = color.lime
        self.segments.append(e)

        if new_head == self.food:
            self.score += 1
            self.update_score()
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            old = self.snake.pop(0)
            destroy(self.segments.pop(0))
            self.segments[-1].color = color.green

    def die(self):
        self.game_over = True
        self.over_text.text = 'Game Over  -  press R'
        for s in self.segments:
            s.color = color.red

    def restart(self):
        for s in self.segments:
            destroy(s)
        if self.food_entity is not None:
            destroy(self.food_entity)
        self.__init__()

    # ------------------------------------------------------------ loop
    def update(self):
        if self.food_entity is not None:
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.5 + sin(time.time() * 4) * 0.18

        if self.game_over:
            return

        self.elapsed += time.dt
        if self.elapsed >= self.speed:
            self.elapsed = 0.0
            self.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.request((0, 1))
    elif key in ('down arrow', 's'):
        game.request((0, -1))
    elif key in ('left arrow', 'a'):
        game.request((-1, 0))
    elif key in ('right arrow', 'd'):
        game.request((1, 0))
    elif key == 'r':
        game.restart()
    elif key == 'escape':
        application.quit()


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

game = SnakeGame()

app.run()
