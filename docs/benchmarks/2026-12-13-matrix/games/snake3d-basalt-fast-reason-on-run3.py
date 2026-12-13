from ursina import *
import random

GRID = 20

def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 18, 16)
camera.rotation = (48, 0, 0)

# ---- Board ----
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.rgb(35, 90, 45), double_sided=True)

def make_wall(x, z, sx, sz):
    Entity(model='cube', scale=(sx, 1, sz), position=(x, 0.5, z),
           color=color.rgb(90, 70, 120))

h = GRID / 2 + 0.5
make_wall(0, -h, GRID + 2, 1)
make_wall(0, h, GRID + 2, 1)
make_wall(-h, 0, 1, GRID + 2)
make_wall(h, 0, 1, GRID + 2)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', parent=camera.ui, origin=(-0.22, 0.3),
                      scale=2, color=color.orange)
game_over_text.enabled = False


class Game:
    def __init__(self):
        self.food = None
        self.reset()

    def reset(self):
        for seg in getattr(self, 'segments', []):
            destroy(seg)
        if self.food and self.food.exists():
            destroy(self.food)
        self.segments = []
        self.positions = [(10, 10), (9, 10), (8, 10)]  # head first
        for x, z in self.positions:
            self.segments.append(Entity(model='cube', scale=0.9,
                                        position=cell_pos(x, z),
                                        color=color.lime))
        self.direction = Vec3(1, 0, 0)
        self.pending = self.direction
        self.score = 0
        self.game_over = False
        self.paused = False
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()
        self.schedule_step()

    def delay(self):
        return max(0.06, 0.2 - self.score * 0.004)

    def schedule_step(self):
        invoke(self.step, self.delay())

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.positions]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        if self.food and self.food.exists():
            self.food.position = cell_pos(*self.food_pos)
        else:
            self.food = Entity(model='cube', scale=0.85,
                               position=cell_pos(*self.food_pos),
                               color=color.red)

    def step(self):
        if self.game_over or self.paused:
            return
        self.direction = self.pending
        hx, hz = self.positions[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        ate = (nx, nz) == self.food_pos
        body = self.positions if ate else self.positions[:-1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
            self.die()
            return

        # grow head
        self.segments.insert(0, Entity(model='cube', scale=0.9,
                                       position=cell_pos(nx, nz),
                                       color=color.lime))
        self.positions.insert(0, (nx, nz))

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            tail = self.segments.pop()
            self.positions.pop()
            destroy(tail)

        self.schedule_step()

    def die(self):
        self.game_over = True
        for seg in self.segments:
            seg.color = color.rgb(200, 50, 50)
        game_over_text.text = f'Game Over!\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def win(self):
        self.game_over = True
        game_over_text.text = 'You Win!\nPerfect board!\n\nPress R to restart'
        game_over_text.enabled = True


game = Game()

KEY_DIRS = {
    'up arrow': (0, -1), 'w': (0, -1),
    'down arrow': (0, 1), 's': (0, 1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    if key in KEY_DIRS:
        dx, dz = KEY_DIRS[key]
        if (dx, dz) != (-game.direction.x, -game.direction.z):
            game.pending = Vec3(dx, 0, dz)
    if key == 'r' and game.game_over:
        game.reset()


def update():
    if game.food and game.food.exists():
        game.food.rotation_y += time.dt * 90
        game.food.y = 0.5 + abs(sin(time.time * 4)) * 0.3


app.run()
