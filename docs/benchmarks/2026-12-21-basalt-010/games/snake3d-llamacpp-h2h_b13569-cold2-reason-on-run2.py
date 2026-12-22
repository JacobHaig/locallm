from ursina import *
import random

GRID = 20


def world_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        # board
        Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               color=color.from_hex('#2d6a4f'))
        Entity(model='plane', scale=(GRID + 8, 1, GRID + 8), y=-0.02,
               color=color.from_hex('#1b4332'))
        wall_color = color.from_hex('#8d6e63')
        Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5),
               scale=(GRID + 2, 1, 1), color=wall_color)
        Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.5),
               scale=(GRID + 2, 1, 1), color=wall_color)
        Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0),
               scale=(1, 1, GRID + 2), color=wall_color)
        Entity(model='cube', position=(GRID / 2 + 0.5, 0.5, 0),
               scale=(1, 1, GRID + 2), color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.gold)
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food is not None:
            destroy(self.food)
        if self.game_over_text is not None:
            destroy(self.game_over_text)

        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.snake_entities = []
        self.direction = (0, -1)
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.game_over = False
        self.game_over_text = None
        self.food = None
        self.food_pos = None
        self.timer = 0.0

        for i, (x, z) in enumerate(self.snake):
            self.add_segment(x, z, head=(i == 0))
        self.spawn_food()

    def add_segment(self, x, z, head=False):
        e = Entity(model='cube', scale=0.9, position=world_pos(x, z),
                   color=color.lime if head else color.green)
        self.snake_entities.append(e)
        return e

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game('YOU WIN!\nPress R to restart', color.lime)
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=world_pos(*self.food_pos),
                           color=color.red)

    def end_game(self, message, text_color):
        self.game_over = True
        self.game_over_text = Text(text=message, origin=(0, 0),
                                   position=(0, 0.05), scale=2.5,
                                   color=text_color)

    def tick(self):
        cur = self.direction
        candidate = None
        if held_keys['up'] or held_keys['w']:
            candidate = (0, 1)
        elif held_keys['down'] or held_keys['s']:
            candidate = (0, -1)
        elif held_keys['left'] or held_keys['a']:
            candidate = (-1, 0)
        elif held_keys['right'] or held_keys['d']:
            candidate = (1, 0)

        if candidate is not None and candidate != cur:
            if candidate[0] != -cur[0] or candidate[1] != -cur[1]:
                self.direction = candidate

        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake:
            self.end_game('GAME OVER\nPress R to restart', color.red)
            return

        self.snake.insert(0, (nx, nz))
        self.add_segment(nx, nz, head=True)

        if (nx, nz) == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.snake_entities.pop())

    def update(self):
        if self.food is not None:
            self.food.rotation_y += 90 * time.dt
            self.food.rotation_x += 45 * time.dt

        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.timer += time.dt
        interval = max(0.06, 0.22 - self.score * 0.006)
        if self.timer >= interval:
            self.timer = 0.0
            self.tick()


app = Ursina()
window.title = '3D Snake'
window.color = color.from_hex('#0d1b2a')

camera.position = (0, 18, -17)
camera.rotation_x = 45

game = SnakeGame()


def update():
    game.update()


app.run()
