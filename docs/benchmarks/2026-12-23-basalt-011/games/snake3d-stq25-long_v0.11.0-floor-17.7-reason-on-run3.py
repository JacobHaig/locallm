from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()

window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

def to_world(cx, cz):
    return Vec3((cx - GRID / 2 + 0.5) * CELL, 0.5, (cz - GRID / 2 + 0.5) * CELL)

# ---------- board ----------
floor = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL), color=color.dark_gray, origin_y=0)

for i in range(GRID + 1):
    p = (i - GRID / 2) * CELL
    Entity(model='cube', scale=(0.05, 0.02, GRID * CELL), position=(p, 0.01, 0), color=color.gray.darken(0.5))
    Entity(model='cube', scale=(GRID * CELL, 0.02, 0.05), position=(0, 0.01, p), color=color.gray.darken(0.5))

WT, WH = 0.4, 1.2
wall_color = color.green.darken(0.45)
E = GRID * CELL / 2 + WT / 2
Entity(model='cube', position=(0, WH / 2, -E), scale=(GRID * CELL + 2 * WT, WH, WT), color=wall_color)
Entity(model='cube', position=(0, WH / 2,  E), scale=(GRID * CELL + 2 * WT, WH, WT), color=wall_color)
Entity(model='cube', position=(-E, WH / 2, 0), scale=(WT, WH, GRID * CELL), color=wall_color)
Entity(model='cube', position=( E, WH / 2, 0), scale=(WT, WH, GRID * CELL), color=wall_color)

# ---------- camera ----------
cam = Camera(position=(0, 22, -18), rotation=(50, 0, 0))
window.main_camera = cam

# ---------- UI ----------
score_text = Entity(parent=cam.ui, text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Entity(parent=cam.ui, text='', position=(0, 0), scale=2.0, color=color.red, origin=(0, 0))
game_over_text.visible = False

# ---------- game ----------
class Game:
    def __init__(self):
        self.meshes = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.meshes:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.meshes = []
        self.food = None
        self.snake = [(10, 10), (9, 10), (8, 10)]   # head first
        self.direction = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.alive = True
        self.timer = 0.0
        score_text.text = 'Score: 0'
        game_over_text.visible = False
        for i, (cx, cz) in enumerate(self.snake):
            self.meshes.append(Entity(model='cube', scale=0.9, position=to_world(cx, cz),
                                      color=color.green if i == 0
                                      else color.green.darken(min(0.15 * i, 0.6))))
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        cx, cz = random.choice(free)
        self.food_cell = (cx, cz)
        self.food = Entity(model='cube', scale=0.8, position=to_world(cx, cz), color=color.red)

    def interval(self):
        # speed increases gradually with score
        return max(0.07, 0.25 - self.score * 0.01)

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.6 + sin(time.time() * 5) * 0.15
        if not self.alive:
            return
        self.timer += time.dt
        if self.timer >= self.interval():
            self.timer = 0
            self.step()

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        eating = (nx, nz) == self.food_cell
        body = self.snake if eating else self.snake[:-1]

        # self collision
        if (nx, nz) in body:
            self.game_over()
            return

        self.snake.insert(0, (nx, nz))
        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.meshes) < len(self.snake):
            i = len(self.snake) - 1
            self.meshes.append(Entity(model='cube', scale=0.9, position=to_world(*self.snake[i]),
                                      color=color.green.darken(min(0.15 * i, 0.6))))
        for e, (cx, cz) in zip(self.meshes, self.snake):
            e.position = to_world(cx, cz)

    def game_over(self):
        self.alive = False
        game_over_text.text = f'GAME OVER - Score: {self.score}\nPress R to restart'
        game_over_text.visible = True

    def win(self):
        self.alive = False
        game_over_text.text = 'YOU WIN!'
        game_over_text.visible = True

game = Game()

def input(key):
    dirs = {
        'up arrow': (0, 1), 'w': (0, 1),
        'down arrow': (0, -1), 's': (0, -1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0),
    }
    if key in dirs and game.alive:
        nd = dirs[key]
        cx, cz = game.direction
        if (nd[0] + cx, nd[1] + cz) != (0, 0):   # no reversing
            game.pending_dir = nd
    if key == 'r' and not game.alive:
        game.reset()
    if key == 'escape':
        application.quit()

app.run()
