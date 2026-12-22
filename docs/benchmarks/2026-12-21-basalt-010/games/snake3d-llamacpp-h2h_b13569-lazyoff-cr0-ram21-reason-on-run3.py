from ursina import *
import random

GRID = 20

app = Ursina()
window.border_color = color.black
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background.color = color.rgb(15, 15, 25)

cam = Camera(position=(0, 26, -24), rotation_x=52)

floor = Entity(model='square', scale=GRID, rotation_x=90,
               color=color.rgb(35, 40, 60), double_sided=True)

# simple grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='square', scale=(GRID, 0.02), rotation_x=90,
           position=(0, 0.01, p), color=color.rgb(60, 65, 90), double_sided=True)
    Entity(model='square', scale=(0.02, GRID), rotation_x=90,
           position=(p, 0.01, 0), color=color.rgb(60, 65, 90), double_sided=True)

# walls
wall_color = color.rgb(90, 90, 120)
half = GRID / 2
walls = [
    ((0, 0.5, -half - 0.25), (GRID + 1, 1, 0.5)),
    ((0, 0.5, half + 0.25), (GRID + 1, 1, 0.5)),
    ((-half - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
    ((half + 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
]
for pos, scl in walls:
    Entity(model='cube', position=pos, scale=scl, color=wall_color, collider=None)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='WASD / Arrows to steer    R to restart',
                 position=(-0.85, -0.45), scale=1.0, color=color.gray)
game_over_text = Text(text='GAME OVER', position=(0, 0.15), scale=4,
                      color=color.red, origin=(0, 0), enabled=False)
game_over_sub = Text(text='Press R to restart', position=(0, -0.1), scale=1.6,
                     color=color.white, origin=(0, 0), enabled=False)


def cell_to_world(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)


def opposite(a, b):
    return a[0] == -b[0] and a[1] == -b[1]


class Game:
    def __init__(self):
        self.entities = []
        self.food = None
        self.reset()

    def make_segment(self, is_head):
        e = Entity(model='cube', scale=0.9,
                   color=color.lime if is_head else color.rgb(40, 200, 80))
        return e

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        for i, cell in enumerate(self.snake):
            e = self.make_segment(i == 0)
            e.position = cell_to_world(cell)
            self.entities.append(e)
        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        game_over_sub.enabled = False

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.trigger_game_over()
            return
        cell = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.food_cell = cell
        self.food.position = cell_to_world(cell)

    def turn(self, d):
        if not opposite(d, self.direction) and not opposite(d, self.pending):
            self.pending = d

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.enabled = True
        game_over_sub.enabled = True

    def speed_interval(self):
        return max(0.06, 0.20 - self.score * 0.005)

    def step(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        new_head = (hx + self.direction[0], hz + self.direction[1])

        # wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.trigger_game_over()
            return

        ate = (new_head == self.food_cell)

        # self collision (tail cell vacates unless growing)
        body = self.snake if ate else self.snake[:-1]
        if new_head in body:
            self.trigger_game_over()
            return

        # move head entity
        head = self.entities[0]
        head.position = cell_to_world(new_head)
        self.entities.insert(0, head)
        self.snake.insert(0, new_head)

        if ate:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            e = self.make_segment(False)
            e.position = cell_to_world(self.snake[-1])
            self.entities.append(e)
            self.spawn_food()
        else:
            tail = self.entities.pop()
            destroy(tail)
            self.snake.pop()


game = Game()


def update():
    if game.food is not None and not game.game_over:
        game.food.y = 0.5 + sin(time.time() * 5) * 0.12
        game.food.rotation_y += time.dt * 90

    if game.game_over:
        return

    game.timer += time.dt
    while game.timer >= game.speed_interval():
        game.timer -= game.speed_interval()
        game.step()
        if game.game_over:
            break


def input(key):
    if key in ('up arrow', 'w'):
        game.turn((0, 1))
    elif key in ('down arrow', 's'):
        game.turn((0, -1))
    elif key in ('left arrow', 'a'):
        game.turn((-1, 0))
    elif key in ('right arrow', 'd'):
        game.turn((1, 0))
    elif key == 'r':
        game.reset()


app.run()
