from ursina import *
import random

GRID = 20
OFFSET = (GRID - 1) / 2.0


def cell_pos(gx, gz):
    return Vec3(gx - OFFSET, 0.5, gz - OFFSET)


class Snake3D(Entity):
    def __init__(self):
        super().__init__()
        self.timer = 0.0
        self.delay = 0.22
        self.game_over = False
        self.score = 0
        self.direction = (1, 0)
        self.body = []
        self.segments = []
        self.food_cell = (0, 0)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white, parent=camera.ui)
        self.game_over_text = Text(text='', position=(0, 0.45), origin=(0, 0),
                                   scale=2.5, color=color.red, parent=camera.ui)

        self.food = Entity(model='cube', scale=0.9, color=color.yellow)

        self.reset()

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []
        self.body = [(GRID // 2 + 2, GRID // 2),
                     (GRID // 2 + 1, GRID // 2),
                     (GRID // 2, GRID // 2)]
        self.direction = (1, 0)
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.game_over = False
        self.score_text.text = 'Score: 0'
        self.game_over_text.text = ''
        for i, (gx, gz) in enumerate(self.body):
            col = color.green if i == 0 else color.rgb(0, 140, 40)
            self.segments.append(Entity(model='cube', scale=(0.9, 0.9, 0.9),
                                        color=col, position=cell_pos(gx, gz)))
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.body]
        if not free:
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_pos(*self.food_cell)

    def die(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER - press R to restart'

    def steer(self):
        d = self.direction
        nd = None
        if held_keys['w'] or held_keys['up arrow']:
            nd = (0, 1)
        elif held_keys['s'] or held_keys['down arrow']:
            nd = (0, -1)
        elif held_keys['a'] or held_keys['left arrow']:
            nd = (-1, 0)
        elif held_keys['d'] or held_keys['right arrow']:
            nd = (1, 0)
        if nd and not (nd[0] == -d[0] and nd[1] == -d[1]):
            self.direction = nd

    def step(self):
        hx, hz = self.body[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return

        eating = (nx, nz) == self.food_cell
        occupied = self.body if eating else self.body[:-1]
        if (nx, nz) in occupied:
            self.die()
            return

        self.body.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.score_text.text = 'Score: {}'.format(self.score)
            self.delay = max(0.06, 0.22 - self.score * 0.006)
            self.segments.append(Entity(model='cube', scale=(0.9, 0.9, 0.9),
                                        color=color.green, position=cell_pos(nx, nz)))
            self.spawn_food()
        else:
            self.body.pop()

        for seg, (cx, cz) in zip(self.segments, self.body):
            seg.position = cell_pos(cx, cz)

    def update(self):
        self.food.rotation_y += time.dt * 120
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return
        self.steer()
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()


app = Ursina(title='3D Snake')
window.color = color.rgb(25, 25, 55)

Entity(model='cube', scale=(GRID + 2, 1, GRID + 2), y=-0.5,
       color=color.rgb(34, 85, 34))

wall_color = color.rgb(110, 75, 45)
half = GRID / 2.0 + 0.5
Entity(model='cube', scale=(1, 1, GRID + 2), position=(-half, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(half, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -half), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, half), color=wall_color)

camera.position = (0, 20, -17)
camera.look_at(Vec3(0, 0, 1))

snake = Snake3D()

app.run()
