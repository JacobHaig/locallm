from ursina import *
from random import choice

GRID = 20
CELL = 1.0
START_SPEED = 0.22      # seconds per step
MIN_SPEED = 0.07        # fastest allowed step
SPEED_UP = 0.006        # seconds shaved per food

KEYMAP = {
    'up arrow':    (0, 1),
    'w':           (0, 1),
    'down arrow':  (0, -1),
    's':           (0, -1),
    'left arrow':  (-1, 0),
    'a':           (-1, 0),
    'right arrow': (1, 0),
    'd':           (1, 0),
}


def cell(x, y, z=0.5):
    """Convert grid coords to world coords (board centred on the origin)."""
    return Vec3((x - GRID / 2 + 0.5) * CELL, z, (y - GRID / 2 + 0.5) * CELL)


def lerp3(a, b, t):
    return Vec3(a.x + (b.x - a.x) * t,
                a.y + (b.y - a.y) * t,
                a.z + (b.z - a.z) * t)


class SnakeGame(Entity):

    def __init__(self):
        super().__init__()
        self.timer = 0.0
        self.alive = True
        self.score = 0
        self.interval = START_SPEED
        self.direction = Vec2(1, 0)
        self.pending = Vec2(1, 0)
        self.segments = []
        self.snake = []
        self.prev_pos = []
        self.target_pos = []
        self.food_base_y = 0.6

        self.build_board()
        self.build_ui()

        self.food = Entity(model='cube', scale=0.72, color=color.Color(255, 170, 45))

        self.bind('r', self.restart)
        for key in KEYMAP:
            self.bind(key, self.on_key)

        self.reset()

    # ---------------------------------------------------------------- setup
    def build_board(self):
        dark = color.Color(28, 68, 34)
        light = color.Color(38, 88, 44)
        for x in range(GRID):
            for y in range(GRID):
                Entity(model='cube',
                       scale=(CELL, 0.08, CELL),
                       position=cell(x, y, 0.0),
                       color=dark if (x + y) % 2 else light,
                       origin_y=-0.5)

        wall = color.Color(125, 128, 140)
        for x in range(-1, GRID + 1):
            for y in (-1, GRID):
                Entity(model='cube',
                       scale=(CELL, 0.7, CELL),
                       position=cell(x, y, 0.0),
                       color=wall, origin_y=-0.5)
        for y in range(GRID):
            for x in (-1, GRID):
                Entity(model='cube',
                       scale=(CELL, 0.7, CELL),
                       position=cell(x, y, 0.0),
                       color=wall, origin_y=-0.5)

    def build_ui(self):
        self.ui_title = Text(text='3 D   S N A K E', parent=camera.ui,
                             position=(0, 0.44), scale=1.7,
                             color=color.Color(120, 255, 130), anchor_x='center')
        self.ui_score = Text(parent=camera.ui, position=(-0.88, 0.41),
                             scale=1.3, color=color.white)
        self.ui_speed = Text(parent=camera.ui, position=(0.88, 0.41),
                             scale=1.1, color=color.Color(220, 220, 150),
                             anchor_x='right')
        self.ui_help = Text(text='Arrows / WASD - steer          R - restart',
                            parent=camera.ui, position=(0, -0.45), scale=1.0,
                            color=color.gray, anchor_x='center')
        self.ui_message = Text(parent=camera.ui, position=(0, 0.02), scale=2.4,
                               color=color.Color(255, 90, 90),
                               anchor_x='center', enabled=False)

    # -------------------------------------------------------------- control
    def on_key(self, key):
        if not self.alive:
            return
        d = KEYMAP.get(key)
        if d is None:
            return
        new = Vec2(*d)
        if new == -self.direction:      # never reverse into yourself
            return
        self.pending = new

    def restart(self, key=None):
        self.reset()

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []
        self.snake = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]

        for i, (x, y) in enumerate(self.snake):
            seg = Entity(model='cube',
                         scale=0.92,
                         position=cell(x, y, 0.5),
                         color=color.Color(90, 255, 110) if i == 0 else color.Color(40, 200, 80))
            self.segments.append(seg)

        self.direction = Vec2(1, 0)
        self.pending = Vec2(1, 0)
        self.score = 0
        self.interval = START_SPEED
        self.alive = True
        self.timer = 0.0

        self.target_pos = [cell(x, y, 0.5) for x, y in self.snake]
        self.prev_pos = [p.copy() for p in self.target_pos]

        self.ui_message.enabled = False
        self.spawn_food()
        self.update_ui()

    # ----------------------------------------------------------------- food
    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]
        if not free:
            self.food.enabled = False
            self.game_over('YOU FILLED THE WHOLE BOARD!')
            return
        self.food_cell = choice(free)
        self.food.enabled = True
        p = cell(self.food_cell[0], self.food_cell[1], self.food_base_y)
        self.food.position = p

    # ------------------------------------------------------------------ ui
    def update_ui(self):
        self.ui_score.text = f'Score: {self.score}    Length: {len(self.snake)}'
        self.ui_speed.text = f'Speed: {1.0 / self.interval:.1f} steps/s'

    def game_over(self, reason):
        if not self.alive:
            return
        self.alive = False
        self.ui_message.text = reason + '\nPress R to play again'
        self.ui_message.enabled = True

    # ----------------------------------------------------------------- step
    def step(self):
        self.direction = self.pending

        hx, hy = self.snake[0]
        nx = hx + int(self.direction.x)
        ny = hy + int(self.direction.y)

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.game_over('YOU CRASHED INTO A WALL!')
            return

        eating = (nx, ny) == self.food_cell
        body = self.snake if eating else self.snake[:-1]

        # self collision
        if (nx, ny) in body:
            self.game_over('YOU BIT YOURSELF!')
            return

        self.prev_pos = [e.position.copy() for e in self.segments]

        self.snake.insert(0, (nx, ny))

        if eating:
            self.score += 1
            self.interval = max(MIN_SPEED, self.interval - SPEED_UP)
            new_seg = Entity(model='cube', scale=0.92,
                             position=cell(nx, ny, 0.5),
                             color=color.Color(40, 200, 80))
            self.segments.append(new_seg)
            self.spawn_food()
            if not self.alive:
                return
        else:
            tail = self.segments.pop()
            destroy(tail)

        self.target_pos = [cell(x, y, 0.5) for x, y in self.snake]

        # pad the previous positions for the newly grown segment
        while len(self.prev_pos) < len(self.target_pos):
            self.prev_pos.append(self.target_pos[-1].copy())

        self.update_ui()

    # --------------------------------------------------------------- update
    def update(self):
        dt = time.dt

        # food bobbing / spinning
        if self.food.enabled:
            self.food.rotation_y += dt * 140
            self.food.position.y = self.food_base_y + sin(time.time() * 4.0) * 0.14

        if self.alive:
            self.timer += dt
            if self.timer >= self.interval:
                self.timer = 0.0
                self.step()
                if not self.alive:
                    return

            t = clamp(self.timer / self.interval, 0.0, 1.0)
            for seg, old, new in zip(self.segments, self.prev_pos, self.target_pos):
                seg.position = lerp3(old, new, t)


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.color = color.Color(14, 17, 24)

    camera.position = (0, 22, -22)
    camera.rotation = (45, 0, 0)
    camera.fov = 60

    scene.ambient_light = Color(0.35, 0.35, 0.4)
    DirectionalLight(direction=Vec3(0.35, -1, 0.45),
                     color=color.Color(255, 248, 225))

    Entity(model='plane', scale=90, position=(0, -0.12, 0),
           color=color.Color(22, 26, 34))

    SnakeGame()

    app.run()


if __name__ == '__main__':
    main()
