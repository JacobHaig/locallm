from ursina import *
import random

GRID = 20


def cell_to_world(cell):
    # center of board at origin, cell size 1
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.dead = False
        self.timer = 0.0
        self.pending_dir = None
        self.food = None
        self.reset()

    def reset(self):
        # clear old entities
        for e in getattr(self, 'segments', []):
            destroy(e)
        if self.food:
            destroy(self.food)

        self.segments = []
        self.direction = (1, 0)  # moving +x
        self.pending_dir = None
        self.dead = False
        self.timer = 0.0
        self.score = 0
        self.move_interval = 0.2

        start = (GRID // 2, GRID // 2)
        self.cells = [(start[0] - i, start[1]) for i in range(3)]  # head first

        for i, cell in enumerate(self.cells):
            body = Entity(
                model='cube',
                color=color.green if i == 0 else color.dark_green,
                scale=0.95,
                position=cell_to_world(cell)
            )
            self.segments.append(body)

        score_text.text = f'Score: 0'
        status_text.text = ''
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        cell = random.choice(free)
        self.food = Entity(model='cube', color=color.gold, scale=0.9,
                           position=cell_to_world(cell))

    def input(self, key):
        dirs = {
            'up arrow': (0, 1), 'w': (0, 1),
            'down arrow': (0, -1), 's': (0, -1),
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0),
        }
        if key in dirs and not self.dead:
            d = dirs[key]
            cur = self.pending_dir or self.direction
            if (d[0] != -cur[0] or d[1] != -cur[1]) and d != cur:
                self.pending_dir = d
        if key == 'r' and self.dead:
            self.reset()

    def game_over(self):
        self.dead = True
        status_text.text = 'GAME OVER - press R to restart'
        status_text.color = color.red

    def step(self):
        if self.pending_dir:
            self.direction = self.pending_dir
            self.pending_dir = None

        hx, hz = self.cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over()
            return

        eats = ((nx, nz) == tuple(self.food.position.xy if False else (0, 0)))
        food_cell = (round(self.food.position.x + GRID / 2 - 0.5),
                     round(self.food.position.z + GRID / 2 - 0.5))
        eats = (nx, nz) == food_cell

        # self collision (tail cell is vacated unless we eat)
        check = self.cells[:-1] if not eats else self.cells
        if (nx, nz) in check:
            self.game_over()
            return

        # new head
        new_head = Entity(
            model='cube',
            color=color.green,
            scale=0.95,
            position=cell_to_world((nx, nz))
        )
        # old head becomes body
        old_head = self.segments[0]
        old_head.color = color.dark_green
        self.segments.insert(0, new_head)
        self.cells.insert(0, (nx, nz))

        if eats:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # speed gradually increases with score
            self.move_interval = max(0.07, 0.2 - self.score * 0.006)
            destroy(self.food)
            self.spawn_food()
        else:
            tail = self.segments.pop()
            destroy(tail)
            self.cells.pop()

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.3

        if not self.dead:
            self.timer += time.dt
            if self.timer >= self.move_interval:
                self.timer = 0.0
                self.step()


app = Ursina(title='3D Snake')
window.title = '3D Snake'
window.color = color.rgb(20, 24, 32)

# board
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(40, 40, 55))
wall_color = color.azure
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

# subtle grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', position=(p, 0.01, 0), scale=(0.03, 0.01, GRID), color=color.rgb(70, 70, 90))
    Entity(model='cube', position=(0, 0.01, p), scale=(GRID, 0.01, 0.03), color=color.rgb(70, 70, 90))

# camera looking down at an angle
camera.position = (0, 26, -26)
camera.rotation = (45, 0, 0)
DirectionalLight(direction=Vec3(0.3, -1, 0.4))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
status_text = Text(text='', position=(0, 0.45), anchor_center=True, scale=1.6, color=color.red)

game = SnakeGame()

app.run()
