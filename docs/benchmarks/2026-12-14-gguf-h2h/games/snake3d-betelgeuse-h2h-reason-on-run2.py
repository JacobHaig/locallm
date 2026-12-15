from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 26, 22)
camera.look_at(Vec3(0, 0, 0))


def cell_pos(gx, gy):
    """Grid coordinates -> world position (y = 0 plane)."""
    return Vec3((gx - GRID / 2 + 0.5) * CELL, 0, (gy - GRID / 2 + 0.5) * CELL)


# ---------- board ----------
floor = Entity(model='cube', scale=(GRID * CELL, 0.2, GRID * CELL),
               y=-0.11, color=color.rgb(25, 60, 35), collider=None)

for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            p = cell_pos(i, j)
            Entity(model='cube', scale=(CELL, 0.02, CELL),
                   position=(p.x, -0.04, p.z),
                   color=color.rgb(35, 85, 50), collider=None)

wall_color = color.rgb(90, 90, 110)
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 1, 1, 0.5), z=-half - 0.25, y=0.4, color=wall_color, collider=None)
Entity(model='cube', scale=(GRID * CELL + 1, 1, 0.5), z=half + 0.25, y=0.4, color=wall_color, collider=None)
Entity(model='cube', scale=(0.5, 1, GRID * CELL + 1), x=-half - 0.25, y=0.4, color=wall_color, collider=None)
Entity(model='cube', scale=(0.5, 1, GRID * CELL + 1), x=half + 0.25, y=0.4, color=wall_color, collider=None)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, parent=camera)
gameover_text = Text(text='GAME OVER\nPress R to restart',
                     origin=(0, 0), scale=2.5, color=color.rgb(255, 60, 60),
                     enabled=False, parent=camera)

food = Entity(model='cube', scale=0.8, color=color.rgb(255, 60, 60), collider=None)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.segments = []          # list of Entity
        self.cells = []            # list of (gx, gy), head first
        self.direction = Vec2(1, 0)
        self.pending_dir = Vec2(1, 0)
        self.score = 0
        self.dead = False
        self.timer = 0.0
        self.delay = 0.22
        self.reset()

    def clear_board(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        self.cells = []

    def reset(self):
        self.clear_board()
        self.score = 0
        self.dead = False
        self.timer = 0.0
        self.delay = 0.22
        self.direction = Vec2(1, 0)
        self.pending_dir = Vec2(1, 0)
        gameover_text.enabled = False

        start_x, start_y = 5, GRID // 2
        for k in range(3):
            gx = start_x - k
            self.add_segment(gx, start_y, head=(k == 0))

        self.update_score()
        self.spawn_food()

    def add_segment(self, gx, gy, head=False):
        p = cell_pos(gx, gy)
        e = Entity(model='cube', scale=0.9, y=0.45,
                   position=(p.x, 0.45, p.z),
                   color=color.rgb(80, 220, 80) if head else color.rgb(40, 160, 60),
                   collider=None)
        self.segments.append(e)
        self.cells.append((gx, gy))

    def set_dir(self, dx, dy):
        if self.dead:
            return
        # ignore 180-degree reversal
        if dx == -self.direction.x and dy == -self.direction.y:
            return
        self.pending_dir = Vec2(dx, dy)

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            # board full - you win!
            self.dead = True
            gameover_text.text = 'YOU WIN!\nPress R to play again'
            gameover_text.enabled = True
            return
        fx, fy = random.choice(free)
        p = cell_pos(fx, fy)
        food.position = (p.x, 0.45, p.z)
        food.food_cell = (fx, fy)

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def step(self):
        self.direction = self.pending_dir
        hx, hy = self.cells[0]
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.die()
            return

        new_head = (nx, ny)
        eating = hasattr(food, 'food_cell') and food.food_cell == new_head

        # self collision (tail cell is fine if not eating, since tail moves)
        body = self.cells if eating else self.cells[:-1]
        if new_head in body:
            self.die()
            return

        # move: add new head
        self.add_segment(nx, ny, head=True)
        old_head = self.segments[1]
        old_head.color = color.rgb(40, 160, 60)

        if eating:
            self.score += 1
            self.delay = max(0.07, 0.22 - 0.012 * self.score)
            self.update_score()
            self.spawn_food()
        else:
            tail = self.segments.pop(0)
            self.cells.pop(0)
            destroy(tail)

    def die(self):
        self.dead = True
        gameover_text.text = 'GAME OVER\nPress R to restart'
        gameover_text.enabled = True

    def update(self):
        food.rotation_y += time.dt * 90
        food.y = 0.45 + 0.15 * abs(sin(time.time() * 4))
        if self.dead:
            return
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()


game = Game()


def on_key_press(key, modifiers):
    if key == 'r':
        game.reset()
    elif key in ('up', 'w'):
        game.set_dir(0, 1)
    elif key in ('down', 's'):
        game.set_dir(0, -1)
    elif key in ('left', 'a'):
        game.set_dir(-1, 0)
    elif key in ('right', 'd'):
        game.set_dir(1, 0)


def input(key):
    if key == 'escape':
        application.quit()


app.run()
