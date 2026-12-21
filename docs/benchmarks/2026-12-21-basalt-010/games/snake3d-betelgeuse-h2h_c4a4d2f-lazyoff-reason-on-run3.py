from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2.0
START_SPEED = 0.22   # seconds per step
MIN_SPEED = 0.07
SPEED_STEP = 0.006   # speed gain per food eaten

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 24, 34)

camera.position = (0, 22, 16)
camera.rotation = (55, 0, 0)
camera.fov = 60

# ---------------- Board ----------------
board = Entity(
    model='cube',
    scale=(GRID, 0.4, GRID),
    y=-0.4,
    color=color.rgb(46, 60, 82),
    collider='box'
)

grid_line_mat = color.rgb(70, 88, 115)
for i in range(GRID + 1):
    p = i - GRID / 2.0
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, -0.18, 0), color=grid_line_mat)
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, -0.18, p), color=grid_line_mat)

wall_color = color.rgb(220, 90, 90)
for i in range(GRID):
    p = i - HALF
    for (x, z, sx, sz) in [
        (p, -HALF - 0.5, 1, 1), (p, HALF + 0.5, 1, 1),
        (-HALF - 0.5, p, 1, 1), (HALF + 0.5, p, 1, 1),
    ]:
        Entity(model='cube', scale=(sx, 1, sz), position=(x, 0, z), color=wall_color, collider='box')

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
help_text = Text(text='Arrows / WASD to steer   R to restart', position=(-0.85, -0.45), scale=1.1, color=color.rgba(255, 255, 255, 180))
center_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.orange)

def world_pos(cell):
    return Vec3(cell[0] - HALF, 0.0, cell[1] - HALF)

# ---------------- Game state ----------------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in self.snake_entities + [self.food]:
            if e is not None:
                destroy(e)
        self.snake_entities = []
        center_text.text = ''
        self.score = 0
        score_text.text = 'Score: 0'
        self.step_time = START_SPEED
        self.timer = 0.0
        self.alive = True

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.pending = (1, 0)

        for i, cell in enumerate(self.snake):
            e = Entity(model='cube', scale=0.92, position=world_pos(cell))
            e.color = color.lime if i == 0 else color.rgb(80, 200, 120)
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake]
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, position=world_pos(self.food_cell), color=color.red)
        self.food.rotation_y = 45

    def win(self):
        self.alive = False
        center_text.text = 'YOU WIN!\nPress R to play again'

    def game_over(self):
        self.alive = False
        center_text.text = 'GAME OVER\nPress R to restart'
        for e in self.snake_entities:
            e.color = color.rgb(150, 150, 150)

    def step(self):
        self.direction = self.pending
        head = self.snake[0]
        nx, ny = head[0] + self.direction[0], head[1] + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.game_over()
            return

        # self collision (tail cell is allowed because it moves away, unless we just ate)
        eating = (nx, ny) == self.food_cell
        body = self.snake if eating else self.snake[:-1]
        if (nx, ny) in body:
            self.game_over()
            return

        self.snake.insert(0, (nx, ny))
        new_seg = Entity(model='cube', scale=0.92, position=world_pos((nx, ny)), color=color.lime)
        self.snake_entities.insert(0, new_seg)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.step_time = max(MIN_SPEED, self.step_time - SPEED_STEP)
            self.spawn_food()
            # grow: keep new segment, just don't remove tail
        else:
            tail = self.snake.pop()
            tail_e = self.snake_entities.pop()
            destroy(tail_e)

        # update colors and positions
        for i, (e, cell) in enumerate(zip(self.snake_entities, self.snake)):
            e.position = world_pos(cell)
            e.color = color.lime if i == 0 else color.rgb(80, 200, 120)

game = Game()

# ---------------- Input ----------------
def input(key):
    if not game.alive:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        new = (0, 1)
    elif key in ('down arrow', 's'):
        new = (0, -1)
    elif key in ('left arrow', 'a'):
        new = (-1, 0)
    elif key in ('right arrow', 'd'):
        new = (1, 0)
    else:
        return

    # prevent 180-degree reversal
    if new[0] == -game.direction[0] and new[1] == -game.direction[1]:
        return
    game.pending = new

def update():
    if not game.alive:
        return
    game.timer += time.dt
    if game.timer >= game.step_time:
        game.timer = 0.0
        game.step()
    if game.food is not None:
        game.food.rotation_y += 90 * time.dt

app.run()
