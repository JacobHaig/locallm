from ursina import *
import random

GRID_SIZE = 20
HALF = GRID_SIZE // 2

def to_world(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 28, 40)

# Board
board = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.rgb(70, 75, 105), collider='box')

# Walls (visual border)
wall_color = color.rgb(95, 100, 130)
wall_defs = [
    ((0, 0.5, -HALF - 0.5), (GRID_SIZE + 2, 1, 1)),
    ((0, 0.5, HALF + 0.5), (GRID_SIZE + 2, 1, 1)),
    ((-HALF - 0.5, 0.5, 0), (1, 1, GRID_SIZE)),
    ((HALF + 0.5, 0.5, 0), (1, 1, GRID_SIZE)),
]
for pos, sc in wall_defs:
    Entity(model='cube', position=pos, scale=sc, color=wall_color, collider='box')

# Light
Entity(model=None, light_type='directional', rotation=(50, -30, 0))

# Camera: angled top-down view
camera.position = (0, 21, 22)
camera.look_at(Vec3(0, 0, -3))

# UI
score_text = Text(parent=camera.ui, position=(-0.85, 0.45), scale=1.5,
                  color=color.white, text='Score: 0')
msg_text = Text(parent=camera.ui, origin=(0, 0), position=(0, 0.05),
                scale=2, color=color.red, text='')


class SnakeGame:
    def __init__(self):
        self.entities = []
        self.food = None
        self.food_pos = None
        self.cells = []
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.direction = (1, 0)
        self.queue = []
        self.interval = 0.25
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities.clear()
        if self.food:
            destroy(self.food)
            self.food = None
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.direction = (1, 0)
        self.queue = []
        self.interval = 0.25
        start = (HALF, HALF)
        self.cells = [(start[0], start[1]),
                      (start[0] - 1, start[1]),
                      (start[0] - 2, start[1])]
        for i, c in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            self.entities.append(Entity(model='cube', position=to_world(c),
                                        scale=0.95, color=col))
        self.spawn_food()
        score_text.text = 'Score: 0'
        msg_text.text = ''

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end('You Win! Press R to restart.')
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', position=to_world(self.food_pos),
                           scale=0.8, color=color.rgb(230, 60, 60))

    def queue_direction(self, d):
        if self.game_over:
            return
        last = self.queue[-1] if self.queue else self.direction
        if d == last or d == (-last[0], -last[1]):
            return
        if len(self.queue) < 3:
            self.queue.append(d)

    def end(self, msg):
        self.game_over = True
        msg_text.text = msg

    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # Wall collision
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end('Game Over! Press R to restart.')
            return

        eating = ((nx, nz) == self.food_pos)
        # Tail moves away this step unless we grow
        collision_cells = self.cells if eating else self.cells[:-1]
        if (nx, nz) in collision_cells:
            self.end('Game Over! Press R to restart.')
            return

        self.cells.insert(0, (nx, nz))
        head = Entity(model='cube', position=to_world((nx, nz)),
                      scale=0.95, color=color.lime)
        self.entities.append(head)

        if not eating:
            tail = self.entities.pop()
            destroy(tail)
            if len(self.entities) >= 2:
                self.entities[-2].color = color.green
        else:
            if len(self.entities) >= 2:
                self.entities[-2].color = color.green
            self.score += 1
            self.interval = max(0.07, 0.25 - self.score * 0.007)
            score_text.text = 'Score: {}'.format(self.score)
            destroy(self.food)
            self.food = None
            self.spawn_food()

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()
        if self.food and not self.game_over:
            self.food.rotation_y += time.dt * 120
            self.food.position.y = 0.6 + sin(time.real_time * 5) * 0.15


game = SnakeGame()

DIRS = {
    'w': (0, -1), 's': (0, 1), 'a': (-1, 0), 'd': (1, 0),
    'up arrow': (0, -1), 'down arrow': (0, 1),
    'left arrow': (-1, 0), 'right arrow': (1, 0),
}


def update():
    game.update()


def input(key):
    if key == 'r':
        game.reset()
    elif key in DIRS:
        game.queue_direction(DIRS[key])


app.run()
