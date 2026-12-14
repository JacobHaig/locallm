from ursina import *
import random
import sys

GRID_SIZE = 20
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.07
SPEEDUP = 0.004
HALF = (GRID_SIZE - 1) / 2.0


def world_pos(cell):
    return Vec3(cell[0] - HALF, 0.5, cell[1] - HALF)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---- camera: looking down at an angle ----
camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 1))

# ---- board ----
Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE), y=0,
       texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
       color=color.rgb(34, 110, 54))

for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        if (x + y) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(x - HALF, 0.02, y - HALF),
                   color=color.rgb(46, 139, 87))

# ---- walls ----
wall_edge = GRID_SIZE / 2.0
walls = [
    (( wall_edge + 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
    ((-wall_edge - 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
    ((0, 0.5,  wall_edge + 0.5), (GRID_SIZE + 2, 1, 1)),
    ((0, 0.5, -wall_edge - 0.5), (GRID_SIZE + 2, 1, 1)),
]
for pos, sc in walls:
    Entity(model='cube', position=pos, scale=sc, color=color.gray(0.25))

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, background=True)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), position=(0, 0), scale=3,
                      color=color.red, background=True)
game_over_text.enabled = False


class Game:
    def __init__(self):
        self.food = Entity(model='cube', scale=0.8, color=color.red, y=0.5)
        self.segments = []
        self.timer = None
        self.food_cell = None
        self.reset()

    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments = []
        self.cells = []
        self.input_queue = []
        self.direction = (1, 0)
        self.score = 0
        self.interval = BASE_INTERVAL
        self.game_over = False

        score_text.text = 'Score: 0'
        game_over_text.enabled = False

        start = GRID_SIZE // 2
        for i in range(3):
            self.cells.append((start - i, start))
        for i, c in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            sc = 1.0 if i == 0 else 0.9
            seg = Entity(model='cube', scale=sc, position=world_pos(c), color=col)
            self.segments.append(seg)

        self.spawn_food()

        if self.timer:
            destroy(self.timer)
        self.timer = Timer(self.interval, self.step, repeats=True)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in self.cells]
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        self.food.position = world_pos(self.food_cell)

    def end_game(self):
        self.game_over = True
        if self.timer:
            destroy(self.timer)
            self.timer = None
        game_over_text.enabled = True

    def step(self):
        if self.game_over:
            return

        # apply next valid buffered direction
        while self.input_queue:
            d = self.input_queue.pop(0)
            is_reverse = (d[0] == -self.direction[0] and d[1] == -self.direction[1])
            if not is_reverse and d != self.direction:
                self.direction = d
                break

        hx, hy = self.cells[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
            self.end_game()
            return

        eating = (nx, ny) == self.food_cell
        body = self.cells if eating else self.cells[:-1]

        # self collision
        if (nx, ny) in body:
            self.end_game()
            return

        self.cells.insert(0, (nx, ny))

        if eating:
            new_seg = Entity(model='cube', scale=0.9,
                             position=world_pos(self.cells[-1]),
                             color=color.green)
            self.segments.append(new_seg)
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP)
            if self.timer:
                self.timer.interval = self.interval
            self.spawn_food()
        else:
            self.cells.pop()

        for seg, c in zip(self.segments, self.cells):
            seg.position = world_pos(c)


game = Game()


def update():
    # spin food for visibility
    game.food.rotation_y += time.dt * 90
    game.food.scale = 0.8 + 0.1 * abs(sin(time.time * 4))


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    mapping = {
        'w': (0, 1), 'up arrow': (0, 1),
        's': (0, -1), 'down arrow': (0, -1),
        'a': (-1, 0), 'left arrow': (-1, 0),
        'd': (1, 0), 'right arrow': (1, 0),
    }
    if key in mapping:
        d = mapping[key]
        if len(game.input_queue) < 2:
            game.input_queue.append(d)


app.run()
