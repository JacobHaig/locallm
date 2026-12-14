from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

# Camera looking down at an angle
camera.position = (0, 22, -20)
camera.rotation = (50, 0, 0)

# Board
Entity(model='cube', scale=(GRID * CELL, 0.2, GRID * CELL),
       position=(0, -0.1, 0), color=color.rgb(40, 90, 50),
       collider='box')

# Grid lines decoration
for i in range(GRID + 1):
    p = i * CELL - GRID * CELL / 2
    Entity(model='cube', scale=(GRID * CELL, 0.21, 0.03),
           position=(0, -0.09, p), color=color.rgb(60, 120, 70))
    Entity(model='cube', scale=(0.03, 0.21, GRID * CELL),
           position=(p, -0.09, 0), color=color.rgb(60, 120, 70))

# Walls
wall_color = color.rgb(120, 120, 130)
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 1, 1, 0.5), position=(0, 0.5,  half + 0.25), color=wall_color, collider='box')
Entity(model='cube', scale=(GRID * CELL + 1, 1, 0.5), position=(0, 0.5, -half - 0.25), color=wall_color, collider='box')
Entity(model='cube', scale=(0.5, 1, GRID * CELL + 1), position=( half + 0.25, 0.5, 0), color=wall_color, collider='box')
Entity(model='cube', scale=(0.5, 1, GRID * CELL + 1), position=(-half - 0.25, 0.5, 0), color=wall_color, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2,
                color=color.rgb(255, 80, 80))

class SnakeGame:
    def __init__(self):
        self.reset()

    def cell_to_world(self, c):
        x, y = c
        return ((x - GRID / 2 + 0.5) * CELL, 0.5, (y - GRID / 2 + 0.5) * CELL)

    def reset(self):
        # Clear old visuals
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.game_over = False
        self.score = 0
        self.speed_timer = 0.0
        self.base_interval = 0.25

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        for i, cell in enumerate(self.snake):
            col = color.rgb(0, 200, 80) if i == 0 else color.rgb(0, 150, 60)
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=self.cell_to_world(cell), color=col)
            self.entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        msg_text.text = ''

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.win_game()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=self.cell_to_world(self.food_cell),
                           color=color.rgb(230, 60, 60))
        self.entities.append(self.food)

    def interval(self):
        return max(0.08, self.base_interval - self.score * 0.01)

    def set_direction(self, d):
        # Prevent reversing directly into yourself
        if (d[0] + self.direction[0], d[1] + self.direction[1]) == (0, 0):
            return
        self.next_direction = d

    def step(self):
        if self.game_over:
            return
        self.direction = self.next_direction
        head = self.snake[0]
        new = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.end_game('Game Over! Press R to restart')
            return

        grow = (new == self.food_cell)
        body = self.snake if grow else self.snake[:-1]
        if new in body:
            self.end_game('Game Over! Press R to restart')
            return

        # Move: add head, possibly drop tail
        self.snake.insert(0, new)
        old_tail = self.entities.pop() if not grow else None

        # Reposition segment visuals
        for i, e in enumerate(self.entities):
            e.position = self.cell_to_world(self.snake[i])
        if not grow:
            destroy(old_tail)

        # Head color
        self.entities[0].color = color.rgb(0, 255, 120)

        if grow:
            # Add a new tail segment
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=self.cell_to_world(self.snake[-1]),
                       color=color.rgb(0, 150, 60))
            self.entities.append(e)
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()

    def end_game(self, message):
        self.game_over = True
        msg_text.text = message

    def win_game(self):
        self.game_over = True
        msg_text.text = 'You win! Press R to restart'

    def update(self, dt):
        if self.game_over:
            return
        self.speed_timer += dt
        if self.speed_timer >= self.interval():
            self.speed_timer = 0.0
            self.step()

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.reset()

def update(dt):
    game.update(dt)

app.run()
