from ursina import *
import random
import math

GRID = 20
BASE_DELAY = 0.22
MIN_DELAY = 0.07

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# Light
DirectionalLight(rotation=(50, -30, 0))

# Camera looking down at the board from an angle
camera.position = (0, 22, -17)
camera.rotation = (-55, 0, 0)

# Board / floor
floor = Entity(model='cube', position=(0, -0.25, 0), scale=(GRID + 2, 0.5, GRID + 2),
               color=color.rgb(30, 80, 45))

# Grid lines
for i in range(GRID + 1):
    off = i - GRID / 2
    Entity(model='cube', position=(off, 0.01, 0), scale=(0.03, 0.02, GRID),
           color=color.rgba(255, 255, 255, 60))
    Entity(model='cube', position=(0, 0.01, off), scale=(GRID, 0.02, 0.03),
           color=color.rgba(255, 255, 255, 60))

# Walls
wc = color.rgb(70, 70, 110)
Entity(model='cube', position=(0, 0.5,  GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wc)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wc)
Entity(model='cube', position=( GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID), color=wc)
Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID), color=wc)

# UI
score_text = Text('Score: 0', position=(-0.87, 0.45), scale=1.6, parent=camera.ui)
Text('Arrows / WASD to steer  -  R to restart',
     origin=(0, 0), position=(0, -0.46), scale=1.1,
     color=color.rgba(255, 255, 255, 180), parent=camera.ui)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.step_timer = 0.0
        self.body = []
        self.food = None
        self.food_entity = Entity(model='cube', scale=0.8, color=color.red)
        self.game_over_text = None
        self.reset()

    def cell_pos(self, c):
        return Vec3(c[0] - GRID / 2 + 0.5, 0.5, c[1] - GRID / 2 + 0.5)

    def reset(self):
        for e in self.body:
            destroy(e)
        self.body = []
        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.step_timer = 0.0
        score_text.text = 'Score: 0'
        if self.game_over_text:
            destroy(self.game_over_text)
            self.game_over_text = None
        self.spawn_food()
        self.sync_body()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if free:
            self.food = random.choice(free)
            self.food_entity.position = self.cell_pos(self.food)
            self.food_entity.enabled = True
        else:
            self.food = None
            self.food_entity.enabled = False
            self.end_game()

    def sync_body(self):
        while len(self.body) < len(self.snake):
            self.body.append(Entity(model='cube', scale=0.9))
        for i, (e, cell) in enumerate(zip(self.body, self.snake)):
            e.position = self.cell_pos(cell)
            e.color = color.rgb(140, 255, 140) if i == 0 else color.green

    def set_direction(self, d):
        if (d[0] + self.direction[0], d[1] + self.direction[1]) != (0, 0):
            self.direction = d

    def step(self):
        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz
        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake:
            self.end_game()
            return
        self.snake.insert(0, (nx, nz))
        if (nx, nz) == self.food:
            self.score += 1
            score_text.text = 'Score: {0}'.format(self.score)
            self.spawn_food()
        else:
            self.snake.pop()
        self.sync_body()

    def end_game(self):
        if self.game_over:
            return
        self.game_over = True
        self.game_over_text = Text('Game Over!\nPress R to restart',
                                   origin=(0, 0), position=(0, 0.1), scale=2.2,
                                   color=color.orange, parent=camera.ui)

    def update(self):
        if self.food_entity.enabled:
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.5 + math.sin(time.time() * 4) * 0.15
        if self.game_over:
            return
        delay = max(MIN_DELAY, BASE_DELAY - self.score * 0.006)
        self.step_timer += time.dt
        if self.step_timer >= delay:
            self.step_timer = 0.0
            self.step()


game = SnakeGame()

DIRECTIONS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def on_key_press(key, modifiers):
    if key == 'r':
        game.reset()
        return
    if game.game_over:
        return
    if key in DIRECTIONS:
        game.set_direction(DIRECTIONS[key])


app.run()
