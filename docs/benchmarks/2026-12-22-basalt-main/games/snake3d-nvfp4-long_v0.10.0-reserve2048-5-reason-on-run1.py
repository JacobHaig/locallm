from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2.0


def cell_to_pos(x, z):
    return Vec3(x - HALF, 0.5, z - HALF)


def make_segment(head=False):
    return Entity(
        model='cube',
        scale=(0.95, 0.95, 0.95),
        color=color.lime if head else color.green
    )


app = Ursina()
window.title = '3D Snake'
window.color = Color(25, 25, 40)

editor_camera.enabled = False
camera.position = (0, 22, -16)
camera.look_at(Vec3(0, 0, 0))

# ---- Board ----
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 90, 40))

wall_color = color.rgb(130, 130, 145)
wall_defs = [
    ((0, 0.5, HALF + 0.75), (GRID + 2.5, 1, 1)),
    ((0, 0.5, -HALF - 0.75), (GRID + 2.5, 1, 1)),
    ((HALF + 0.75, 0.5, 0), (1, 1, GRID + 2.5)),
    ((-HALF - 0.75, 0.5, 0), (1, 1, GRID + 2.5)),
]
for pos, scl in wall_defs:
    Entity(model='cube', position=pos, scale=scl, color=wall_color)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(0, -0.45), origin=(0, 0), scale=1.1,
                 color=color.gray)
game_over_text = Text(text='GAME OVER', position=(0, 0.08), origin=(0, 0),
                      scale=3, color=color.red, enabled=False)
game_over_sub = Text(text='Press R to restart', position=(0, -0.08),
                     origin=(0, 0), scale=1.6, color=color.white,
                     enabled=False)

food = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.red)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.segments = []
        self.reset()

    def reset(self):
        self.unschedule('tick')
        for seg in self.segments:
            destroy(seg)
        self.segments = []
        self.cells = [(7, 10), (6, 10), (5, 10)]
        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        self.score = 0
        self.interval = 0.22
        self.game_over = False
        game_over_text.enabled = False
        game_over_sub.enabled = False
        for i, c in enumerate(self.cells):
            seg = make_segment(head=(i == 0))
            seg.position = cell_to_pos(*c)
            self.segments.append(seg)
        self.spawn_food()
        self.update_score()
        self.schedule(self.tick, delay=self.interval, repeatable=True)

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        self.food_cell = random.choice(free)
        food.position = cell_to_pos(*self.food_cell)

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.unschedule('tick')
        game_over_text.text = f'GAME OVER  -  Score: {self.score}'
        game_over_text.enabled = True
        game_over_sub.enabled = True

    def tick(self):
        self.direction = self.pending
        head = self.cells[0]
        nh = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        eating = (nh == self.food_cell)
        body = self.cells if eating else self.cells[:-1]

        hit_wall = not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID)
        if hit_wall or nh in body:
            self.end_game()
            return

        self.cells.insert(0, nh)
        if eating:
            seg = make_segment()
            seg.position = cell_to_pos(*self.cells[-1])
            self.segments.append(seg)
            self.score += 1
            self.update_score()
            self.interval = max(0.07, 0.22 - self.score * 0.01)
            self.spawn_food()
            self.unschedule('tick')
            self.schedule(self.tick, delay=self.interval, repeatable=True)
        else:
            self.cells.pop()
            destroy(self.segments.pop())

        for i, (seg, c) in enumerate(zip(self.segments, self.cells)):
            seg.position = cell_to_pos(*c)

    def update(self):
        if not self.game_over:
            food.y = 0.5 + 0.15 * sin(time.real_time * 5)
        elif held_keys['r']:
            self.reset()


game = Game()

DIRS = {
    'up arrow':    Vec3(0, 0, 1),
    'w':           Vec3(0, 0, 1),
    'down arrow':  Vec3(0, 0, -1),
    's':           Vec3(0, 0, -1),
    'left arrow':  Vec3(-1, 0, 0),
    'a':           Vec3(-1, 0, 0),
    'right arrow': Vec3(1, 0, 0),
    'd':           Vec3(1, 0, 0),
}


def input(key):
    if key in DIRS and not game.game_over:
        new = DIRS[key]
        if new.x != -game.direction.x or new.z != -game.direction.z:
            game.pending = new
    elif key == 'r' and game.game_over:
        game.reset()


app.run()
