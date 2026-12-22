from ursina import *
import random

GRID = 20


def w(x, z):
    """Convert grid cell to world position."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)

camera.position = (0, 24, 20)
camera.rotation = (55, 0, 0)

# Lighting
Entity(light_type='point', position=(0, 15, 0), shadows=True)

# Board floor
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.2,
       color=color.rgb(50, 95, 50), collider=None)

# Grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), y=0.01, x=p,
           color=color.rgb(70, 120, 70), collider=None)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), y=0.01, z=p,
           color=color.rgb(70, 120, 70), collider=None)

# Walls
wall_col = color.rgb(90, 90, 110)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), y=0.6, z=-GRID / 2 - 0.25, color=wall_col)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), y=0.6, z=GRID / 2 + 0.25, color=wall_col)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), y=0.6, x=-GRID / 2 - 0.25, color=wall_col)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), y=0.6, x=GRID / 2 + 0.25, color=wall_col)


class SnakeGame:
    def __init__(self):
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.score_text = Text(text='', position=window.size / 2,
                               origin=(0, 0), anchorPosition='left',
                               anchorY='top', scale=1.6, color=color.gold,
                               world_space=False)
        self.over_text = Text(text='GAME OVER\nPress R to restart',
                              position=window.size / 2, origin=(0, 0),
                              scale=2.4, color=color.orange, enabled=False,
                              alignment='center')
        self.reset()

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.cells = []
        cx, cz = GRID // 2, GRID // 2
        start = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.segments = []
        for i, (x, z) in enumerate(start):
            e = Entity(model='cube', scale=0.9, position=w(x, z),
                       color=color.lime if i == 0 else color.green)
            self.segments.append(e)
            self.cells.append((x, z))
        self.dir = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.die()
            return
        self.food_cell = random.choice(free)
        self.food.position = w(*self.food_cell)

    def steer(self):
        if 'w' in held_keys or 'up arrow' in held_keys:
            cand = Vec3(0, 0, -1)
        elif 's' in held_keys or 'down arrow' in held_keys:
            cand = Vec3(0, 0, 1)
        elif 'a' in held_keys or 'left arrow' in held_keys:
            cand = Vec3(-1, 0, 0)
        elif 'd' in held_keys or 'right arrow' in held_keys:
            cand = Vec3(1, 0, 0)
        else:
            return
        if cand != -self.dir:
            self.dir = cand

    def move(self):
        hx, hz = self.cells[0]
        nx, nz = hx + self.dir.x, hz + self.dir.z

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            return self.die()

        ate = ((nx, nz) == self.food_cell)

        # Self collision (tail cell is vacated unless we grow)
        body = self.cells if ate else self.cells[:-1]
        if (nx, nz) in body:
            return self.die()

        self.cells.insert(0, (nx, nz))

        if ate:
            self.score += 1
            tx, tz = self.cells[-1]
            e = Entity(model='cube', scale=0.9, position=w(tx, tz),
                       color=color.green)
            self.segments.append(e)
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())

        for e, (x, z) in zip(self.segments, self.cells):
            e.position = w(x, z)

    def die(self):
        self.game_over = True
        self.over_text.enabled = True

    def update(self):
        self.food.rotation_y += time.dt * 120
        if self.game_over:
            return
        self.steer()
        interval = max(0.06, 0.22 - self.score * 0.006)
        self.move_timer += time.dt
        while self.move_timer >= interval and not self.game_over:
            self.move_timer -= interval
            self.move()
        self.score_text.text = f'Score: {self.score}'


game = SnakeGame()


def input(key):
    if key == 'r':
        game.reset()


app.run()
