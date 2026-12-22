from ursina import *
import random

GRID = 20


def grid_pos(x, z):
    """Convert grid coordinates to world position (board centered at origin)."""
    return Vec3(x - GRID / 2 + 0.5, 0.45, z - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 30)

# ---------------- Camera (looking down at an angle) ----------------
camera.position = (0, 21, 21)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# ---------------- Lighting ----------------
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(60, 60, 80))

# ---------------- Board ----------------
floor = Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25,
               color=color.rgb(46, 110, 60),
               texture='checkerboard', texture_scale=(GRID // 2, GRID // 2))

wall_color = color.rgb(130, 130, 165)
t = 1.0  # wall thickness
for pos, sc in [
    ((0, 0.5, -(GRID + t) / 2), (GRID + 2 * t, 1.5, t)),
    ((0, 0.5,  (GRID + t) / 2), (GRID + 2 * t, 1.5, t)),
    ((-(GRID + t) / 2, 0.5, 0), (t, 1.5, GRID + 2 * t)),
    (( (GRID + t) / 2, 0.5, 0), (t, 1.5, GRID + 2 * t)),
]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white)
game_over_text = Text(text='GAME OVER\n\nPress  R  to restart',
                      position=(0, 0), scale=2.2, color=color.red,
                      origin=(0, 0), enabled=False)


# ---------------- Snake ----------------
class Snake:
    def __init__(self, food_xy):
        self.food_xy = food_xy
        self.dir = Vec3(1, 0, 0)
        self.queue = []
        self.body = []      # list of (x, z), head at index 0
        self.entities = []  # parallel list of cube entities, head at index 0
        start = GRID // 2
        for i in range(3):
            self.add_segment(start - i, start)

    def add_segment(self, x, z):
        e = Entity(model='cube', position=grid_pos(x, z), scale=0.92,
                   color=color.green)
        if self.entities:
            self.entities[0].color = color.rgb(70, 225, 100)
            self.entities.insert(0, e)
        else:
            self.entities.append(e)
        self.body.insert(0, (x, z))

    def turn(self, d):
        last = self.queue[-1] if self.queue else self.dir
        # ignore reversal, cap queue length
        if d.x == -last.x and d.z == -last.z:
            return
        if len(self.queue) < 2:
            self.queue.append(d)

    def step(self):
        """Move one cell. Returns 'dead', 'eat' or 'ok'."""
        if self.queue:
            self.dir = self.queue.pop(0)
        hx, hz = self.body[0]
        nx, nz = hx + int(self.dir.x), hz + int(self.dir.z)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return 'dead'

        eating = (self.food_xy == (nx, nz))
        # when not eating, the tail cell frees up this turn
        cells = set(self.body) if eating else set(self.body[:-1])
        if (nx, nz) in cells:
            return 'dead'

        self.add_segment(nx, nz)
        if not eating:
            self.body.pop()
            destroy(self.entities.pop())
        return 'eat' if eating else 'ok'


# ---------------- Game ----------------
class Game:
    def __init__(self):
        self.snake = None
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.food = None
        self.reset()

    def reset(self):
        if self.food:
            destroy(self.food)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.snake = Snake(self.spawn_food())

    def spawn_food(self):
        occupied = set(self.snake.body)
        free = [(x, z) for x in range(GRID)
                      for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return (0, 0)
        fx, fz = random.choice(free)
        self.food = Entity(model='cube', position=grid_pos(fx, fz),
                           scale=0.7, color=color.red)
        return (fx, fz)

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        if self.food:
            destroy(self.food)
            self.food = None

    def move(self):
        result = self.snake.step()
        if result == 'dead':
            self.end_game()
            return
        if result == 'eat':
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.snake.food_xy = self.spawn_food()

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        # steering: arrows + WASD
        if held_keys['up arrow'] or held_keys['w']:
            self.snake.turn(Vec3(0, 0, -1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.snake.turn(Vec3(0, 0, 1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.snake.turn(Vec3(-1, 0, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.snake.turn(Vec3(1, 0, 0))

        # animate food
        if self.food:
            self.food.y = 0.45 + sin(time.real_time * 5) * 0.12
            self.food.rotation_y += time.dt * 120

        # step-by-step movement with gradually increasing speed
        self.timer += time.dt
        delay = max(0.07, 0.25 - self.score * 0.008)
        if self.timer >= delay:
            self.timer = 0.0
            self.move()


game = Game()


def update():
    game.update()


def input(key):
    if key == 'escape':
        application.quit()


app.run()
