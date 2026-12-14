from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.07

app = Ursina()
window.title = '3D Snake'
window.borderless = False

# ---------- Board ----------
ground = Entity(model='cube', color=color.rgb(40, 90, 40), scale=(GRID, 1, GRID),
                position=(0, 0, 0), collider=None)

# subtle grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', color=color.rgb(30, 70, 30), scale=(0.04, 0.02, GRID),
           position=(p, 0.51, 0), collider=None)
    Entity(model='cube', color=color.rgb(30, 70, 30), scale=(GRID, 0.02, 0.04),
           position=(0, 0.51, p), collider=None)

# walls
wall_color = color.rgb(120, 80, 50)
w = GRID / 2 + 0.5
Entity(model='cube', color=wall_color, scale=(GRID + 2, 1.5, 1), position=(0, 0.75, -w), collider=None)
Entity(model='cube', color=wall_color, scale=(GRID + 2, 1.5, 1), position=(0, 0.75,  w), collider=None)
Entity(model='cube', color=wall_color, scale=(1, 1.5, GRID), position=(-w, 0.75, 0), collider=None)
Entity(model='cube', color=wall_color, scale=(1, 1.5, GRID), position=( w, 0.75, 0), collider=None)

# ---------- Camera ----------
camera.position = (0, 24, -22)
camera.rotation = (45, 0, 0)

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), scale=2.2,
                      color=color.red, enabled=False)

def cell_to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

# ---------- Game ----------
class Game(Entity):
    def __init__(self):
        super().__init__()
        self.timer = 0.0
        self.new_game()

    def new_game(self):
        for e in getattr(self, 'snake', []):
            destroy(e)
        if getattr(self, 'food', None):
            destroy(self.food)
        self.snake = []
        mid = GRID // 2
        for i in range(3):
            self.add_segment(mid - i, mid, is_head=(i == 0))
        self.direction = Vec3(1, 0, 0)
        self.pending_dir = self.direction
        self.score = 0
        self.game_over = False
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def add_segment(self, x, z, is_head=False):
        e = Entity(model='cube', scale=(0.92, 0.92, 0.92),
                   position=cell_to_world(x, z),
                   color=color.lime if not is_head else color.rgb(0, 200, 0))
        self.snake.append(e)
        return e

    def occupied(self):
        return {(int(round(e.x + GRID / 2 - 0.5)), int(round(e.z + GRID / 2 - 0.5)))
                for e in self.snake}

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.occupied()]
        if not free:
            self.end_game()
            return
        fx, fz = random.choice(free)
        self.food_pos = (fx, fz)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=cell_to_world(fx, fz) + Vec3(0, 0.1, 0),
                           color=color.red, rotation_y=45)

    def set_direction(self, d):
        # prevent 180-degree reversal
        if Vec3.dot(d, self.direction) != -1:
            self.pending_dir = d

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[-1]
        hx, hz = int(round(head.x + GRID / 2 - 0.5)), int(round(head.z + GRID / 2 - 0.5))
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.z)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        eating = (nx, nz) == self.food_pos

        # self collision (tail cell frees up unless we grow)
        body_cells = [(int(round(e.x + GRID / 2 - 0.5)), int(round(e.z + GRID / 2 - 0.5)))
                      for e in self.snake]
        if not eating:
            body_cells = body_cells[:-1]
        if (nx, nz) in body_cells:
            self.end_game()
            return

        # move: add new head, drop tail if not eating
        self.add_segment(nx, nz, is_head=True)
        head.color = color.rgb(0, 160, 0)
        if not eating:
            tail = self.snake.pop(0)
            tail.color = color.lime
            destroy(tail)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.008)
            self.spawn_food()

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()
        # gentle food animation
        if self.food:
            self.food.rotation_y += 90 * time.dt
            self.food.y = 0.6 + sin(time.time * 4) * 0.15

game = Game()

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec3(1, 0, 0))
    elif key == 'r' and game.game_over:
        game.new_game()

app.run()
