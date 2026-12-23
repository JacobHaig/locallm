from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2
START_INTERVAL = 0.22
MIN_INTERVAL = 0.06
SPEEDUP = 0.005


def cell_pos(cx, cz):
    return Vec3(cx - OFF, 0.5, cz - OFF)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.segments = []
        self.snake_cells = []
        self.food = None
        self.food_pos = None
        self.build_board()
        self.reset()

    def build_board(self):
        Entity(parent=self, model='cube', position=(0, -0.3, 0),
               scale=(GRID + 2, 0.5, GRID + 2), color=color.rgb(40, 45, 60))
        wall_color = color.rgb(90, 80, 140)
        h = GRID / 2 + 0.5
        walls = [
            ((0, 0.5, h), (GRID + 2, 1, 1)),
            ((0, 0.5, -h), (GRID + 2, 1, 1)),
            ((h, 0.5, 0), (1, 1, GRID + 2)),
            ((-h, 0.5, 0), (1, 1, GRID + 2)),
        ]
        for pos, scale in walls:
            Entity(parent=self, model='cube', position=pos, scale=scale, color=wall_color)
        self.score_text = Text(parent=self, text='', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.message_text = Text(parent=self, text='', position=(0, 0.05),
                                 scale=4, color=color.red, anchor='center')

    def reset(self):
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.snake_cells = []
        self.food = None
        self.food_pos = None
        self.dead = False
        self.score = 0
        self.dir = Vec3(1, 0, 0)
        self.timer = 0
        mid = GRID // 2
        for cx, cz in [(mid - 2, mid), (mid - 1, mid), (mid, mid)]:
            self.add_segment(cx, cz)
        self.spawn_food()
        self.message_text.text = ''
        self.update_score()

    def add_segment(self, cx, cz):
        e = Entity(parent=self, model='cube', position=cell_pos(cx, cz),
                   scale=0.9, color=color.green)
        self.segments.append(e)
        self.snake_cells.append((cx, cz))
        self.segments[-1].color = color.rgb(60, 220, 90)  # brighter head

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake_cells]
        if not free:
            self.game_over('YOU WIN! Press R to restart')
            return
        self.food_pos = random.choice(free)
        cx, cz = self.food_pos
        self.food = Entity(parent=self, model='cube', position=cell_pos(cx, cz),
                           scale=0.8, color=color.red)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def game_over(self, msg='GAME OVER - Press R to restart'):
        self.dead = True
        self.message_text.text = msg

    def step_interval(self):
        return max(MIN_INTERVAL, START_INTERVAL - self.score * SPEEDUP)

    def step(self):
        hx, hz = self.snake_cells[-1]
        nx, nz = hx + int(self.dir.x), hz + int(self.dir.z)
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            return self.game_over()
        eating = (self.food_pos is not None and (nx, nz) == self.food_pos)
        body = self.snake_cells[:-1] if not eating else self.snake_cells
        if (nx, nz) in body:
            return self.game_over()
        self.add_segment(nx, nz)
        if eating:
            self.score += 1
            self.update_score()
            destroy(self.food)
            self.food = None
            self.food_pos = None
            self.spawn_food()
        else:
            self.snake_cells.pop(0)
            destroy(self.segments.pop(0))

    def update(self):
        if self.dead:
            if input.key == 'r':
                self.reset()
            return

        keys = input.keys
        new_dir = None
        if 'up arrow' in keys or 'w' in keys:
            new_dir = Vec3(0, 1)
        elif 'down arrow' in keys or 's' in keys:
            new_dir = Vec3(0, -1)
        elif 'left arrow' in keys or 'a' in keys:
            new_dir = Vec3(-1, 0)
        elif 'right arrow' in keys or 'd' in keys:
            new_dir = Vec3(1, 0)
        if new_dir and new_dir != -self.dir:
            self.dir = new_dir

        if self.food:
            self.food.rotation_y += time.dt * 120

        self.timer += time.dt
        if self.timer >= self.step_interval():
            self.timer = 0
            self.step()


app = Ursina()
app.title = '3D Snake'
camera.position = (0, 17, -15)
camera.rotation = (48, 0, 0)
Game()
app.run()
