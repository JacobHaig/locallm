from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.07

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- environment ----------------
floor = Entity(model='cube', color=color.rgb(46, 90, 50),
               scale=(GRID, 0.2, GRID), position=(0, -0.1, 0))

wall_color = color.rgb(90, 70, 50)
wall_h = 0.7
for pos, scale in [((0, wall_h / 2 - 0.1, GRID / 2 + 0.25), (GRID + 1, wall_h, 0.5)),
                   ((0, wall_h / 2 - 0.1, -GRID / 2 - 0.25), (GRID + 1, wall_h, 0.5)),
                   ((GRID / 2 + 0.25, wall_h / 2 - 0.1, 0), (0.5, wall_h, GRID + 1)),
                   ((-GRID / 2 - 0.25, wall_h / 2 - 0.1, 0), (0.5, wall_h, GRID + 1))]:
    Entity(model='cube', color=wall_color, position=pos, scale=scale)

for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', color=color.rgb(38, 78, 42), position=(p, 0.01, 0), scale=(0.03, 0.02, GRID))
    Entity(model='cube', color=color.rgb(38, 78, 42), position=(0, 0.01, p), scale=(GRID, 0.02, 0.03))

camera.position = (0, 19, -15)
camera.rotation_x = 54
DirectionalLight()
AmbientLight(30)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
help_text = Text(text='Arrows / WASD to move   -   R to restart',
                 position=(-0.85, -0.45), scale=1.4, color=color.gray)
gameover_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)

# ---------------- game ----------------
def cell_pos(cell):
    return Vec3(cell.x - (GRID - 1) / 2, 0.4, cell.z - (GRID - 1) / 2)

def segment_color(i, total):
    t = i / max(total - 1, 1)
    return color.lerp(color.lime, color.green * 0.55, t)

class Game:
    def __init__(self):
        self.entities = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.entities:
            if e:
                destroy(e)
        self.entities = []
        cx, cz = GRID // 2, GRID // 2
        self.snake = [Vec3(cx, 0, cz + 1), Vec3(cx, 0, cz), Vec3(cx, 0, cz - 1)]
        self.dir = Vec3(0, 0, 1)
        self.score = 0
        self.timer = 0.0
        self.alive = True
        score_text.text = 'Score: 0'
        gameover_text.text = ''
        for i in range(len(self.snake)):
            self.add_segment(i)
        self.place_food()

    def add_segment(self, i):
        seg = Entity(model='cube', scale=(0.95, 0.8, 0.95),
                     position=cell_pos(self.snake[i]),
                     color=color.lime if i == 0 else color.green)
        self.entities.append(seg)

    def place_food(self):
        if self.food:
            destroy(self.food)
            self.food = None
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if Vec3(x, 0, z) not in self.snake]
        if not free:
            self.game_over()
            return
        self.food_cell = Vec3(*random.choice(free))
        self.food = Entity(model='cube', texture='white_cube', scale=0.8,
                           color=color.red, position=cell_pos(self.food_cell))

    def update_entities(self):
        for i, seg in enumerate(self.snake):
            e = self.entities[i]
            e.position = cell_pos(seg)
            e.color = color.lime if i == 0 else segment_color(i, len(self.snake))

    def game_over(self):
        self.alive = False
        gameover_text.text = f'Game Over!  Score: {self.score}\nPress R to restart'

    def step(self):
        head = self.snake[0]
        nx, nz = head.x + self.dir.x, head.z + self.dir.z
        new_head = Vec3(nx, 0, nz)
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.game_over()
        eating = (new_head == self.food_cell)
        body = self.snake if eating else self.snake[:-1]
        if new_head in body:
            return self.game_over()
        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.add_segment(len(self.snake) - 1)
            self.update_entities()
            self.place_food()
        else:
            self.snake.pop()
            self.update_entities()

game = Game()

# ---------------- input ----------------
def set_dir(d):
    if game.alive and (d + game.dir) != Vec3(0, 0, 0):
        game.dir = d

def input(key):
    if key in ('up arrow', 'w'):
        set_dir(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        set_dir(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        set_dir(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        set_dir(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()

# ---------------- main loop ----------------
def update():
    if game.alive:
        interval = max(MIN_INTERVAL, BASE_INTERVAL - game.score * 0.004)
        game.timer += time.dt
        if game.timer >= interval:
            game.timer = 0.0
            game.step()
    if game.food:
        game.food.rotation_y += 120 * time.dt
        game.food.rotation_x += 60 * time.dt

app.run()
