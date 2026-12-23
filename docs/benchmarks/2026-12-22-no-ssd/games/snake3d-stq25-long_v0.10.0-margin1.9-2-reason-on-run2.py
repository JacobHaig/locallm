from ursina import *
import random

GRID = 20
MINC = -GRID // 2
MAXC = GRID // 2 - 1  # inclusive

app = Ursina()
window.title = '3D Snake'

# ---------------- scene ----------------
camera.position = (0, 24, -18)
camera.rotation = (38, 0, 0)

floor = Entity(model='plane', scale=(GRID, 1, GRID),
               position=(0, 0, 0), color=color.dark_gray)

# border walls
wall_color = color.gray
wall_h = 1.0
Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2, MINC - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2, MAXC + 1.5), color=wall_color)
Entity(model='cube', scale=(1, wall_h, GRID), position=(MINC - 0.5, wall_h / 2, 0.5), color=wall_color)
Entity(model='cube', scale=(1, wall_h, GRID), position=(MAXC + 1.5, wall_h / 2, 0.5), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.1, color=color.light_gray)
gameover_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor_center=True)


class SnakeGame:
    def __init__(self):
        self.food = Entity(model='cube', color=color.red, scale=1)
        self.food_pos = (0, 0)
        self.gameover_text = None
        self.reset()

    # ---------- helpers ----------
    @staticmethod
    def cell_pos(c):
        return (c[0] + 0.5, 0.5, c[1] + 0.5)

    def reset(self):
        for s in self.segments:
            destroy(s)
        if self.gameover_text is not None:
            destroy(self.gameover_text)
            self.gameover_text = None

        self.cells = [(-1, 0), (-2, 0), (-3, 0)]  # head first, moving +x
        self.segments = []
        for c in self.cells:
            self.segments.append(Entity(model='cube', scale=1, position=self.cell_pos(c)))
        self.segments[0].color = color.light_green

        self.direction = (1, 0)
        self.pending = (1, 0)
        self.timer = 0.0
        self.interval = 0.25
        self.score = 0
        self.alive = True
        score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(MINC, MAXC + 1)
                for z in range(MINC, MAXC + 1)
                if (x, z) not in self.cells]
        if not free:  # board full - player wins, just restart
            self.game_over()
            return
        self.food_pos = random.choice(free)
        self.food.position = self.cell_pos(self.food_pos)

    def game_over(self):
        self.alive = False
        self.gameover_text = Text(text='GAME OVER  -  press R to restart',
                                  position=(0, 0), scale=2.5,
                                  color=color.red, anchor_center=True)

    # ---------- input ----------
    def steer(self, direction):
        if not self.alive:
            return
        opposite = (-direction[0], -direction[1])
        if self.pending != opposite:
            self.pending = direction

    # ---------- simulation ----------
    def step(self):
        self.direction = self.pending
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if not (MINC <= nx < MAXC + 1 and MINC <= nz < MAXC + 1):
            self.game_over()
            return

        eating = (nx, nz) == self.food_pos

        # self collision (tail cell frees up unless we eat)
        body = self.cells if eating else self.cells[:-1]
        if (nx, nz) in body:
            self.game_over()
            return

        self.cells.insert(0, (nx, nz))

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.07, self.interval - 0.007)  # speed up
            self.segments.insert(0, Entity(model='cube', scale=1, position=self.cell_pos((nx, nz))))
            self.spawn_food()
        else:
            destroy(self.segments.pop())

        for i, (e, c) in enumerate(zip(self.segments, self.cells)):
            e.position = self.cell_pos(c)
        self.segments[0].color = color.light_green

    def update(self):
        if not self.alive:
            return
        self.timer += time.dt
        while self.timer >= self.interval and self.alive:
            self.timer -= self.interval
            self.step()


game = SnakeGame()


def update():
    game.update()


def input(key):
    if key in ('up arrow', 'w'):
        game.steer((0, 1))
    elif key in ('down arrow', 's'):
        game.steer((0, -1))
    elif key in ('left arrow', 'a'):
        game.steer((-1, 0))
    elif key in ('right arrow', 'd'):
        game.steer((1, 0))
    elif key == 'r':
        game.reset()


app.run()
