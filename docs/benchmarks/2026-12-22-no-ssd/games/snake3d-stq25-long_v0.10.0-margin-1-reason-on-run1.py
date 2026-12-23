from ursina import *
import random
import time

GRID = 20


def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.entities = []
        self.food = None
        self.food_pos = None
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.game_over_text = Text(text='', origin=(0, 0), scale=2, color=color.red)
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        if self.food:
            destroy(self.food)
            self.food = None
        start = GRID // 2
        cells = [(start, start), (start, start - 1), (start, start - 2)]
        self.cell_list = list(cells)
        self.cell_set = set(cells)
        self.head = cells[0]
        for i, c in enumerate(cells):
            col = color.green if i == 0 else color.lime
            self.entities.append(Entity(model='cube', color=col, position=cell_pos(*c)))
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.game_over = False
        self.score = 0
        self.interval = 0.25
        self.last_step = time.time()
        self.game_over_text.text = ''
        self.spawn_food()
        self.update_score()

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cell_set]
        if not free:
            self.game_over = True
            self.game_over_text.text = 'YOU WIN! Press R to restart'
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', color=color.red, position=cell_pos(*self.food_pos))

    def set_direction(self, d):
        dx, dz = d
        cx, cz = self.direction
        if (dx, dz) == (-cx, -cz):
            return
        self.pending = d

    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        hx, hz = self.head
        nx, nz = hx + dx, hz + dz
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in self.cell_set:
            self.game_over = True
            self.game_over_text.text = 'GAME OVER - press R to restart'
            return

        eating = (nx, nz) == self.food_pos
        if eating:
            new_cells = [self.head] + self.cell_list
            self.score += 1
            self.interval = max(0.07, 0.25 - self.score * 0.006)
        else:
            new_cells = [self.head] + self.cell_list[:-1]

        if eating:
            self.entities.append(Entity(model='cube', color=color.lime,
                                        position=cell_pos(*new_cells[-1])))
        for e, c in zip(self.entities, new_cells):
            e.position = cell_pos(*c)

        self.cell_list = new_cells
        self.cell_set = set(new_cells)
        self.head = new_cells[0]

        if eating:
            destroy(self.food)
            self.food = None
            self.food_pos = None
            self.update_score()
            self.spawn_food()

    def update(self):
        if self.food:
            s = 1.0 + 0.15 * math.sin(time.time() * 6)
            self.food.scale = (s, s, s)
        if self.game_over:
            return
        now = time.time()
        if now - self.last_step >= self.interval:
            self.last_step = now
            self.step()


app = Ursina()
window.title = '3D Snake'
window.color = color(20, 24, 40)

camera.position = (0, 26, -26)
camera.rotation_x = 48
camera.enabled = False

# Board
board = Entity(model='cube', color=Color(40, 110, 40),
               scale=(GRID, 0.5, GRID), position=(0, -0.25, 0))

# Walls
Entity(model='cube', color=color.brown, position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1))
Entity(model='cube', color=color.brown, position=(0, 0.5, GRID / 2 + 0.5), scale=(GRID + 2, 1, 1))
Entity(model='cube', color=color.brown, position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID + 2))
Entity(model='cube', color=color.brown, position=(GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID + 2))

game = SnakeGame()

KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    if key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()
    elif key in KEYMAP and not game.game_over:
        game.set_direction(KEYMAP[key])


def update():
    game.update()


app.run()
