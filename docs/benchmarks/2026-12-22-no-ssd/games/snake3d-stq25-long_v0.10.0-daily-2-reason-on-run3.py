from ursina import *
from random import choice

GRID = 20          # 20x20 cells
BASE_SPEED = 4.5   # steps per second
MAX_SPEED = 13.0   # speed cap

# direction -> list of grid keys that trigger it
DIRECTIONS = {
    'up':    [(0, 1),  ('w', 'up')],
    'down':  [(0, -1), ('s', 'down')],
    'left':  [(-1, 0), ('a', 'left')],
    'right': [(1, 0),  ('d', 'right')],
}

DIR_TEXT = {'up': '^', 'down': 'v', 'left': '<', 'right': '>'}
OPPOSITE = {(0, 1): (0, -1), (0, -1): (0, 1), (-1, 0): (1, 0), (1, 0): (-1, 0)}


def cell_to_world(x, z):
    """Grid cell (x, z) -> world position (board is centred on the origin)."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame(Entity):
    """Step-by-step snake on a GRID x GRID board, drawn in 3D."""

    def __init__(self):
        super().__init__()

        self.score_text = Text(text='', position=(-0.87, 0.46), scale=1.5)
        self.hint_text = Text(text='', position=(-0.87, -0.46), scale=1.2, color=color.gray)
        self.center_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.6, enabled=False)

        self._build_board()
        self._setup_camera()
        self.reset()

    # ------------------------------------------------------------------ board
    def _build_board(self):
        Entity(model='plane', scale=(GRID, GRID, 1), position=(0, 0, 0), color=color.hex('#2b3a55'))

        for gx in range(1, GRID):                     # grid lines
            c = -GRID / 2 + gx
            Entity(model='cube', scale=(0.04, 0.02, GRID), position=(c, 0.011, 0), color=color.dark_gray)
            Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.011, c), color=color.dark_gray)

        w, h = 0.5, 0.8                              # border walls
        Entity(model='cube', scale=(GRID + 2 * w, h, w), position=(0, h / 2, -(GRID / 2 + w / 2)), color=color.maroon)
        Entity(model='cube', scale=(GRID + 2 * w, h, w), position=(0, h / 2, (GRID / 2 + w / 2)), color=color.maroon)
        Entity(model='cube', scale=(w, h, GRID), position=(-(GRID / 2 + w / 2), h / 2, 0), color=color.maroon)
        Entity(model='cube', scale=(w, h, GRID), position=((GRID / 2 + w / 2), h / 2, 0), color=color.maroon)

    def _setup_camera(self):
        cam = camera
        cam.position = (0, 24, -21)
        cam.look_at(Vec3(0, 0, 0))
        cam.field_of_view = 50
        window.exit_button.visible = False

    # ------------------------------------------------------------------ state
    def reset(self):
        for e in self.snake_entities + [self.food] if self.snake_entities else []:
            destroy(e)

        start = GRID // 2
        self.dir = (1, 0)
        self.pending_dir = (1, 0)
        self.cells = [(start + i, start) for i in range(3)]   # head first, heading +x
        self.snake_entities = []

        for i, (cx, cz) in enumerate(self.cells):
            e = Entity(model='cube', scale=0.9, position=cell_to_world(cx, cz),
                       color=color.green if i == 0 else color.lime, origin=(0, 0, 0))
            e.collider = Entity(model='cube', scale=0.9, position=cell_to_world(cx, cz))
            e.collider.enabled = False
            self.snake_entities.append(e)

        self.food = Entity(model='cube', scale=0.85, color=color.red)
        self.spawn_food()

        self.score = 0
        self.alive = False        # not started yet -> first key press begins the game
        self.dead = False
        self.acc = 0.0
        self.refresh_text()

    def refresh_text(self):
        self.score_text.text = f'Score: {self.score}    Speed: {self.speed():.1f}'
        if self.dead:
            self.center_text.text = 'GAME OVER\nPress R to restart'
            self.center_text.enabled = True
        elif not self.alive:
            self.center_text.text = '3D SNAKE\nPress an arrow key or WASD to start'
            self.center_text.enabled = True
        else:
            self.center_text.enabled = False

    def speed(self):
        return min(MAX_SPEED, BASE_SPEED + self.score * 0.25)

    def occupied(self):
        cells = set(self.cells)
        if self.food_cell is not None:
            cells.add(self.food_cell)
        return cells

    def spawn_food(self):
        taken = self.occupied()
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
        if not free:                                  # board full -> win
            self.alive = False
            self.dead = False
            self.center_text.text = 'YOU WIN!\nPress R to play again'
            self.center_text.enabled = True
            return
        self.food_cell = choice(free)
        self.food.position = cell_to_world(*self.food_cell)

    # ------------------------------------------------------------------ input
    def input(self, key):
        if self.dead:
            if key == 'r':
                self.reset()
            return

        if key == 'r':
            self.reset()
            return

        for name, (vec, keys) in DIRECTIONS.items():
            if key in keys:
                self.steer(vec, name)
                return

    def steer(self, vec, name):
        if not self.alive:
            self.alive = True
            self.refresh_text()
        self.pending_dir = vec
        self.hint_text.text = f'steering {DIR_TEXT[name]}   (arrows / WASD to steer, R to restart)'

    # ------------------------------------------------------------------ loop
    def update(self):
        if not self.alive:
            return
        self.acc += time.dt
        interval = 1.0 / self.speed()
        steps = 0
        while self.acc >= interval and self.alive and steps < 4:
            self.acc -= interval
            self.step()
            steps += 1

    def step(self):
        self.dir = self.pending_dir
        hx, hz = self.cells[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        # wall
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over()
            return

        eating = (nx, nz) == self.food_cell
        body = self.cells if eating else self.cells[:-1]   # tail cell frees up when not eating
        if (nx, nz) in body:
            self.game_over()
            return

        new_cells = [(nx, nz)] + self.cells
        if eating:
            self.score += 1
            self.spawn_food()
        else:
            new_cells.pop()
        self.cells = new_cells

        if eating:                                          # grow
            e = Entity(model='cube', scale=0.9, position=cell_to_world(*self.cells[0]), color=color.lime)
            e.collider = Entity(model='cube', scale=0.9, position=cell_to_world(*self.cells[0]))
            e.collider.enabled = False
            self.snake_entities.insert(0, e)

        for i, e in enumerate(self.snake_entities):
            e.position = cell_to_world(*self.cells[i])

        self.refresh_text()

    def game_over(self):
        self.alive = False
        self.dead = True
        for e in self.snake_entities:
            e.color = color.dark_gray
        self.refresh_text()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.borderless = False
    DirectionalLight(rotation=(45, -30, 0), color=color.white)
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
