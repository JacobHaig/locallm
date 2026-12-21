from ursina import *
import random

GRID = 20  # board is GRID x GRID cells

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.color = color.rgb(18, 22, 32)

# ---------- scene ----------
camera.position = (0, 18, -16)
camera.rotation_x = 48
camera.fov = 60

board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.gray(.28))

def make_wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=color.gray(.12))

half = GRID / 2
make_wall((0, 0.3, -half - 0.25), (GRID + 1.0, 0.6, 0.5))   # near
make_wall((0, 0.3,  half + 0.25), (GRID + 1.0, 0.6, 0.5))   # far
make_wall((-half - 0.25, 0.3, 0), (0.5, 0.6, GRID + 1.0))   # left
make_wall(( half + 0.25, 0.3, 0), (0.5, 0.6, GRID + 1.0))   # right

def cell_pos(gx, gy):
    """Convert grid coordinates to world position (board centered on origin)."""
    return Vec3(gx - (GRID - 1) / 2, 0.5, gy - (GRID - 1) / 2)

# ---------- game ----------
class SnakeGame:
    def __init__(self):
        self.entities = []
        self.food = None
        self.food_grid = None
        self.dead = False
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        if getattr(self, 'food', None):
            destroy(self.food)
        if getattr(self, 'score_text', None):
            destroy(self.score_text)
        if getattr(self, 'game_over_text', None):
            destroy(self.game_over_text)

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.score = 0
        self.dead = False
        self.timer = 0.0

        self.build_segments()
        self.spawn_food()

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.6, color=color.white)
        self.game_over_text = Text(text='GAME OVER  -  press R to restart',
                                   position=(0, 0), scale=2.2,
                                   color=color.red, visible=False)

    def build_segments(self):
        for i, (gx, gy) in enumerate(self.snake):
            col = color.lime if i == 0 else color.green.lerp(color.dark_green, i / max(1, len(self.snake)))
            e = Entity(model='cube', position=cell_pos(gx, gy), scale=0.9, color=col)
            self.entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        self.food_grid = random.choice(free)
        self.food = Entity(model='cube', position=cell_pos(*self.food_grid),
                           scale=0.9, color=color.red)

    def set_direction(self, d):
        if self.dead:
            return
        # ignore reversing straight into yourself
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return
        self.direction = d

    def move_interval(self):
        # speed increases gradually as score grows
        return max(0.075, 0.25 - self.score * 0.008)

    def game_over(self):
        self.dead = True
        self.game_over_text.visible = True

    def step(self):
        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.game_over()
            return

        grow = (nx, ny) == self.food_grid

        # self collision (tail cell is safe when not growing)
        body = self.snake if grow else self.snake[:-1]
        if (nx, ny) in body:
            self.game_over()
            return

        # move forward
        self.snake.insert(0, (nx, ny))
        self.entities[0].color = color.green.lerp(color.dark_green, 1 / max(1, len(self.snake)))
        head = Entity(model='cube', position=cell_pos(nx, ny), scale=0.9, color=color.lime)
        self.entities.insert(0, head)

        if grow:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.entities.pop())

    def update(self):
        if self.dead:
            return
        # food animation
        self.food.scale = 0.8 + sin(time.time() * 6) * 0.12
        self.food.rotation_y += time.deltaTime * 120

        self.timer += time.deltaTime
        if self.timer >= self.move_interval():
            self.timer = 0.0
            self.step()

game = SnakeGame()

# ---------- input ----------
KEYMAP = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}

def input(key):
    if key in KEYMAP:
        game.set_direction(KEYMAP[key])
    elif key == 'r' and game.dead:
        game.reset()

def update():
    game.update()

app.run()
