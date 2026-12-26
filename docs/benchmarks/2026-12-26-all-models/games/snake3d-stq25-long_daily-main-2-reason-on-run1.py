from ursina import *
import random

GRID = 20
BASE_SPEED = 5.0        # steps per second
SPEED_PER_FOOD = 0.35   # speed increase per food eaten
MAX_SPEED = 13.0

DIRS = {
    'up arrow':   (0, 1),  'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow':(1, 0),  'd': (1, 0),
}

def grid_pos(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

Sky()

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

# board
ground = Entity(model='plane', scale=(GRID, GRID, 1), texture='white_cube',
                texture_scale=(GRID, GRID), color=color.green.dark,
                origin=(0, 0, 0), double_sided=True)

# walls
W = GRID / 2
def wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=color.azure.dark)

wall((0, 0.5, -W - 0.25), (GRID + 1, 1, 0.5))
wall((0, 0.5,  W + 0.25), (GRID + 1, 1, 0.5))
wall((-W - 0.25, 0.5, 0), (0.5, 1, GRID + 1))
wall(( W + 0.25, 0.5, 0), (0.5, 1, GRID + 1))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
gameover_text = Text(text='GAME OVER - press R to restart', position=(0, 0),
                     scale=2.2, color=color.red)

class Game:
    def __init__(self):
        self.entities = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.entities:
            if e and e.enabled:
                destroy(e)
        self.entities = []
        start = GRID // 2
        self.cells = [(start, start), (start - 1, start), (start - 2, start)]
        self.direction = (1, 0)
        self.next_dir = (1, 0)
        self.grow = 0
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        for i, cell in enumerate(self.cells):
            e = Entity(model='cube', scale=0.9, position=grid_pos(*cell),
                       color=color.green if i == 0 else color.green.dark)
            self.entities.append(e)
        self.spawn_food()
        score_text.text = 'Score: 0'
        gameover_text.enabled = False

    def speed(self):
        return min(BASE_SPEED + self.score * SPEED_PER_FOOD, MAX_SPEED)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:  # board completely filled - you win / game over
            self.end_game()
            return
        x, y = random.choice(free)
        self.food_cell = (x, y)
        self.food = Entity(model='cube', scale=0.7, color=color.red,
                           position=grid_pos(x, y))
        self.entities.append(self.food)

    def end_game(self):
        self.game_over = True
        gameover_text.enabled = True

    def step(self):
        self.direction = self.next_dir
        hx, hy = self.cells[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            return self.end_game()

        body = self.cells if self.grow > 0 else self.cells[:-1]
        if (nx, ny) in body:
            return self.end_game()

        self.cells.insert(0, (nx, ny))

        if self.food_cell == (nx, ny):
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.grow += 1
            destroy(self.food)
            if self.food in self.entities:
                self.entities.remove(self.food)
            self.food = None
            self.spawn_food()

        if self.grow > 0:
            self.grow -= 1
        else:
            self.cells.pop()
            destroy(self.entities.pop())

        for i, e in enumerate(self.entities[:len(self.cells)]):
            e.position = grid_pos(*self.cells[i])
            e.color = color.green if i == 0 else color.green.dark

game = Game()

def update():
    if game.game_over:
        return
    game.timer += time.dt
    if game.timer >= 1.0 / game.speed():
        game.timer = 0.0
        game.step()
    if game.food is not None:
        game.food.rotation.y += time.dt * 120

def input(key):
    if key == 'r':
        game.reset()
        return
    if not game.game_over and key in DIRS:
        nd = DIRS[key]
        if (nd[0] + game.direction[0], nd[1] + game.direction[1]) != (0, 0):
            game.next_dir = nd

app.run()
