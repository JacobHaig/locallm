"""
3D Snake - a complete, playable game built with the Ursina engine.

    pip install ursina
    python snake3d.py

Controls:
    Arrow keys / WASD .... steer the snake
    R .................... restart after a crash
    ESC .................. quit
"""

from ursina import *
import random

# ---------------------------------------------------------------- settings --
GRID_SIZE = 20                     # 20 x 20 board
HALF = GRID_SIZE / 2.0

BASE_STEP = 0.28                   # seconds per move at score 0
MIN_STEP = 0.085                   # fastest allowed move
SPEEDUP_PER_FOOD = 0.007           # seconds removed from a step per food

BG_COLOR = color(12, 14, 24)
BODY_LIGHT = color(0.15, 0.85, 0.30)
BODY_DARK = color(0.02, 0.45, 0.15)
FOOD_COLOR = color(0.95, 0.15, 0.20)
WALL_COLOR = color(0.45, 0.46, 0.55)


# --------------------------------------------------------------- utilities --
def cell_to_world(cell, y=0.5):
    """Convert a grid cell (gx, gz) into world coordinates (board is centered)."""
    gx, gz = cell
    return Vec3(gx - HALF + 0.5, y, gz - HALF + 0.5)


def build_board_mesh():
    """One merged mesh holding the whole checkerboard floor (fast, single draw)."""
    vertices, triangles, normals, uvs, colors = [], [], [], [], []
    for gx in range(GRID_SIZE):
        for gz in range(GRID_SIZE):
            x0, x1 = gx - HALF, gx - HALF + 1.0
            z0, z1 = gz - HALF, gz - HALF + 1.0
            i = len(vertices)
            vertices += [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
            normals += [(0, 1, 0)] * 4
            uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
            shade = color(0.13) if (gx + gz) % 2 == 0 else color(0.21)
            colors += [shade, shade, shade, shade]
            triangles += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    return Mesh(vertices=vertices, triangles=triangles,
                normals=normals, uvs=uvs, colors=colors)


# ------------------------------------------------------------------ game ---
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_environment()
        self.r_held = False
        self.restart()

    # ------------------------------------------------------- scene dressing --
    def build_environment(self):
        Entity(model='plane', scale=GRID_SIZE, y=-0.02, color=color(0.08))
        Entity(model=build_board_mesh(), y=0.01)

        t, h = 0.5, 0.9
        walls = [
            ((0, h / 2, -HALF - t / 2), (GRID_SIZE + 2 * t, h, t)),
            ((0, h / 2, HALF + t / 2), (GRID_SIZE + 2 * t, h, t)),
            ((-HALF - t / 2, h / 2, 0), (t, h, GRID_SIZE + 2 * t)),
            ((HALF + t / 2, h / 2, 0), (t, h, GRID_SIZE + 2 * t)),
        ]
        for pos, scale in walls:
            Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR,
                   texture=None, origin_y=0)

        self.food = Entity(model='cube', scale=0.62, color=FOOD_COLOR)

        self.score_text = Text(text='Score: 0', position=(-0.87, 0.44),
                               scale=1.5, color=color.white, parent=camera.ui)
        self.speed_text = Text(text='Speed: 1.0x', position=(0.55, 0.44),
                               scale=1.2, color=color.gray, parent=camera.ui)
        self.status_text = Text(text='', position=(0, -0.44), origin=(0, 0),
                                scale=1.25, color=color.orange, parent=camera.ui)

    # ------------------------------------------------------------- lifecycle --
    def restart(self):
        for segment in getattr(self, 'segments', []):
            if segment is not None:
                destroy(segment)
        self.segments = []
        self.snake = []

        start = (GRID_SIZE // 2, GRID_SIZE // 2)
        self.snake = [start, (start[0], start[1] - 1), (start[0], start[1] - 2)]
        self.direction = (0, 1)            # heading "up" on screen (+z)
        self.pending_direction = (0, 1)
        self.score = 0
        self.alive = True
        self.step_timer = 0.0
        self.food_pos = None
        self.r_held = False

        self.spawn_food()
        self.sync_segments()
        self.score_text.text = 'Score: 0'
        self.speed_text.text = 'Speed: 1.0x'
        self.status_text.text = ''

    def step_interval(self):
        return max(MIN_STEP, BASE_STEP - self.score * SPEEDUP_PER_FOOD)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(gx, gz) for gx in range(GRID_SIZE) for gz in range(GRID_SIZE)
                if (gx, gz) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_to_world(self.food_pos, y=0.45)

    def sync_segments(self):
        """Create / destroy cube entities so they match the snake's length."""
        while len(self.segments) < len(self.snake):
            self.segments.append(Entity(model='cube', scale=(0.88, 0.88, 0.88)))
        while len(self.segments) > len(self.snake):
            destroy(self.segments.pop())

        n = max(1, len(self.snake))
        for i, (segment, cell) in enumerate(zip(self.segments, self.snake)):
            segment.position = cell_to_world(cell, y=0.55 if i == 0 else 0.5)
            if self.alive:
                t = 0.0 if n == 1 else i / (n - 1)
                segment.color = color.lerp(BODY_LIGHT, BODY_DARK, t)
                segment.scale = (0.95, 0.95, 0.95) if i == 0 else (0.86, 0.86, 0.86)
            else:
                segment.color = color.lerp(color.red, color(0.35, 0.0, 0.0), t)

    # --------------------------------------------------------------- rules ---
    def set_direction(self, dx, dz):
        # a 180 degree turn is not allowed
        if (dx, dz) == (-self.direction[0], -self.direction[1]):
            return
        self.pending_direction = (dx, dz)

    def move(self):
        self.direction = self.pending_direction
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.game_over('You hit the wall!')
            return

        eating = (nx, nz) == self.food_pos
        body = self.snake if eating else self.snake[:-1]   # tail moves away
        if (nx, nz) in body:
            self.game_over('You bit yourself!')
            return

        self.snake.insert(0, (nx, nz))

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed_text.text = f'Speed: {BASE_STEP / self.step_interval():.1f}x'
            self.spawn_food()

        self.sync_segments()

    def game_over(self, reason):
        self.alive = False
        self.status_text.text = f'GAME OVER - {reason}   Press R to restart'
        self.sync_segments()

    def win(self):
        self.alive = False
        self.status_text.text = 'YOU FILLED THE BOARD - YOU WIN!   Press R to play again'

    # ----------------------------------------------------------- main loop ---
    def update(self):
        if held_keys['escape']:
            application.quit()

        r_pressed = bool(held_keys['r'])
        if not self.alive:
            if r_pressed and not self.r_held:
                self.restart()
            self.r_held = r_pressed
            self.food.rotation_y += time.dt * 120
            return

        if held_keys['up arrow'] or held_keys['w']:
            self.set_direction(0, 1)
        if held_keys['down arrow'] or held_keys['s']:
            self.set_direction(0, -1)
        if held_keys['left arrow'] or held_keys['a']:
            self.set_direction(-1, 0)
        if held_keys['right arrow'] or held_keys['d']:
            self.set_direction(1, 0)

        # food animation
        self.food.rotation_y += time.dt * 140
        self.food.rotation_x = sin(time.time() * 3.0) * 25
        self.food.y = 0.45 + sin(time.time() * 4.0) * 0.08

        # step-by-step movement with gradually increasing speed
        self.step_timer += time.dt
        if self.step_timer >= self.step_interval():
            self.step_timer = 0.0
            self.move()


# ------------------------------------------------------------------- main ---
def main():
    app = Ursina()
    window.title = '3D Snake'
    window.color = BG_COLOR
    window.exit_button.visible = False

    camera.position = (0, 21, -24)
    camera.look_at(Vec3(0, 0, 1))

    DirectionalLight(direction=Vec3(0.35, -1, 0.45), color=color.white)
    AmbientLight(color=color(0.35, 0.35, 0.4))

    SnakeGame()

    app.run()


if __name__ == '__main__':
    main()
