# 3D Snake — single file, requires:  pip install ursina
from ursina import *
import time as pytime

GRID = 20                       # board is GRID x GRID cells
OFF = (GRID - 1) / 2.0          # world offset so the board is centred on (0,0,0)
SEG = 0.9                       # size of one snake segment
START_DELAY = 0.22              # seconds per step at the beginning
MIN_DELAY = 0.06                # fastest step
SPEED_UP = 0.008                # delay removed per food eaten


def cell_to_world(gx, gz):
    """grid cell -> world position (y = 0.5 so segments sit on the ground)"""
    return Vec3(gx - OFF, 0.5, gz - OFF)


def build_board():
    zc = OFF + 0.95
    Entity(model='cube', scale=(20, 1, 20), position=(0, -0.55, 0),
           color=color.hex('#1b2631'))
    Entity(model='cube', scale=(20, 0.06, 20), position=(0, -0.02, 0),
           color=color.hex('#2c3e50'))
    Entity(model='cube', scale=(21.8, 0.7, 0.3), position=(0, 0.30, -zc),
           color=color.hex('#7f8c8d'))
    Entity(model='cube', scale=(21.8, 0.7, 0.3), position=(0, 0.30, zc),
           color=color.hex('#7f8c8d'))
    Entity(model='cube', scale=(0.3, 0.7, 21.8), position=(-zc, 0.30, 0),
           color=color.hex('#7f8c8d'))
    Entity(model='cube', scale=(0.3, 0.7, 21.8), position=(zc, 0.30, 0),
           color=color.hex('#7f8c8d'))


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        build_board()

        self.score_text = Text(text='', parent=camera.ui, position=(-0.87, 0.45),
                               scale=1.4, color=color.white)
        self.info_text = Text(text='', parent=camera.ui, position=(-0.87, -0.44),
                              scale=1.0, color=color.gray)
        self.over_text = Text(text='', parent=camera.ui, origin=(0, 0), scale=2.2,
                              color=color.orange, enabled=False)

        camera.position = (0, 17, 17)
        camera.look_at(Vec3(0, 0, 0))

        self.direction = Vec3(0, 0, -1)     # head starts moving "up" on screen
        self.queued = None
        self.reset()

    # ---------------------------------------------------------------- setup
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []

        self.cells = [(GRID // 2, GRID // 2), (GRID // 2, GRID // 2 - 1)]
        for i in range(len(self.cells)):
            col = color.lime if i == 0 else color.green
            self.segments.append(Entity(model='cube', scale=SEG, color=col,
                                        position=cell_to_world(*self.cells[i])))

        self.direction = Vec3(0, 0, -1)
        self.queued = None
        self.alive = True
        self.score = 0
        self.food_eaten = 0
        self.accum = 0.0
        self.delay = START_DELAY
        self.spawn_food()
        self.update_score()
        self.over_text.enabled = False

    # ----------------------------------------------------------------- food
    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.game_over('YOU WIN!  Board full.')
            return
        self.food_cell = random.choice(free)
        if not self.food:
            self.food = Entity(model='cube', scale=SEG, color=color.red)
        self.food.position = cell_to_world(*self.food_cell)

    # ----------------------------------------------------------------- input
    def set_direction(self, d):
        if d == -self.direction:       # no 180 degree turns
            return
        self.queued = d

    def input(self, key):
        if not self.alive:
            if key == 'r':
                self.reset()
            return
        if key in ('up arrow', 'w'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('down arrow', 's'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('left arrow', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right arrow', 'd'):
            self.set_direction(Vec3(1, 0, 0))

    # ----------------------------------------------------------------- loop
    def update(self):
        if not self.alive:
            return
        self.accum += time.dt()
        while self.accum >= self.delay and self.alive:
            self.accum -= self.delay
            self.step()
        if self.food:
            self.food.rotation_y += 90 * time.dt()

    def step(self):
        if self.queued is not None:
            self.direction = self.queued
            self.queued = None

        hx, hz = self.cells[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        if not (0 <= nx < GRID and 0 <= nz < GRID):     # wall
            self.game_over('CRASHED INTO A WALL!')
            return

        eating = (nx, nz) == self.food_cell
        if not eating and (nx, nz) in self.cells[1:]:  # self (tail cell moves away)
            self.game_over('BIT YOURSELF!')
            return

        self.cells.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.food_eaten += 1
            self.delay = max(MIN_DELAY, START_DELAY - SPEED_UP * self.food_eaten)
            self.segments.append(Entity(model='cube', scale=SEG, color=color.green,
                                        position=cell_to_world(nx, nz)))
            self.update_score()
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())

        for i, cell in enumerate(self.cells):
            self.segments[i].position = cell_to_world(*cell)

    # ------------------------------------------------------------------ end
    def update_score(self):
        self.score_text.text = f'SCORE: {self.score}'
        self.info_text.text = 'Arrows / WASD to move   -   R to restart'

    def game_over(self, reason):
        self.alive = False
        self.over_text.text = reason + '\nPress R to restart'
        self.over_text.enabled = True


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False
    Scene()
    ambient_light(Color(0.45, 0.45, 0.45))
    sun = DirectionalLight()
    sun.rotation = (50, -30, 0)
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
