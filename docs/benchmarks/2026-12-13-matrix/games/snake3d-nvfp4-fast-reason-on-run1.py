from ursina import *
from math import sin
import random

GRID = 20
BASE_STEP = 0.16
MIN_STEP = 0.055
STEP_DECREASE = 0.004


def world_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -19)
camera.rotation = (52, 0, 0)

# ---------- Board ----------
Entity(model='plane', scale=GRID, y=0, color=color.rgb(46, 110, 54))
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube',
                   position=(x - GRID / 2 + 0.5, 0.01, z - GRID / 2 + 0.5),
                   scale=(1, 0.02, 1),
                   color=color.rgb(58, 130, 66))

wall = color.rgb(120, 85, 50)
wh = 0.75
Entity(model='cube', position=(0, wh, -GRID / 2 - 0.5), scale=(GRID + 2, 2 * wh, 1), color=wall)
Entity(model='cube', position=(0, wh,  GRID / 2 + 0.5), scale=(GRID + 2, 2 * wh, 1), color=wall)
Entity(model='cube', position=(-GRID / 2 - 0.5, wh, 0), scale=(1, 2 * wh, GRID + 2), color=wall)
Entity(model='cube', position=( GRID / 2 + 0.5, wh, 0), scale=(1, 2 * wh, GRID + 2), color=wall)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.82, 0.44), scale=2, color=color.white)
Text(text='Arrow keys / WASD to steer', position=(0, -0.45), origin=(0, 0),
     scale=1.2, color=color.gray)
game_over_text = Text(text='', origin=(0, 0), y=0, scale=3,
                      color=color.red, visible=False)


# ---------- Game ----------
class Game(Entity):
    def __init__(self):
        super().__init__(update=self.update)
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.snake = []
        self.segments = []
        self.game_over = False
        self.food_cell = None
        self.reset()

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.step_time = BASE_STEP
        self.timer = 0.0
        self.game_over = False
        game_over_text.visible = False
        score_text.text = 'Score: 0'
        for i, c in enumerate(self.snake):
            if i == 0:
                e = Entity(model='cube', scale=1.0, color=color.green)
            else:
                e = Entity(model='cube', scale=0.85, color=color.rgb(0, 140, 60))
            e.position = world_pos(c)
            self.segments.append(e)
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        self.food.position = world_pos(self.food_cell)

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.visible = True

    def step(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game()

        ate = (nx, nz) == self.food_cell
        occupied = set(self.snake)
        if not ate:
            occupied.discard(self.snake[-1])  # tail moves away this tick

        # self collision
        if (nx, nz) in occupied:
            return self.end_game()

        self.snake.insert(0, (nx, nz))
        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.step_time = max(MIN_STEP, self.step_time - STEP_DECREASE)
            e = Entity(model='cube', scale=0.85, color=color.rgb(0, 140, 60))
            e.position = world_pos(self.snake[-1])
            self.segments.append(e)
            self.spawn_food()
        else:
            self.snake.pop()

        for i, e in enumerate(self.segments):
            e.position = world_pos(self.snake[i])

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        keys = [('w', (0, 1)), ('up', (0, 1)),
                ('s', (0, -1)), ('down', (0, -1)),
                ('a', (-1, 0)), ('left', (-1, 0)),
                ('d', (1, 0)), ('right', (1, 0))]
        for key, d in keys:
            if held_keys[key]:
                if d != self.direction and (d[0] + self.direction[0] != 0
                                            or d[1] + self.direction[1] != 0):
                    self.pending = d
                break

        # food animation
        self.food.rotation_y += 90 * time.dt
        self.food.y = 0.5 + 0.15 * abs(sin(time.real_time * 4))

        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()


game = Game()
app.run()
