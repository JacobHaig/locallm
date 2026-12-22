from ursina import *
import random

GRID = 20
SPEED_START = 5.0     # steps per second
SPEED_MAX = 12.0
SPEED_GAIN = 0.25     # speed increase per food eaten

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(40, 60, 90)

# ---------------- Board & walls ----------------
board = Entity(model='plane', scale=(GRID, GRID, 1), rotation=(90, 0, 0),
               color=color.rgb(70, 90, 70))

wall_color = color.rgb(120, 85, 60)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(GRID / 2 + 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 2), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_color)

# ---------------- Camera ----------------
camera.position = (0, 19, -15)
camera.rotation_x = 52

score_text = Text(text='Score: 0', position=(-0.85, 0.43), scale=1.6, color=color.white)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.seg_entities = []
        self.food = None
        self.food_entity = None
        self.over_text = None
        self.start_game()

    def cell_pos(self, x, z):
        return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

    def start_game(self):
        # clean up previous round
        for e in self.seg_entities:
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)
        if self.over_text:
            destroy(self.over_text)
        self.seg_entities = []

        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.dir = (1, 0)
        self.queue = []
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.timer = 0.0

        score_text.text = 'Score: 0'

        for i, (x, z) in enumerate(self.snake):
            seg = Entity(model='cube', scale=(0.92, 0.92, 0.92),
                         color=color.lime if i == 0 else color.green,
                         position=self.cell_pos(x, z))
            self.seg_entities.append(seg)

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  color=color.red,
                                  position=self.cell_pos(*self.food))

    def turn(self, d):
        last = self.queue[-1] if self.queue else self.dir
        if (d[0] == -last[0] and d[1] == -last[1]) or d == last:
            return
        if len(self.queue) < 2:
            self.queue.append(d)

    def step(self):
        if self.queue:
            self.dir = self.queue.pop(0)

        hx, hz = self.snake[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.lose()
            return

        eating = (nx, nz) == self.food
        # if not eating, the tail cell will be vacated, so exclude it
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            self.lose()
            return

        self.snake.insert(0, (nx, nz))
        head = Entity(model='cube', scale=(0.92, 0.92, 0.92),
                      color=color.lime, position=self.cell_pos(nx, nz))
        self.seg_entities.append(head)

        if eating:
            self.score += 1
            self.speed = min(self.speed + SPEED_GAIN, SPEED_MAX)
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            old = self.snake.pop()
            destroy(self.seg_entities.pop())

    def lose(self):
        self.game_over = True
        self.over_text = Text(text='GAME OVER\nPress R to restart',
                              origin=(0, 0), position=(0, 0), scale=2.2,
                              color=color.red)

    def win(self):
        self.game_over = True
        self.over_text = Text(text='YOU WIN!\nPress R to restart',
                              origin=(0, 0), position=(0, 0), scale=2.2,
                              color=color.gold)

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        interval = 1.0 / self.speed
        while self.timer >= interval and not self.game_over:
            self.timer -= interval
            self.step()

    def input(self, key):
        if key in ('up', 'w'):
            self.turn((0, 1))
        elif key in ('down', 's'):
            self.turn((0, -1))
        elif key in ('left', 'a'):
            self.turn((-1, 0))
        elif key in ('right', 'd'):
            self.turn((1, 0))
        elif key == 'r':
            self.start_game()


game = SnakeGame()

app.run()
