from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22      # seconds per step
MIN_INTERVAL = 0.07
SPEEDUP_PER_FOOD = 0.012

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -20)
camera.look_at(Vec3(0, 0, 0))

# --- board visuals ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 60, 35),
               position=(0, -0.01, 0))

for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(0.96, 0.02, 0.96),
                   color=color.rgb(45, 85, 50),
                   position=(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5))

wall_color = color.rgb(120, 120, 130)
for i in range(GRID):
    x = i - GRID / 2 + 0.5
    Entity(model='cube', scale=(1, 1, 0.4), color=wall_color, position=(x, 0.5, -GRID / 2 - 0.2))
    Entity(model='cube', scale=(1, 1, 0.4), color=wall_color, position=(x, 0.5, GRID / 2 + 0.2))
    Entity(model='cube', scale=(0.4, 1, 1), color=wall_color, position=(-GRID / 2 - 0.2, 0.5, x))
    Entity(model='cube', scale=(0.4, 1, 1), color=wall_color, position=(GRID / 2 + 0.2, 0.5, x))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5), background=True)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.1, color=color.gray,
                 origin=(-0.5, 0.5), background=True)
message_text = Text(text='', position=(0, 0.1), scale=2.2, color=color.red,
                    origin=(0, 0), background=True)


def cell_to_world(cell):
    x, z = cell
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
        self.food = None

        message_text.text = ''
        self.alive = True
        self.grow_pending = 0
        self.score = 0
        self.interval = BASE_INTERVAL
        self.accumulator = 0.0

        start = (GRID // 2, GRID // 2)
        self.snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
        self.direction = Vec2(1, 0)
        self.next_direction = Vec2(1, 0)

        for i, cell in enumerate(self.snake):
            color = color.rgb(0, 220, 60) if i == 0 else color.rgb(0, 160, 50)
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color,
                       position=cell_to_world(cell))
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'

    def free_cells(self):
        occupied = set(self.snake)
        return [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]

    def spawn_food(self):
        free = self.free_cells()
        if not free:
            self.game_over('You Win!')
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           color=color.rgb(230, 50, 50),
                           position=cell_to_world(cell))

    def set_direction(self, d):
        if len(self.snake) > 1 and d == -self.direction:
            return  # no 180-degree turns
        self.next_direction = Vec2(d)

    def step(self):
        self.direction = Vec2(self.next_direction)
        hx, hz = self.snake[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over('Game Over! Hit the wall.')
            return

        new_head = (nx, nz)
        will_grow = new_head == self.food

        # self collision (tail cell frees up unless we grow)
        body_to_check = self.snake if will_grow else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over('Game Over! Bit yourself.')
            return

        self.snake.insert(0, new_head)
        head_e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                        color=color.rgb(0, 220, 60), position=cell_to_world(new_head))
        self.snake_entities.insert(0, head_e)

        if will_grow:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            self.spawn_food()
        else:
            removed = self.snake.pop()
            old = self.snake_entities.pop()
            destroy(old)

        # recolor body
        for i, e in enumerate(self.snake_entities):
            e.color = color.rgb(0, 220, 60) if i == 0 else color.rgb(0, 160, 50)

    def game_over(self, msg):
        self.alive = False
        message_text.text = msg + '\nPress R to restart'
        message_text.color = color.red


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec2(0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec2(0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec2(-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec2(1, 0))
    elif key == 'r':
        game.reset()


def update():
    if game.alive:
        game.accumulator += time.dt
        while game.accumulator >= game.interval and game.alive:
            game.accumulator -= game.interval
            game.step()
    if game.food:
        game.food.y = 0.5 + sin(time.time() * 4) * 0.12
        game.food.rotation_y += time.dt * 90


app.run()
