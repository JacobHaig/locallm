import random
from ursina import *

GRID = 20

def cell_to_world(cell):
    x, y = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

class Game(Entity):
    def __init__(self):
        super().__init__()

        # floor
        Entity(model='square', rotation=(90, 0, 0), position=(0, -0.01, 0),
               scale=(GRID, GRID, 1), color=color.dark_gray)

        # walls
        t = 0.5
        walls = [
            ((0, 0.25, -GRID / 2 - t / 2), (GRID + 2 * t, 0.5, t)),
            ((0, 0.25,  GRID / 2 + t / 2), (GRID + 2 * t, 0.5, t)),
            ((-GRID / 2 - t / 2, 0.25, 0), (t, 0.5, GRID)),
            (( GRID / 2 + t / 2, 0.25, 0), (t, 0.5, GRID)),
        ]
        for pos, scale in walls:
            Entity(model='cube', position=pos, scale=scale, color=color.maroon)

        self.food = Entity(model='cube', color=color.gold, scale=0.8)
        self.food_cell = None

        self.score_text = Text(text='', position=(-0.8, 0.42), scale=1.8,
                               color=color.white, parent=camera)
        self.msg_text = Text(text='', position=(0, 0), scale=2.5, origin=(0, 0),
                             color=color.orange, parent=camera)

        self.snake_parts = []
        self.reset()

    def reset(self):
        for e in self.snake_parts:
            e.destroy()
        self.snake_parts = []
        c = GRID // 2
        self.cells = [(c, c), (c - 1, c), (c - 2, c)]
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.over = False
        self.timer = 0.0
        self.step_time = 0.22
        for i, cell in enumerate(self.cells):
            part = Entity(model='cube', position=cell_to_world(cell),
                          color=color.lime if i == 0 else color.green,
                          scale=0.95 if i == 0 else 0.9)
            self.snake_parts.append(part)
        self.spawn_food()
        self.msg_text.text = ''
        self.update_score()

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.game_over('YOU WIN! Press R to restart')
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(self.food_cell)

    def game_over(self, msg='GAME OVER\nPress R to restart'):
        self.over = True
        self.msg_text.text = msg

    def set_dir(self, d):
        if d[0] == -self.dir[0] and d[1] == -self.dir[1]:
            return  # can't reverse into yourself
        self.pending = d

    def step(self):
        self.dir = self.pending
        hx, hy = self.cells[0]
        nh = (hx + self.dir[0], hy + self.dir[1])
        x, y = nh

        # wall collision
        if not (0 <= x < GRID and 0 <= y < GRID):
            return self.game_over()

        growing = (nh == self.food_cell)
        body = self.cells if growing else self.cells[:-1]

        # self collision
        if nh in body:
            return self.game_over()

        self.cells.insert(0, nh)
        head = Entity(model='cube', position=cell_to_world(nh),
                      color=color.lime, scale=0.95)
        self.snake_parts.insert(0, head)
        if len(self.snake_parts) > 1:
            self.snake_parts[1].color = color.green
            self.snake_parts[1].scale = 0.9

        if growing:
            self.score += 1
            self.update_score()
            self.step_time = max(0.06, 0.22 - self.score * 0.006)
            self.spawn_food()
        else:
            self.cells.pop()
            tail = self.snake_parts.pop()
            tail.destroy()

    def update(self):
        # spin the food a bit
        self.food.rotation_y += time.dt * 90

        if self.over:
            if held_keys['r']:
                self.reset()
            return

        # steering: arrows + WASD
        if held_keys['up arrow'] or held_keys['w']:
            self.set_dir((0, 1))
        if held_keys['down arrow'] or held_keys['s']:
            self.set_dir((0, -1))
        if held_keys['left arrow'] or held_keys['a']:
            self.set_dir((-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            self.set_dir((1, 0))

        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()


app = Ursina()
window.title = '3D Snake'
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

Game()
app.run()
