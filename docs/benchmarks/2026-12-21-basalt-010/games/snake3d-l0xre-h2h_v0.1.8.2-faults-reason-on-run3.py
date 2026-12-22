from ursina import *
import random

GRID = 20

def cell_to_world(c):
    return Vec3(c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# ---------- scene ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(35, 40, 45), y=0)

# subtle checkerboard stripes
for i in range(GRID):
    if i % 2 == 0:
        Entity(model='plane', scale=(GRID, 1, 1),
               position=(0, 0.01, i - GRID / 2 + 0.5),
               color=color.rgb(45, 52, 58))

wall_color = color.rgb(120, 130, 140)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)

camera.position = (0, 24, -22)
camera.look_at(Vec3(0, 0, 2))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=2.5, color=color.red)


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = []
        self.food = None
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.timer = 0.0
        self.game_over = False
        self.score = 0
        score_text.text = 'Score: 0'
        msg_text.text = ''
        center = GRID // 2
        # head first, moving in +x direction
        for i in range(3):
            self.snake.append(self._make_segment((center - i, center), i))
        self.spawn_food()

    def _make_segment(self, cell, index):
        shade = max(0.35, 1.0 - index * 0.06)
        col = color.green if index == 0 else Color(0.15 * shade + 0.1, 0.6 * shade + 0.1, 0.2 * shade, 1)
        return Entity(model='cube', scale=0.9, position=cell_to_world(cell), color=col)

    def current_delay(self):
        return max(0.06, 0.22 - self.score * 0.006)

    def occupied_cells(self):
        cells = set()
        for e in self.snake:
            cx = round(e.position.x + GRID / 2 - 0.5)
            cz = round(e.position.z + GRID / 2 - 0.5)
            cells.add((cx, cz))
        return cells

    def spawn_food(self):
        free = [c for c in [(x, z) for x in range(GRID) for z in range(GRID)]
                if c not in self.occupied_cells()]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, position=cell_to_world(cell),
                           color=color.rgb(230, 60, 60))

    def end_game(self):
        self.game_over = True
        msg_text.text = 'GAME OVER — press R to restart'
        for e in self.snake:
            e.color = color.rgb(180, 40, 40)

    def set_direction(self, d):
        # forbid reversing into yourself
        if (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            return
        self.pending = d

    def step(self):
        self.direction = self.pending
        head = self.snake[0]
        cx = round(head.position.x + GRID / 2 - 0.5)
        cz = round(head.position.z + GRID / 2 - 0.5)
        nx, nz = cx + self.direction[0], cz + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        # self collision (tail cell will move away unless growing)
        eating = self.food and (nx, nz) == (round(self.food.position.x + GRID / 2 - 0.5),
                                                  round(self.food.position.z + GRID / 2 - 0.5))
        body = self.snake if eating else self.snake[:-1]
        for e in body:
            ex = round(e.position.x + GRID / 2 - 0.5)
            ez = round(e.position.z + GRID / 2 - 0.5)
            if (ex, ez) == (nx, nz):
                self.end_game()
                return

        new_cell = (nx, nz)
        new_pos = cell_to_world(new_cell)
        head.position = new_pos
        head.color = color.green

        if eating:
            self.snake.append(self._make_segment(new_cell, len(self.snake)))
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            tail = self.snake.pop()
            destroy(tail)


game = SnakeGame()


def update():
    if game.game_over:
        return
    if game.food:
        game.food.rotation_y += 90 * time.dt
        game.food.y = 0.5 + 0.15 * abs(sin(time.time() * 4))
    game.timer += time.dt
    if game.timer >= game.current_delay():
        game.timer = 0
        game.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r' and game.game_over:
        game.reset()


app.run()
