from ursina import *
from random import randint

# ----------------------------------------------------------------------------
#  3D SNAKE  --  single file, needs:  pip install ursina
# ----------------------------------------------------------------------------

GRID        = 20          # 20 x 20 cells
TICK_START  = 0.22        # seconds per step at score 0
TICK_MIN    = 0.065       # fastest allowed step
TICK_STEP   = 0.006       # how much faster each apple makes the snake

CENTER      = Vec3(GRID / 2, 0, GRID / 2)
UP          = (0, -1)     # away from the camera
DOWN        = (0,  1)
LEFT        = (-1, 0)
RIGHT       = (1,  0)


def cw(cx, cz):
    """grid cell -> world position (cell centre, half a cube above the floor)"""
    return Vec3(cx + 0.5, 0.5, cz + 0.5)


class SnakeGame:

    def __init__(self):
        self.best = 0
        self.build_world()
        self.reset()

    # ---------------------------------------------------------------- world
    def build_world(self):
        self.root = Entity(name='board_root', parent=scene)

        # floor
        Entity(model='plane', scale=(GRID, 1, GRID), position=CENTER,
               color=color.rgb(44, 51, 64), parent=self.root)

        # grid lines
        line = color.rgb(78, 92, 110)
        for i in range(GRID + 1):
            Entity(model='cube', scale=(0.045, 0.02, GRID),
                   position=(i, 0.012, GRID / 2), color=line, parent=self.root)
            Entity(model='cube', scale=(GRID, 0.02, 0.045),
                   position=(GRID / 2, 0.012, i), color=line, parent=self.root)

        # walls (kept low so they never hide the board)
        wall = color.rgb(120, 138, 170)
        Entity(model='cube', scale=(GRID + 1, 0.45, 0.5),
               position=(GRID / 2, 0.22, -0.25), color=wall, parent=self.root)
        Entity(model='cube', scale=(GRID + 1, 0.45, 0.5),
               position=(GRID / 2, 0.22, GRID + 0.25), color=wall, parent=self.root)
        Entity(model='cube', scale=(0.5, 0.45, GRID + 1),
               position=(-0.25, 0.22, GRID / 2), color=wall, parent=self.root)
        Entity(model='cube', scale=(0.5, 0.45, GRID + 1),
               position=(GRID + 0.25, 0.22, GRID / 2), color=wall, parent=self.root)

        # food
        self.food = Entity(model='cube', scale=0.75,
                           color=color.rgb(240, 70, 70), parent=self.root)
        self.food_cell = (0, 0)

        # snake head + eyes
        self.head = Entity(model='cube', scale=1.0, color=color.lime, parent=self.root)
        self.eyes = [Entity(model='cube', scale=0.18, color=color.black, parent=self.head)
                     for _ in range(2)]
        self.body = []

        # ui
        self.score_text = Text(text='', position=(-0.88, 0.45), origin=(0, 0),
                               scale=1.8, parent=camera.ui, color=color.white)
        self.info_text  = Text(text='', position=(-0.88, 0.37), origin=(0, 0),
                               scale=1.1, parent=camera.ui, color=color.azure)
        self.center_text = Text(text='', position=(0, 0.08), scale=2.6,
                                parent=camera.ui, color=color.orange)
        self.sub_text    = Text(text='', position=(0, -0.06), scale=1.3,
                                parent=camera.ui, color=color.white)
        self.help_text   = Text(text='Arrows / WASD  steer     R  restart     ESC  quit',
                                position=(0, -0.46), scale=1.1, parent=camera.ui,
                                color=color.gray)

    # ----------------------------------------------------------------- reset
    def reset(self):
        for e in self.body:
            destroy(e)
        self.body = []
        self.snake = [(10, 10), (9, 10), (8, 10)]      # head first
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.tick = TICK_START
        self.timer = 0.0
        self.grow = 0
        self.alive = True
        self.reason = ''
        self.head.color = color.lime
        self.spawn_food()
        self.sync()
        self.update_ui()

    # ------------------------------------------------------------ food / body
    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in taken]
        if not free:
            self.finish('You filled the whole board!')
            return
        self.food_cell = free[randint(0, len(free) - 1)]
        self.food.position = cw(*self.food_cell)

    def sync(self):
        """keep the 3d entities in step with the logical snake"""
        hx, hz = self.snake[0]
        self.head.position = cw(hx, hz)

        dx, dz = self.direction
        for i, eye in enumerate(self.eyes):
            s = 1 if i == 0 else -1
            eye.position = Vec3(dx * 0.52 - dz * 0.25 * s,
                                0.28,
                                dz * 0.52 + dx * 0.25 * s)

        needed = len(self.snake) - 1
        while len(self.body) < needed:
            e = Entity(model='cube', scale=0.82, color=color.green, parent=self.root)
            e.position = cw(*self.snake[-1])
            self.body.append(e)
        while len(self.body) > needed:
            destroy(self.body.pop())

        n = max(1, len(self.body))
        for i, e in enumerate(self.body):
            e.position = cw(*self.snake[i + 1])
            t = i / n
            e.color = color.rgb(int(60 - 35 * t), int(200 - 110 * t), int(90 - 45 * t))

    # ----------------------------------------------------------------- input
    def steer(self):
        if not self.alive:
            return
        k = held_keys
        new = None
        if k['up arrow'] or k['w']:
            new = UP
        elif k['down arrow'] or k['s']:
            new = DOWN
        elif k['left arrow'] or k['a']:
            new = LEFT
        elif k['right arrow'] or k['d']:
            new = RIGHT
        if new is not None and new != (-self.direction[0], -self.direction[1]):
            self.next_direction = new

    # ------------------------------------------------------------------ step
    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.finish('You crashed into a wall.')
            return

        cells_to_check = self.snake if self.grow > 0 else self.snake[:-1]
        if (nx, nz) in cells_to_check:
            self.finish('You bit yourself.')
            return

        self.snake.insert(0, (nx, nz))

        if (nx, nz) == self.food_cell:
            self.score += 1
            self.tick = max(TICK_MIN, TICK_START - self.score * TICK_STEP)
            self.grow += 1
            self.spawn_food()

        if self.grow > 0:
            self.grow -= 1
        else:
            self.snake.pop()

        self.sync()

    def finish(self, reason):
        if not self.alive:
            return
        self.alive = False
        self.reason = reason
        self.best = max(self.best, self.score)
        self.head.color = color.rgb(200, 60, 60)
        self.update_ui()

    # -------------------------------------------------------------------- ui
    def update_ui(self):
        self.score_text.text = 'Score: {}'.format(self.score)
        self.info_text.text = 'Best: {}    Speed x{:.1f}'.format(
            self.best, TICK_START / self.tick)
        if self.alive:
            self.center_text.text = ''
            self.sub_text.text = ''
        else:
            self.center_text.text = 'GAME OVER'
            self.sub_text.text = '{}   ->   press  R  to play again'.format(self.reason)

    # ---------------------------------------------------------------- update
    def update(self):
        dt = time.dt
        if self.alive:
            self.steer()
            self.timer += dt
            while self.timer >= self.tick:
                self.timer -= self.tick
                self.step()
                if not self.alive:
                    break
            self.food.rotation_y += 120 * dt
            self.food.rotation_x += 60 * dt
            s = 0.72 + 0.09 * sin(time.real_time * 6.0)
            self.food.scale = Vec3(s, s, s)
        self.update_ui()


# ------------------------------------------------------------------ bootstrap
def setup_camera():
    camera.fov = 60
    camera.position = (GRID / 2, 22, GRID / 2 + 18)
    dummy = Entity(position=CENTER, parent=scene, visible=False)
    try:
        camera.look_at(CENTER)
    except Exception:
        try:
            camera.look_at(dummy)
        except Exception:
            camera.rotation_x = -50


def main():
    app = Ursina(title='3D Snake', fullscreen=False)
    window.size = (1280, 720)
    window.fps_counter.enabled = False
    if window.exit_button is not None:
        window.exit_button.visible = False
    try:
        scene.background_color = color.rgb(16, 18, 26)
    except Exception:
        pass

    setup_camera()

    global game
    game = SnakeGame()

    def update():
        game.update()

    def input(key):
        if key == 'r':
            game.reset()
        elif key in ('escape', 'q'):
            application.quit()

    app.run()


if __name__ == '__main__':
    main()
