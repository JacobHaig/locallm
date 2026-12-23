from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'

# Camera looking down at the board from an angle
camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))

# Board floor
Entity(model='plane', scale=(GRID, GRID, 1), color=color.gray.dark, position=(0, -0.51, 0))

# Walls around the border
for x in (-OFF - 0.5, OFF + 0.5):
    Entity(model='cube', scale=(1, 1, GRID + 2), color=color.gray, position=(x, 0, 0))
for z in (-OFF - 0.5, OFF + 0.5):
    Entity(model='cube', scale=(GRID, 1, 1), color=color.gray, position=(0, 0, z))


def cell_pos(gx, gz):
    return Vec3(gx - OFF, 0, gz - OFF)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
        self.msg = Text(text='', position=(0, 0), scale=4, color=color.red)
        self.segments = []
        self.food = None
        self.food_cell = None
        self.reset()

    def reset(self):
        for s in self.segments:
            destroy(s)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.food = None
        self.food_cell = None

        mid = GRID // 2
        self.cells = [(mid, mid + 2), (mid, mid + 1), (mid, mid)]  # head first
        self.direction = Vec2(0, 1)
        self.timer = 0.0
        self.interval = 0.25
        self.score = 0
        self.game_over = False
        self.msg.text = ''
        self.score_text.text = 'Score: 0'

        for i, c in enumerate(self.cells):
            col = color.green.light if i == 0 else color.green
            self.segments.append(Entity(model='cube', scale=0.95, color=col, position=cell_pos(*c)))

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.cells]
        if not free:
            self.game_over = True
            self.msg.text = 'YOU WIN! - press R to restart'
            return
        c = random.choice(free)
        self.food_cell = c
        self.food = Entity(model='cube', scale=0.9, color=color.red, position=cell_pos(*c))

    def die(self):
        self.game_over = True
        self.msg.text = 'GAME OVER - press R to restart'

    def update(self):
        if held_keys['r']:
            self.reset()
            return
        if self.food:
            self.food.rotation_y += time.dt * 90
        if self.game_over:
            return

        cur = self.direction
        nd = None
        if held_keys['up arrow'] or held_keys['w']:
            nd = Vec2(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            nd = Vec2(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            nd = Vec2(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            nd = Vec2(1, 0)
        if nd and not (nd.x == -cur.x and nd.y == -cur.y):
            self.direction = nd

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

    def step(self):
        hx, hz = self.cells[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.y)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return

        eating = (nx, nz) == self.food_cell
        body = self.cells if eating else self.cells[:-1]

        # self collision
        if (nx, nz) in body:
            self.die()
            return

        self.cells.insert(0, (nx, nz))
        head = Entity(model='cube', scale=0.95, color=color.green.light, position=cell_pos(nx, nz))
        self.segments.insert(0, head)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(0.08, self.interval * 0.96)  # speed up gradually
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())


game = SnakeGame()
app.run()
