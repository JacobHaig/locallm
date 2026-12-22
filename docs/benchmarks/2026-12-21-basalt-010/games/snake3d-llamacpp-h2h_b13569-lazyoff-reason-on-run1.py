from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)


def world_pos(cell):
    x, y = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)


# ---------- board ----------
board = Entity(model='plane', scale=GRID, color=color.rgb(35, 65, 40), double_sided=True)

for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.02, 0),
           color=color.rgb(60, 100, 65), double_sided=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, p),
           color=color.rgb(60, 100, 65), double_sided=True)

# ---------- walls ----------
t = 0.6
wc = color.rgb(130, 130, 140)
for pos, sc in [
    ((0, 0.5, -GRID / 2 - t / 2), (GRID + 2 * t, 1, t)),
    ((0, 0.5,  GRID / 2 + t / 2), (GRID + 2 * t, 1, t)),
    ((-GRID / 2 - t / 2, 0.5, 0), (t, 1, GRID)),
    (( GRID / 2 + t / 2, 0.5, 0), (t, 1, GRID)),
]:
    Entity(model='cube', position=pos, scale=sc, color=wc)

# ---------- camera ----------
camera.position = (0, 24, -20)
camera.look_at(Vec3(0, 0, 2))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, parent=camera.ui)
controls_text = Text(text='Arrows / WASD to steer   |   R to restart',
                     position=(-0.85, -0.45), scale=1.0,
                     color=color.rgba(255, 255, 255, 180), parent=camera.ui)
game_over_text = Text(text='', origin=(0, 0), scale=2.2, color=color.red,
                      parent=camera.ui, enabled=False)

food = None


class SnakeGame:
    def __init__(self):
        self.segments = []
        self.reset()

    def reset(self):
        global food
        for e in self.segments:
            destroy(e)
        self.segments = []
        if food:
            destroy(food)
            food = None

        cx, cy = GRID // 2, GRID // 2
        self.body = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.queue = []
        self.score = 0
        self.game_over = False
        self.delay = 0.18
        self.timer = 0.0

        for i, cell in enumerate(self.body):
            col = color.green if i == 0 else color.rgb(0, 160, 60)
            self.segments.append(Entity(model='cube', scale=0.9,
                                        position=world_pos(cell), color=col))

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        global food
        all_cells = [(x, y) for x in range(GRID) for y in range(GRID)]
        free = [c for c in all_cells if c not in self.body]
        if not free:
            self.die('You WIN!')
            return
        self.food_cell = random.choice(free)
        food = Entity(model='cube', scale=0.8, position=world_pos(self.food_cell),
                      color=color.red)

    def on_key(self, key):
        if key == 'r':
            self.reset()
            return
        if self.game_over:
            return
        dirs = {
            'w': (0, 1), 'arrow_up': (0, 1),
            's': (0, -1), 'arrow_down': (0, -1),
            'a': (-1, 0), 'arrow_left': (-1, 0),
            'd': (1, 0), 'arrow_right': (1, 0),
        }
        if key in dirs:
            nd = dirs[key]
            last = self.queue[-1] if self.queue else self.direction
            if nd != (-last[0], -last[1]):
                if not self.queue or nd != self.queue[-1]:
                    self.queue.append(nd)

    def die(self, msg='Game Over!'):
        self.game_over = True
        game_over_text.text = f'{msg}\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True

    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)

        hx, hy = self.body[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.die()
            return

        eating = ((nx, ny) == self.food_cell)

        # self collision (tail cell is safe if not growing)
        if (nx, ny) in self.body:
            if not (not eating and (nx, ny) == self.body[-1]):
                self.die()
                return

        self.body.insert(0, (nx, ny))
        if eating:
            self.score += 1
            self.delay = max(0.07, 0.18 - self.score * 0.004)
            score_text.text = f'Score: {self.score}'
            global food
            if food:
                destroy(food)
                food = None
            self.spawn_food()
        else:
            self.body.pop()

        # grow segment pool if needed
        while len(self.segments) < len(self.body):
            self.segments.append(Entity(model='cube', scale=0.9,
                                        position=world_pos(self.body[-1]),
                                        color=color.rgb(0, 160, 60)))

        for seg, cell in zip(self.segments, self.body):
            seg.position = world_pos(cell)

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()


game = SnakeGame()


def input(key):
    game.on_key(key)


def update():
    game.update()
    if food:
        food.position.y = 0.5 + sin(time.real_time * 4) * 0.15
        food.rotation_y += time.dt * 90


app.run()
