from ursina import *
import random

GRID = 20


def cell_pos(cell):
    return Vec3(cell[0], 0.5, cell[1])


app = Ursina()
window.title = '3D Snake'
window.exit_visible = True

# camera looking down at the board from an angle
camera = Camera(position=(GRID / 2 - 0.5, 22, GRID / 2 - 0.5 - 18), rotation=(50, 0, 0))

# board
Entity(model='cube', scale=(GRID, 0.2, GRID),
       position=((GRID - 1) / 2, -0.1, (GRID - 1) / 2), color=color.dark_gray)

# decorative border walls
for pos, scale in [(((GRID - 1) / 2, 0.3, -1.5), (GRID + 3, 0.6, 1)),
                   (((GRID - 1) / 2, 0.3, GRID + 0.5), (GRID + 3, 0.6, 1)),
                   ((-1.5, 0.3, (GRID - 1) / 2), (1, 0.6, GRID + 1)),
                   ((GRID + 0.5, 0.3, (GRID - 1) / 2), (1, 0.6, GRID + 1))]:
    Entity(model='cube', scale=scale, position=pos, color=color.gray)

score_text = Text('', position=(-0.85, 0.45), scale=1.6, color=color.white)
game_over_text = Text('', position=(0, 0), scale=2.2, color=color.orange,
                      center=True, enabled=False)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.segments = []
        self.food = None
        self.food_cell = None
        self.dir = (0, 1)
        self.pending_dir = (0, 1)
        self.score = 0
        self.delay = 0.22
        self.acc = 0.0
        self.game_over = False
        self.new_game()

    def clear(self):
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.snake = []
        self.food = None
        self.food_cell = None

    def new_game(self):
        self.clear()
        mid = GRID // 2
        self.snake = [(mid, mid), (mid, mid - 1), (mid, mid - 2)]  # head first
        self.dir = (0, 1)
        self.pending_dir = (0, 1)
        for i, cell in enumerate(self.snake):
            self.segments.append(Entity(model='cube', origin_y=-0.5, scale=0.9,
                                        position=cell_pos(cell),
                                        color=color.lime if i == 0 else color.green))
        self.score = 0
        self.delay = 0.22
        self.acc = 0.0
        self.game_over = False
        game_over_text.enabled = False
        self.spawn_food()
        self.update_score()

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game(won=True)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', origin_y=-0.5, scale=0.7,
                           position=cell_pos(self.food_cell), color=color.red)

    def end_game(self, won=False):
        self.game_over = True
        game_over_text.text = ('YOU WIN!\n\nPress R to restart' if won
                               else 'GAME OVER\n\nPress R to restart')
        game_over_text.enabled = True

    def step(self):
        self.dir = self.pending_dir
        hx, hz = self.snake[0]
        dx, dz = self.dir
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game()

        eating = (nx, nz) == self.food_cell

        # self collision (tail cell will move away unless we grow)
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            return self.end_game()

        self.snake.insert(0, (nx, nz))
        self.segments.insert(0, Entity(model='cube', origin_y=-0.5, scale=0.9,
                                       position=cell_pos((nx, nz)), color=color.lime))

        if eating:
            self.score += 1
            self.delay = max(0.08, self.delay - 0.006)  # speed up gradually
            destroy(self.food)
            self.spawn_food()
            self.update_score()
        else:
            self.snake.pop()
            destroy(self.segments.pop())
            if len(self.segments) > 1:
                self.segments[1].color = color.green  # old head becomes body

    def update(self):
        if self.food and not self.game_over:
            self.food.rotation_y += time.dt * 90
        if self.game_over:
            return
        self.acc += time.dt
        if self.acc >= self.delay:
            self.acc = 0.0
            self.step()


game = Game()

DIR_KEYS = {'up arrow': (0, 1), 'w': (0, 1),
            'down arrow': (0, -1), 's': (0, -1),
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0)}


def input(key):
    if key == 'escape':
        application.quit()
        return
    if game.game_over:
        if key == 'r':
            game.new_game()
        return
    if key in DIR_KEYS:
        new_dir = DIR_KEYS[key]
        # ignore reversing into yourself
        if new_dir != (-game.dir[0], -game.dir[1]):
            game.pending_dir = new_dir


app.run()
