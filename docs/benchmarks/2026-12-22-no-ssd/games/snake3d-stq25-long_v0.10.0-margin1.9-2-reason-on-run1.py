from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -18)
camera.rotation = (55, 0, 0)

# ---------- static world ----------
board = Entity(model='cube', color=Color(0.13, 0.32, 0.18), scale=(GRID, 0.4, GRID), y=-0.2)

wall_color = Color(0.5, 0.4, 0.3)
w = 0.4
Entity(model='cube', color=wall_color, scale=(GRID + 2 * w, 1, w), position=(0, 0.3,  GRID / 2 + w / 2))
Entity(model='cube', color=wall_color, scale=(GRID + 2 * w, 1, w), position=(0, 0.3, -GRID / 2 - w / 2))
Entity(model='cube', color=wall_color, scale=(w, 1, GRID), position=( GRID / 2 + w / 2, 0.3, 0))
Entity(model='cube', color=wall_color, scale=(w, 1, GRID), position=(-GRID / 2 - w / 2, 0.3, 0))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=Color.white, parent=camera.ui)
game_over_text = Text(text='GAME OVER\npress R to restart',
                      origin=(0, 0), scale=2, color=Color.red, parent=camera.ui, visible=False)


def grid_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


# ---------- game ----------
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def reset(self):
        self.clear()
        self.snake_cells = [(8, 10), (9, 10), (10, 10)]  # head first, facing +x
        self.direction = (1, 0)
        self.pending = []
        self.score = 0
        self.interval = 0.22
        self.acc = 0.0
        self.dead = False
        for cell in reversed(self.snake_cells):
            self.add_segment(cell, head=False)
        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.visible = False

    def add_segment(self, cell, head=False):
        color = Color(0.35, 0.95, 0.35) if head else Color(0.15, 0.7, 0.25)
        e = Entity(model='cube', color=color, scale=(0.9, 0.9, 0.9), position=grid_pos(*cell))
        self.snake_entities.insert(0, e)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake_cells]
        cell = random.choice(free)
        self.food_cell = cell
        self.food_entity = Entity(model='cube', color=Color(0.9, 0.2, 0.2),
                                  scale=(0.8, 0.8, 0.8), position=grid_pos(*cell))

    def queue_direction(self, d):
        if self.dead:
            return
        last = self.pending[-1] if self.pending else self.direction
        if d == last:
            return
        if (d[0] + last[0], d[1] + last[1]) == (0, 0):
            return  # no reversing
        if len(self.pending) < 3:
            self.pending.append(d)

    def step(self):
        if self.pending:
            self.direction = self.pending.pop(0)

        hx, hz = self.snake_cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # tail cell will vacate, so exclude it from the collision check
        collision_body = self.snake_cells[:-1]
        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in collision_body:
            self.game_over()
            return

        self.add_segment((nx, nz), head=True)
        self.snake_cells.insert(0, (nx, nz))

        if (nx, nz) == self.food_cell:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.07, self.interval - 0.006)  # speed up
            self.spawn_food()
        else:
            old = self.snake_entities.pop()
            destroy(old)
            self.snake_cells.pop()

    def game_over(self):
        self.dead = True
        game_over_text.visible = True

    def update(self):
        if self.dead:
            return
        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))
        self.acc += time.dt
        if self.acc >= self.interval:
            self.acc = 0.0
            self.step()


game = SnakeGame()

KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    if key in KEYMAP:
        game.queue_direction(KEYMAP[key])
    elif key == 'r':
        game.reset()


def update():
    game.update()


app.run()
