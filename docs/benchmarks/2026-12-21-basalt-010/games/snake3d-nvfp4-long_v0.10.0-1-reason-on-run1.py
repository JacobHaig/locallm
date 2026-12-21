from ursina import *
import random

GRID = 20


def grid_to_world(col, row):
    return Vec3(col - (GRID - 1) / 2.0, 0, row - (GRID - 1) / 2.0)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# --- Scene / Camera ---
camera.position = (0, 24, -20)
camera.rotation_x = 55
camera.fov = 60

Entity(model='cube', scale=(GRID + 0.4, 0.2, GRID + 0.4),
       position=(0, -0.6, 0), color=color.rgb(35, 85, 40))

# decorative border walls
wall_color = color.rgb(120, 120, 130)
half = GRID / 2.0
Entity(model='cube', scale=(GRID + 1, 0.8, 0.5), position=(0, -0.1,  half + 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 0.8, 0.5), position=(0, -0.1, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 0.8, GRID + 1), position=( half + 0.25, -0.1, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 0.8, GRID + 1), position=(-half - 0.25, -0.1, 0), color=wall_color)

Direction = Vec2


class Game:
    def __init__(self):
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.message = Text(text='', position=(0, 0), origin=(0, 0),
                            scale=3, color=color.red)
        self.snake_entities = []
        self.food = None
        self.new_game()

    def make_snake_entity(self, col, row, is_head=False):
        e = Entity(model='cube',
                   scale=0.9,
                   color=color.lime if is_head else color.green,
                   position=grid_to_world(col, row))
        self.snake_entities.append(e)
        return e

    def new_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food:
            destroy(self.food)
            self.food = None

        # head first, moving toward +x (right)
        self.snake = [(10, 10), (9, 10), (8, 10)]
        for i, (c, r) in enumerate(self.snake):
            self.make_snake_entity(c, r, is_head=(i == 0))

        self.direction = Direction(1, 0)
        self.pending = None
        self.score = 0
        self.interval = 0.25
        self.timer = 0.0
        self.alive = True
        self.message.text = ''
        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(c, r) for c in range(GRID) for r in range(GRID)
                if (c, r) not in self.snake]
        if not free:
            self.win()
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food = Entity(model='cube', scale=0.85,
                           color=color.red,
                           position=grid_to_world(*cell))

    def set_direction(self, d):
        if not self.alive:
            return
        current = self.pending if self.pending else self.direction
        if d.x == -current.x and d.y == -current.y:
            return  # no reversing
        self.pending = d

    def step(self):
        if self.pending:
            self.direction = self.pending
            self.pending = None

        head = self.snake[0]
        new_head = (head[0] + self.direction.x, head[1] + self.direction.y)

        # wall collision
        c, r = new_head
        if c < 0 or c >= GRID or r < 0 or r >= GRID:
            self.game_over()
            return

        # self collision (tail cell will move away unless we grow this step)
        body_to_check = self.snake[:-1] if new_head != self.food_cell else self.snake
        if new_head in body_to_check:
            self.game_over()
            return

        eating = (new_head == self.food_cell)

        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            # speed increases gradually
            self.interval = max(0.07, self.interval * 0.95)
            if self.food:
                destroy(self.food)
                self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        # keep entities matched to snake cells
        while len(self.snake_entities) < len(self.snake):
            c, r = self.snake[-1]
            e = Entity(model='cube', scale=0.9, color=color.green,
                       position=grid_to_world(c, r))
            self.snake_entities.append(e)
        for i, e in enumerate(self.snake_entities):
            c, r = self.snake[i]
            e.position = grid_to_world(c, r)
            e.color = color.lime if i == 0 else color.green

    def game_over(self):
        self.alive = False
        self.message.text = 'GAME OVER\nPress R to restart'
        self.message.color = color.red

    def win(self):
        self.alive = False
        self.message.text = 'YOU WIN!\nPress R to restart'
        self.message.color = color.gold

    def update(self):
        if not self.alive:
            return
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.rotation_x += time.dt * 60
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


game = Game()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Direction(0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Direction(0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction(-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction(1, 0))
    elif key == 'r':
        game.new_game()


app.run()
