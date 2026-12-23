from ursina import *
from random import choice

GRID = 20
HALF = (GRID - 1) / 2.0

KEY_MAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def pos(cx, cy, y=0.5):
    """Convert grid coordinates to world coordinates (board centered at origin)."""
    return Vec3(cx - HALF, y, cy - HALF)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.restart()

    # ---------- board ----------
    def build_board(self):
        Entity(parent=self, model='cube', color=color.hex('#223344'),
               scale=(GRID + 2, 0.2, GRID + 2), y=-0.1)
        # checker pattern
        for x in range(GRID):
            for y in range(GRID):
                if (x + y) % 2 == 0:
                    Entity(parent=self, model='cube', color=color.hex('#2b4660'),
                           scale=(1, 0.05, 1), position=pos(x, y, 0.03))
        # walls
        for i in range(-1, GRID + 1):
            for cx, cy in [(i, -1), (i, GRID), (-1, i), (GRID, i)]:
                Entity(parent=self, model='cube', color=color.hex('#8899aa'),
                       scale=(1, 0.8, 1), position=pos(cx, cy, 0.35))

    # ---------- game state ----------
    def restart(self):
        self.game_over = False
        self.score = 0
        self.timer = 0.0
        self.direction = (1, 0)
        self.desired = (1, 0)
        self.cells = [(10, 10), (9, 10), (8, 10)]

        # snake meshes
        self.segments = []
        for i, cell in enumerate(self.cells):
            col = color.hex('#33ff66') if i == 0 else color.green
            self.segments.append(Entity(parent=self, model='cube', color=col,
                                        scale=0.9, position=pos(*cell, 0.5)))

        self.score_text = Text(f'Score: 0', position=(-0.85, 0.45), scale=1.6,
                               color=color.white)
        self.game_over_text = Text('GAME OVER\nPress R to restart',
                                   origin=(0, 0), scale=2.5, color=color.red)
        self.game_over_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        self.food_cell = choice(free)
        self.food = Entity(parent=self, model='cube', color=color.hex('#ff3344'),
                           scale=0.7, position=pos(*self.food_cell, 0.6))

    # ---------- logic ----------
    def interval(self):
        return max(0.07, 0.22 - self.score * 0.004)

    def game_over_step(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def step(self):
        d = self.direction
        nd = self.desired
        if nd != (-d[0], -d[1]):
            self.direction = nd
            d = self.direction

        hx, hy = self.cells[0]
        nx, ny = hx + d[0], hy + d[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.game_over_step()
            return

        eats = (nx, ny) == self.food_cell
        body = self.cells if eats else self.cells[:-1]

        # self collision
        if (nx, ny) in body:
            self.game_over_step()
            return

        self.cells = [(nx, ny)] + self.cells
        if eats:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            head = self.segments[0]
            head.color = color.hex('#33ff66')
            self.segments.insert(0, Entity(parent=self, model='cube',
                                           color=color.hex('#aaffcc'),
                                           scale=0.95))
            destroy(self.food)
            self.spawn_food()
        else:
            self.cells.pop()
            tail = self.segments.pop()
            destroy(tail)

        for i, seg in enumerate(self.segments):
            seg.position = pos(*self.cells[i], 0.5)

    # ---------- input / update ----------
    def handle_input(self):
        if self.game_over:
            if held_keys['r']:
                self.restart()
            return

        for key in KEY_MAP:
            if held_keys[key]:
                nd = KEY_MAP[key]
                if nd != (-self.direction[0], -self.direction[1]):
                    self.desired = nd
                break

    def update(self):
        self.handle_input()

        if self.food:
            self.food.scale = 0.65 + sin(time.time() * 6) * 0.08
            self.food.rotation_y += time.dt * 90

        if self.game_over:
            return

        self.timer += time.dt
        if self.timer >= self.interval():
            self.timer = 0.0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    camera.position = (0, 24, 20)
    camera.rotation = (50, 0, 0)

    DirectionalLight(direction=Vec3(0.3, -1, 0.3), shadow=False)
    AmbientLight(color=Color(0.3, 0.3, 0.35))
    Sky(color=color.hex('#0a0f1a'))

    Game()

    app.run()


if __name__ == '__main__':
    main()
