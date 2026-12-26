import random
from ursina import *

# ----------------------------------------------------------------------
# Ursina 3D Snake
# ----------------------------------------------------------------------
app = Ursina()

GRID = 20
CELL = 1.0
GROUND_Y = -0.08
SNAKE_Y = 0.45
CAM_POS = (18, 15, 24)
CAM_ROT = (-36, -20)

# ----------------------------------------------------------------------
# Ground (20 x 20 checkerboard)
# ----------------------------------------------------------------------
ground = None

def build_ground():
    global ground
    children = []
    for x in range(GRID):
        for z in range(GRID):
            c = color.white if (x + z) % 2 == 0 else color.dark_gray
            children.append(Entity(
                model='cube',
                position=(x - GRID / 2 + 0.5, GROUND_Y, z - GRID / 2 + 0.5),
                scale=(CELL, 0.16, CELL),
                color=c,
                collider=None,
            ))
    ground = Entity(model='none', children=children)

# ----------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------
score_text = None

def set_ui(text, y=2.6, color=color.white, scale=2.2):
    global score_text
    if score_text:
        score_text.disable()
    score_text = Text(
        text=text, origin=(0, 0), position=(0, y),
        scale=scale, color=color, background=None, italic=True,
    )
    score_text.enable()

# ----------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------
class SnakeGame:
    def __init__(self):
        self.snake = []
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.speed = 8.0
        self.game_over = False
        self.won = False
        self.food_pos = None
        self.food = None
        self.snake_ents = []
        self.step_timer = 0
        build_ground()
        self.reset()
        self.setup_input()
        set_ui(f"Score: {self.score}")

    # ---------- reset / spawn ----------
    def reset(self):
        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.speed = 8.0
        self.game_over = False
        self.won = False
        self.food_pos = None
        self.food = None
        self.spawn_food()
        self.build_snake()
        self.build_food()
        set_ui(f"Score: {self.score}")

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.won = True
            self.game_over = True
            set_ui("You win!", color=color.lime, y=1.8)
            return
        self.food_pos = random.choice(free)

    # ---------- visuals ----------
    def build_snake(self):
        for e in self.snake_ents:
            e.disable()
        self.snake_ents.clear()
        self.snake_ents = []
        for i, (x, z) in enumerate(self.snake):
            e = Entity(
                model='cube',
                position=(x - GRID / 2 + 0.5, SNAKE_Y, z - GRID / 2 + 0.5),
                scale=(CELL, 0.75, CELL),
                color=color.lime if i == 0 else color.green,
                collider='box',
            )
            self.snake_ents.append(e)

    def build_food(self):
        if self.food:
            self.food.disable()
            self.food = None
        x, z = self.food_pos
        self.food = Entity(
            model='sphere',
            position=(x - GRID / 2 + 0.5, SNAKE_Y + 0.35, z - GRID / 2 + 0.5),
            scale=0.5,
            color=color.red,
            collider='sphere',
        )

    # ---------- input ----------
    def set_dir(self, d):
        if d == (-self.dir[0], -self.dir[1]):
            return
        self.pending = d

    def setup_input(self):
        def handle(key):
            if self.game_over:
                if key in ('r', 'space', 'enter'):
                    self.reset()
                    self.build_snake()
                    self.build_food()
                    set_ui(f"Score: {self.score}")
                return
            if key in ('left arrow', 'a'):
                self.set_dir((-1, 0))
            elif key in ('right arrow', 'd'):
                self.set_dir((1, 0))
            elif key in ('up arrow', 'w'):
                self.set_dir((0, 1))
            elif key in ('down arrow', 's'):
                self.set_dir((0, -1))
        self.input = handle

    # ---------- logic ----------
    def step(self):
        self.dir = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        # wall
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over = True
            set_ui("Game Over!", color=color.red, y=1.8)
            return

        new_head = (nx, nz)

        # self collision
        if new_head in self.snake:
            self.game_over = True
            set_ui("Game Over!", color=color.red, y=1.8)
            return

        growing = False
        self.snake.insert(0, new_head)
        if new_head == self.food_pos:
            growing = True
            self.score += 10
            self.speed = min(30.0, 8.0 + self.score / 50.0)
            set_ui(f"Score: {self.score}  Speed: {self.speed:.1f}")
        else:
            self.snake.pop()

        self.build_snake()
        if growing:
            self.build_food()

    def update(self):
        if self.game_over:
            return
        self.step_timer += time.delta_time
        if self.step_timer >= 1.0 / self.speed:
            self.step_timer = 0
            self.step()

# ----------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------
game = SnakeGame()

def update():
    game.update()

# camera
camera.position = CAM_POS
camera.rotation = CAM_ROT

# lighting
DirectionalLight()

app.run()
