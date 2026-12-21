from ursina import *
import random
import math

GRID = 20


def cell_pos(gx, gz):
    """Convert grid coordinates to world position (board centered on origin)."""
    return Vec3(gx - (GRID - 1) / 2, 0.5, gz - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 30)

# ---------- board ----------
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(35, 95, 50))

# checkerboard tiles so the 20x20 grid is visible
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane',
                   position=(x - (GRID - 1) / 2, 0.02, z - (GRID - 1) / 2),
                   color=color.rgb(45, 115, 62))

# border walls
wall_c = color.rgb(90, 90, 115)
wall_h = 0.6
Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.2), position=(0, wall_h / 2,  GRID / 2 + 0.1), color=wall_c)
Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.2), position=(0, wall_h / 2, -GRID / 2 - 0.1), color=wall_c)
Entity(model='cube', scale=(0.2, wall_h, GRID + 0.4), position=( GRID / 2 + 0.1, wall_h / 2, 0), color=wall_c)
Entity(model='cube', scale=(0.2, wall_h, GRID + 0.4), position=(-GRID / 2 - 0.1, wall_h / 2, 0), color=wall_c)

# ---------- camera looking down at an angle ----------
camera.position = (0, 24, -20)
camera.rotation = (50, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, parent=camera.ui)
game_over_text = Text(text='', origin=(0, 0), position=(0, 0), scale=2, color=color.red, parent=camera.ui, enabled=False)
Text(text='Steer: Arrow keys / WASD    R: Restart', position=(-0.85, -0.45), scale=1.4, color=color.gray, parent=camera.ui)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.body = []
        self.entities = []
        self.food = None
        self.food_pos = None
        self.direction = Vec3(1, 0)
        self.pending = Vec3(1, 0)
        self.timer = 0.0
        self.score = 0
        self.game_over = False
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        if self.food:
            destroy(self.food)
            self.food = None
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.direction = Vec3(1, 0)
        self.pending = Vec3(1, 0)
        score_text.text = 'Score: 0'
        game_over_text.enabled = False

        mid = GRID // 2
        self.body = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        for gx, gz in self.body:
            self.entities.append(Entity(model='cube', scale=0.9,
                                        position=cell_pos(gx, gz), color=color.lime))
        self.entities[0].color = color.green
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.body]
        if not free:  # board completely filled -> win
            self.game_over = True
            game_over_text.text = 'YOU WIN!  -  press R to play again'
            game_over_text.enabled = True
            return
        self.food_pos = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.food.position = cell_pos(*self.food_pos) + Vec3(0, 0.1, 0)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER  -  press R to restart'
        game_over_text.enabled = True

    def step(self):
        self.direction = self.pending
        hx, hz = self.body[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        eating = (nx, nz) == self.food_pos

        # self collision (moving into the departing tail cell is allowed)
        for i, seg in enumerate(self.body):
            if seg == (nx, nz) and not (i == len(self.body) - 1 and not eating):
                self.die()
                return

        self.body.insert(0, (nx, nz))
        if eating:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.entities[0].color = color.lime
            head = Entity(model='cube', scale=0.9, position=cell_pos(nx, nz), color=color.green)
            self.entities.insert(0, head)
            self.spawn_food()
        else:
            self.body.pop()
            destroy(self.entities.pop())

        # sync meshes with logical body
        for e, (gx, gz) in zip(self.entities, self.body):
            e.position = cell_pos(gx, gz)

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.position.y = 0.6 + math.sin(time.time() * 4) * 0.12

        if self.game_over:
            return

        self.timer += time.dt
        interval = max(0.08, 0.25 - self.score * 0.004)  # gradually faster
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


game = Game()


def set_dir(dx, dz):
    if game.game_over:
        return
    if (dx, dz) == (-int(game.pending.x), -int(game.pending.y)):
        return  # no reversing into yourself
    game.pending = Vec3(dx, dz)


def input(key):
    if key in ('up arrow', 'w'):
        set_dir(0, 1)
    elif key in ('down arrow', 's'):
        set_dir(0, -1)
    elif key in ('left arrow', 'a'):
        set_dir(-1, 0)
    elif key in ('right arrow', 'd'):
        set_dir(1, 0)
    elif key == 'r':
        game.reset()


app.run()
