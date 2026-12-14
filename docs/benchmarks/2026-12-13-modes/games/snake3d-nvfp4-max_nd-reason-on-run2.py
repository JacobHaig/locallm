from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.borderless = False

camera.position = (0, 22, 16)
camera.rotation = (55, 0, 0)

# Board floor
floor = Entity(model='plane', scale=GRID, color=color.rgb(40, 90, 40),
               position=(0, -0.05, 0), texture_scale=(GRID, GRID))

# Checker pattern for readability
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=1, position=(x - (GRID - 1) / 2, 0, z - (GRID - 1) / 2),
                   color=color.rgb(50, 110, 50))

# Walls
wall_h = 1.2
for pos, scl in [((0, wall_h / 2, GRID / 2), (GRID + 0.5, wall_h, 0.25)),
                 ((0, wall_h / 2, -GRID / 2), (GRID + 0.5, wall_h, 0.25)),
                 ((GRID / 2, wall_h / 2, 0), (0.25, wall_h, GRID + 0.5)),
                 ((-GRID / 2, wall_h / 2, 0), (0.25, wall_h, GRID + 0.5))]:
    Entity(model='cube', scale=scl, position=pos, color=color.gray(0.25))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2.5, color=color.red)


def cell_to_world(cx, cz):
    return Vec3(cx - (GRID - 1) / 2, 0.5, cz - (GRID - 1) / 2)


class Snake:
    def __init__(self):
        self.entities = []
        mid = GRID // 2
        self.cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        for i, c in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            e = Entity(model='cube', scale=0.9, color=col, position=cell_to_world(*c))
            self.entities.append(e)
        self.direction = Vec2(1, 0)
        self.pending = self.direction
        self.grow = 0

    def head(self):
        return self.cells[0]

    def set_direction(self, d):
        if d.x == -self.direction.x and d.y == -self.direction.y:
            return  # no reversing
        self.pending = d

    def step(self):
        self.direction = self.pending
        hx, hz = self.head()
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)
        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            return 'wall'
        # self collision (tail cell will move away unless growing)
        check = self.cells[:-1] if self.grow == 0 else self.cells
        if (nx, nz) in check:
            return 'self'
        self.cells.insert(0, (nx, nz))
        if food and (nx, nz) == food.cell:
            self.grow += 1
            spawn_food()
            return 'ate'
        if self.grow > 0:
            self.grow -= 1
        else:
            self.cells.pop()
        return 'ok'

    def update_visuals(self):
        for i, (e, c) in enumerate(zip(self.entities, self.cells)):
            e.position = cell_to_world(*c)
            e.color = color.lime if i == 0 else color.green
        # add visual segments if we grew beyond current entities
        while len(self.entities) < len(self.cells):
            i = len(self.entities)
            e = Entity(model='cube', scale=0.9, color=color.green, position=cell_to_world(*self.cells[i]))
            self.entities.append(e)


def spawn_food():
    global food
    if food:
        destroy(food)
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in snake.cells]
    if not free:
        game_over('YOU WIN!')
        return
    cell = random.choice(free)
    food = Entity(model='cube', scale=0.8, color=color.red, position=cell_to_world(*cell))
    food.animation_offset = 0


snake = None
game_over_flag = False
score = 0
move_interval = 0.18
timer = 0.0
food = None


def reset():
    global snake, score, move_interval, timer, game_over_flag
    game_over_flag = False
    score = 0
    move_interval = 0.18
    timer = 0.0
    score_text.text = 'Score: 0'
    msg_text.text = ''
    if food:
        destroy(food)
        food = None
    if snake:
        for e in snake.entities:
            destroy(e)
    snake = Snake()
    spawn_food()


def game_over(reason):
    global game_over_flag
    game_over_flag = True
    msg_text.text = f'GAME OVER ({reason})\nScore: {score}\nPress R to restart'


def input(key):
    dirs = {
        'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
        'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
        'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
        'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
    }
    if key in dirs:
        if not game_over_flag:
            snake.set_direction(dirs[key])
    if key == 'r' and game_over_flag:
        reset()


def update():
    global timer, score, move_interval
    if game_over_flag:
        return
    timer += time.dt
    if timer >= move_interval:
        timer = 0.0
        result = snake.step()
        if result in ('wall', 'self'):
            game_over('hit wall' if result == 'wall' else 'hit yourself')
            return
        if result == 'ate':
            score += 1
            score_text.text = f'Score: {score}'
            # speed up gradually
            move_interval = max(0.06, 0.18 - score * 0.004)
        snake.update_visuals()


reset()
app.run()
