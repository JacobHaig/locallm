from ursina import *

GRID = 20

def grid_to_world(i, j):
    return Vec3(i - (GRID - 1) / 2, 0.5, j - (GRID - 1) / 2)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 28, 35)

camera.position = (0, 22, -18)
camera.rotation_x = 52

DirectionalLight(rotation=(50, -30, 10))

# ---------- board ----------
Entity(model='plane', scale=(GRID, GRID, 1), position=(0, 0, 0),
       color=color.rgb(55, 85, 55))

# grid lines
for i in range(GRID + 1):
    x = i - GRID / 2
    Entity(model='line', points=[Vec3(x, 0.02, -GRID / 2), Vec3(x, 0.02, GRID / 2)],
           color=color.rgba(255, 255, 255, 40), thickness=1)
    Entity(model='line', points=[Vec3(-GRID / 2, 0.02, x), Vec3(GRID / 2, 0.02, x)],
           color=color.rgba(255, 255, 255, 40), thickness=1)

# walls
wall_color = color.rgb(200, 90, 90)
Entity(model='cube', scale=(0.5, 1.2, GRID + 0.5), position=(-GRID / 2 - 0.25, 0.6, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1.2, GRID + 0.5), position=(GRID / 2 + 0.25, 0.6, 0), color=wall_color)
Entity(model='cube', scale=(GRID + 0.5, 1.2, 0.5), position=(0, 0.6, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 0.5, 1.2, 0.5), position=(0, 0.6, GRID / 2 + 0.25), color=wall_color)

# ---------- game ----------
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.4, color=color.white)
        self.game_over_text = Text(text='GAME OVER  -  press R to restart',
                                   position=(0, 0), scale=1.8,
                                   color=color.red, anchor_center=True,
                                   enabled=False)
        self.food = Entity(model='cube', scale=0.75, color=color.rgb(255, 200, 40))
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        self.cells = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.score_text.text = 'Score: 0'
        self.game_over_text.enabled = False
        self.spawn_food()
        self.refresh_entities()

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.cells]
        if not free:
            self.game_over = True
            self.game_over_text.enabled = True
            self.game_over_text.text = 'YOU WIN!'
            return
        self.food_pos = random.choice(free)
        self.food.position = grid_to_world(*self.food_pos)

    def steer(self, d):
        if self.game_over:
            return
        cur = self.direction
        if d == (-cur[0], -cur[1]):
            return  # can't reverse
        if d == self.pending:
            return
        self.pending = d

    def step(self):
        self.direction = self.pending
        hi, hj = self.cells[0]
        ni, nj = hi + self.direction[0], hj + self.direction[1]

        if not (0 <= ni < GRID and 0 <= nj < GRID) or (ni, nj) in self.cells:
            self.game_over = True
            self.game_over_text.enabled = True
            return

        self.cells.insert(0, (ni, nj))
        if (ni, nj) == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()   # keep tail -> snake grows
        else:
            self.cells.pop()
        self.refresh_entities()

    def refresh_entities(self):
        while len(self.snake_entities) < len(self.cells):
            idx = len(self.snake_entities)
            e = Entity(model='cube', scale=0.9,
                       color=color.green if idx == 0 else color.lime)
            self.snake_entities.append(e)
        while len(self.snake_entities) > len(self.cells):
            destroy(self.snake_entities.pop())
        for e, cell in zip(self.snake_entities, self.cells):
            e.position = grid_to_world(*cell)

game = SnakeGame()

# ---------- input ----------
def on_key_press(key, modifiers):
    if key in ('w', 'up arrow'):
        game.steer((0, 1))
    elif key in ('s', 'down arrow'):
        game.steer((0, -1))
    elif key in ('a', 'left arrow'):
        game.steer((-1, 0))
    elif key in ('d', 'right arrow'):
        game.steer((1, 0))
    elif key == 'r':
        game.reset()

# ---------- main loop ----------
def update():
    game.timer += time.dt
    if not game.game_over:
        interval = max(0.07, 0.22 - 0.006 * game.score)  # speed increases
        if game.timer >= interval:
            game.timer = 0.0
            game.step()
    game.food.rotation_y += time.dt * 120
    game.food.scale = 0.75 + 0.1 * abs(sin(time.time() * 4))

app.run()
