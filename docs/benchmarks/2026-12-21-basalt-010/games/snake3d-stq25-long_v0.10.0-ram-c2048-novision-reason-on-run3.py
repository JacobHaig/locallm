import random
from ursina import *

# ---------------------------------------------------------------- config
GRID        = 20          # 20 x 20 cells
CELL        = 1.0         # world size of one cell
HALF        = GRID * CELL / 2
START_SPEED = 0.20        # seconds per step
MIN_SPEED   = 0.07
SPEED_DROP  = 0.006       # how much faster per point

KEYMAP = {
    'up':    ['up arrow', 'w'],
    'down':  ['down arrow', 's'],
    'left':  ['left arrow', 'a'],
    'right': ['right arrow', 'd'],
}
DIR_VEC    = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE   = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


def cell_pos(x, y):
    """World position of the centre of grid cell (x, y)."""
    return Vec3((x - GRID / 2 + 0.5) * CELL, CELL / 2, (y - GRID / 2 + 0.5) * CELL)


# ---------------------------------------------------------------- entities
class SnakeSegment(Entity):
    def __init__(self, head=False, **kwargs):
        super().__init__(model='cube',
                         color=color.lime if head else color.green,
                         scale=(CELL * 0.92,) * 3,
                         origin_y=0.5,
                         **kwargs)


class FoodCube(Entity):
    def __init__(self, **kwargs):
        super().__init__(model='cube', color=color.red, scale=CELL * 0.7, origin_y=0.5, **kwargs)


# ---------------------------------------------------------------- game
class SnakeGame(App):
    def __init__(self):
        super().__init__(title='3D Snake  -  Ursina', size=(1200, 800))
        # camera looking down at an angle
        camera.position = (0, 24, -19)
        camera.rotation = (50, 0, 0)
        mouse.visible = False

        self.build_world()
        self.build_ui()
        self.new_game()

    # ------------------------------------------------------------ world
    def build_world(self):
        Entity(model='plane',
               texture='white_cube',
               texture_scale=(GRID, GRID),
               scale=(GRID, GRID),
               rotation_x=90,
               color=color.rgb(48, 110, 70),
               origin_y=0.5)

        wall = dict(color=color.gray.dark, origin_y=0.5)
        t = 0.5
        Entity(model='cube', scale=(GRID + t * 2, 1.2, t), position=(0, 0.6,  HALF + t / 2), **wall)
        Entity(model='cube', scale=(GRID + t * 2, 1.2, t), position=(0, 0.6, -HALF - t / 2), **wall)
        Entity(model='cube', scale=(t, 1.2, GRID),         position=( HALF + t / 2, 0.6, 0), **wall)
        Entity(model='cube', scale=(t, 1.2, GRID),         position=(-HALF - t / 2, 0.6, 0), **wall)

    def build_ui(self):
        self.score_text = Text(text='', position=(-0.47, 0.45), scale=1.4, color=color.white)
        self.info_text  = Text(text='Arrows / WASD to steer   |   R to restart',
                               position=(-0.47, -0.46), scale=1.0, color=color.gray.light)
        self.over_text  = Text(text='', position=(0, 0), scale=2.2, color=color.red,
                               anchor_v='center', anchor_h='center', enabled=False)

    # ------------------------------------------------------------ state
    def new_game(self):
        for e in getattr(self, 'segments', []):
            e.destroy()
        if getattr(self, 'food', None):
            self.food.destroy()

        self.direction = 'right'
        self.pending   = 'right'
        self.score     = 0
        self.speed     = START_SPEED
        self.timer     = 0.0
        self.alive     = True
        self.won       = False

        self.segments = []
        self.cells = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        for i, (x, y) in enumerate(self.cells):
            seg = SnakeSegment(head=(i == 0), position=cell_pos(x, y))
            self.segments.append(seg)

        self.over_text.enabled = False
        self.spawn_food()
        self.update_ui()

    # ------------------------------------------------------------ food
    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.game_over(win=True)
            return
        self.food = FoodCube(position=cell_pos(*random.choice(free)))

    # ------------------------------------------------------------ logic
    def step(self):
        # commit steering
        if self.pending != OPPOSITE[self.direction]:
            self.direction = self.pending

        dx, dy = DIR_VEC[self.direction]
        hx, hy = self.cells[0]
        nx, ny = hx + dx, hy + dy

        # wall
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            return self.game_over()

        # self (tail cell frees up this step unless we grow)
        eating = (nx, ny) == (self.food.position.round() and self.food_cell())
        body = self.cells[:-1] if eating else self.cells
        if (nx, ny) in body:
            return self.game_over()

        self.cells.insert(0, (nx, ny))

        if eating:
            self.score += 1
            self.speed = max(MIN_SPEED, START_SPEED - self.score * SPEED_DROP)
            self.segments.append(SnakeSegment(position=cell_pos(*self.cells[-1])))
            self.food.destroy()
            self.food = None
            self.spawn_food()
            self.update_ui()
        else:
            self.cells.pop()

        for seg, (x, y) in zip(self.segments, self.cells):
            seg.position = cell_pos(x, y)
            seg.rotation_y = lerp(seg.rotation_y, 0, time.dt * 12)

    def food_cell(self):
        if not self.food:
            return (-1, -1)
        p = self.food.position
        return (int(round(p.x / CELL + GRID / 2 - 0.5)),
                int(round(p.z / CELL + GRID / 2 - 0.5)))

    def game_over(self, win=False):
        self.alive = False
        self.won = win
        self.segments[0].color = color.orange
        self.over_text.text = 'YOU WIN!  score %d' % self.score if win \
                             else 'GAME OVER  -  score %d\n\npress  R  to restart' % self.score
        self.over_text.enabled = True

    def update_ui(self):
        self.score_text.text = 'Score: %d' % self.score
        self.info_text.text = 'Speed: %.1f   |   Arrows / WASD steer   |   R restart' % (1.0 / self.speed)

    # ------------------------------------------------------------ loop
    def update(self):
        # food decoration
        if getattr(self, 'food', None):
            self.food.rotation_y += time.dt * 120
            self.food.scale = CELL * (0.65 + 0.08 * sin(time.time() * 6))

        if not self.alive:
            if held_keys['r']:
                self.new_game()
            return

        # steering
        for d, keys in KEYMAP.items():
            if any(held_keys[k] for k in keys):
                self.pending = d
                break

        # step timer
        self.timer += time.dt
        if self.timer >= self.speed:
            self.timer = 0.0
            self.step()


if __name__ == '__main__':
    SnakeGame().run()
