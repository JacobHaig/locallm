from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Camera ----------------
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

# ---------------- Board ----------------
floor = Entity(
    model='plane',
    scale=GRID,
    position=(0, 0, 0),
    texture='grid',
    texture_scale=(GRID, GRID),
    color=color.dark_gray,
    double_sided=True
)

# walls around the border
wall_h = 0.8
wall_mat = color.gray
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2,  GRID / 2 + 0.25), color=wall_mat)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2, -GRID / 2 - 0.25), color=wall_mat)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=( GRID / 2 + 0.25, wall_h / 2, 0), color=wall_mat)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-GRID / 2 - 0.25, wall_h / 2, 0), color=wall_mat)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin=(0, 0), scale=2.5, color=color.red)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.2, color=color.light_gray)


def cell_to_world(p):
    return ((p[0] - (GRID - 1) / 2.0) * CELL, 0.5, (p[1] - (GRID - 1) / 2.0) * CELL)


# ---------------- Game state ----------------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        # clear old snake / food entities
        for e in self.snake_entities + [self.food_entity]:
            if e is not None:
                destroy(e)
        self.snake_entities = []
        self.food_entity = None

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec3(1, 0, 0)
        self.pending_dir = self.direction
        self.score = 0
        self.interval = 0.20
        self.timer = 0.0
        self.alive = True

        game_over_text.text = ''
        score_text.text = 'Score: 0'

        self.spawn_food()
        self.rebuild_visuals()

    def rebuild_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, pos in enumerate(self.snake):
            if i == 0:
                e = Entity(model='cube', scale=0.95, position=cell_to_world(pos), color=color.green)
            else:
                shade = max(0.25, 0.8 - i * 0.03)
                e = Entity(model='cube', scale=0.85, position=cell_to_world(pos),
                           color=color.lerp(color.green, color.dark_green, i / max(1, len(self.snake))))
            self.snake_entities.append(e)

    def free_cells(self):
        occupied = set(self.snake)
        return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.win()
            return
        pos = random.choice(cells)
        if self.food_entity is not None:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=0.8, position=cell_to_world(pos),
                                  color=color.red)
        self.food.pos = self.food_entity.position
        self.food_cell = pos

    def update_visuals(self):
        for i, pos in enumerate(self.snake):
            self.snake_entities[i].position = cell_to_world(pos)
            if i == 0:
                self.snake_entities[i].rotation.y = time.time() * 2  # little head spin flair

    def grow_visual(self):
        e = Entity(model='cube', scale=0.85, position=cell_to_world(self.snake[-1]),
                   color=color.dark_green)
        self.snake_entities.append(e)

    def game_over(self):
        self.alive = False
        game_over_text.text = 'GAME OVER  -  press R to restart'
        score_text.text = f'Score: {self.score}'

    def win(self):
        self.alive = False
        game_over_text.text = 'YOU WIN!  -  press R to restart'

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # wall collision
        nx, nz = new_head
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over()
            return

        eating = (new_head == self.food_cell)
        # self collision (tail cell frees up unless growing)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over()
            return

        self.snake.insert(0, new_head)

        if eating:
            self.grow_visual()
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.06, 0.20 - self.score * 0.004)
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()


game = Game()

# ---------------- Input ----------------
def input(key):
    if key in ('up arrow', 'w'):
        if game.direction != Vec3(0, 0, -1):
            game.pending_dir = Vec3(0, 0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != Vec3(0, 0, 1):
            game.pending_dir = Vec3(0, 0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != Vec3(1, 0, 0):
            game.pending_dir = Vec3(-1, 0, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != Vec3(-1, 0, 0):
            game.pending_dir = Vec3(1, 0, 0)
    elif key == 'r':
        game.reset()


# ---------------- Main loop ----------------
def update():
    if not game.alive:
        return
    game.timer += time.dt
    while game.timer >= game.interval and game.alive:
        game.timer -= game.interval
        game.step()
    # gentle food bob
    if game.food_entity is not None:
        game.food_entity.y = 0.5 + abs(sin(time.time() * 4)) * 0.25
        game.food_entity.rotation.y = time.time() * 90

app.run()
