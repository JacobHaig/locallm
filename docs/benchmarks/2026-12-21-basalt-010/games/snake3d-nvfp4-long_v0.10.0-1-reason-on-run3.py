from ursina import *
import random
from collections import deque

GRID = 20

def cell_pos(x, z):
    return Vec3(x - (GRID - 1) / 2.0, 0.5, z - (GRID - 1) / 2.0)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

camera.position = (0, 21, -19)
camera.rotation = (49, 0, 0)

# Floor
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.rgb(45, 95, 45))

# Checker hint lines (thin dark strips) for grid feel
for i in range(GRID + 1):
    p = i - GRID / 2.0
    Entity(model='plane', scale=(0.04, 1, GRID), position=(p, 0.01, 0), color=color.rgba(0, 0, 0, 60))
    Entity(model='plane', scale=(GRID, 1, 0.04), position=(0, 0.01, p), color=color.rgba(0, 0, 0, 60))

# Walls
def wall(pos, scale):
    return Entity(model='cube', position=pos, scale=scale, color=color.rgb(90, 90, 105))

wall((0, 0.5,  GRID / 2 + 0.25), (GRID + 1, 1, 0.5))
wall((0, 0.5, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5))
wall(( GRID / 2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1))
wall((-GRID / 2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1))

score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.34), scale=1.1, color=color.gray)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      origin=(0, 0), position=(0, 0), scale=2.2,
                      color=color.rgb(255, 70, 70), enabled=False)

class Game:
    def __init__(self):
        self.entities = []
        self.acc = 0.0
        self.reset()

    def add_entity(self, **kwargs):
        e = Entity(**kwargs)
        self.entities.append(e)
        return e

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []

        # snake: list of (x, z), head first
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.turn_queue = deque()
        self.alive = True
        self.score = 0
        self.acc = 0.0
        self.eaten = 0

        # body entities (skip head, it gets its own look)
        self.body_entities = []
        for _ in self.snake[1:]:
            self.body_entities.append(self.add_entity(model='cube', scale=0.9,
                                                      color=color.rgb(30, 180, 80)))
        self.head = self.add_entity(model='cube', scale=0.95, color=color.rgb(120, 255, 140))

        self.food = self.add_entity(model='cube', scale=0.8, color=color.rgb(230, 60, 60))
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.enabled = False

    def interval(self):
        return max(0.07, 0.22 - self.eaten * 0.006)

    def speed_text_update(self):
        spd = 1.0 / self.interval()
        speed_text.text = f'Speed: {spd:.1f} cells/s'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.win()
            return
        self.food.position = cell_pos(*random.choice(free))

    def win(self):
        self.alive = False
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.color = color.rgb(255, 220, 80)
        game_over_text.enabled = True

    def queue_turn(self, d):
        last = self.turn_queue[-1] if self.turn_queue else self.direction
        if d == last:
            return
        if d[0] == -last[0] and d[1] == -last[1]:
            return  # no 180 degree turns
        if len(self.turn_queue) < 3:
            self.turn_queue.append(d)

    def die(self):
        self.alive = False
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.color = color.rgb(255, 70, 70)
        game_over_text.enabled = True

    def step(self):
        if self.turn_queue:
            self.direction = self.turn_queue.popleft()

        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        eating = (nx, nz) == self.food.position_xy_grid()

        # self collision (tail cell frees up if not eating)
        body_to_check = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body_to_check:
            self.die()
            return

        # move snake logically
        old_tail = self.snake[-1]
        self.snake.insert(0, (nx, nz))
        if not eating:
            self.snake.pop()

        # visuals
        self.head.position = cell_pos(nx, nz)
        if eating:
            self.score += 1
            self.eaten += 1
            score_text.text = f'Score: {self.score}'
            self.body_entities.append(self.add_entity(model='cube', scale=0.9,
                                                      color=color.rgb(30, 180, 80)))
            self.spawn_food()
            self.speed_text_update()
        else:
            # reposition all body segments to match snake list
            for i, seg in enumerate(self.body_entities):
                seg.position = cell_pos(*self.snake[i + 1])

    def update(self, dt):
        if not self.alive:
            return
        # food spin
        self.food.rotation_y += 90 * dt
        self.food.y = 0.6 + sin(time.real_time * 4) * 0.15

        self.acc += dt
        iv = self.interval()
        while self.acc >= iv and self.alive:
            self.acc -= iv
            self.step()

game = Game()
game.speed_text_update()

def on_key_down(key):
    if key == 'r':
        game.reset()
        game.speed_text_update()
        return
    if not game.alive:
        return
    if key in ('up_arrow', 'w'):
        game.queue_turn((0, 1))
    elif key in ('down_arrow', 's'):
        game.queue_turn((0, -1))
    elif key in ('left_arrow', 'a'):
        game.queue_turn((-1, 0))
    elif key in ('right_arrow', 'd'):
        game.queue_turn((1, 0))

def update():
    game.update(time.dt)

app.run()
