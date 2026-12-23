from ursina import Ursina, Entity, Text, camera, color, window, Vec3
import random
import math

GRID = 20
OFF = (GRID - 1) / 2
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.06
SPEED_STEP = 0.01

app = Ursina()
window.title = '3D Snake'


class SnakeGame:
    def __init__(self):
        camera.position = (0, 23, -14)
        camera.fov = 55
        camera.look_at(Vec3(0, 0, 0))

        self.board = Entity(
            model='plane',
            scale=(GRID, 1, GRID),
            y=-0.15,
            color=color.gray,
            collider=None
        )

        wall_y = 0.6
        self.wall_n = Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, wall_y, OFF + 0.75), color=color.brown)
        self.wall_s = Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, wall_y, -OFF - 0.75), color=color.brown)
        self.wall_e = Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(OFF + 0.75, wall_y, 0), color=color.brown)
        self.wall_w = Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-OFF - 0.75, wall_y, 0), color=color.brown)

        self.score_text = Text(
            text='Score: 0',
            position=(-0.82, 0.42),
            scale=3,
            color=color.white
        )
        self.hint_text = Text(
            text='Arrow keys / WASD to steer   |   R to restart',
            position=(-0.62, -0.46),
            scale=1.6,
            color=color.light_gray
        )
        self.over_text = Text(
            text='',
            position=(-0.32, 0.02),
            scale=4,
            color=color.red
        )

        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            e.destroy()
        self.snake_entities = []
        if self.food_entity is not None:
            self.food_entity.destroy()
            self.food_entity = None

        self.snake = [(9, 10), (8, 10), (7, 10)]
        self.direction = (1, 0)
        self.turn_queue = []
        self.score = 0
        self.state = 'playing'
        self.step_timer = 0
        self.anim_time = 0
        self.step_interval = BASE_INTERVAL
        self.food = None

        self.spawn_food()
        self.sync_snake_entities()
        self.update_score_text()
        self.over_text.text = ''

    def on_input(self, key):
        k = str(key).lower()
        if k == 'r':
            self.reset()
            return

        new = None
        if k in ('w', 'up arrow'):
            new = (0, 1)
        elif k in ('s', 'down arrow'):
            new = (0, -1)
        elif k in ('a', 'left arrow'):
            new = (-1, 0)
        elif k in ('d', 'right arrow'):
            new = (1, 0)

        if new is None or self.state != 'playing':
            return

        last = self.turn_queue[-1] if self.turn_queue else self.direction
        if new == last:
            return
        if new == (-last[0], -last[1]):
            return
        self.turn_queue.append(new)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.food = None
            self.state = 'over'
            self.over_text.text = 'YOU WIN  -  press R to restart'
            return

        self.food = random.choice(free)
        if self.food_entity is not None:
            self.food_entity.destroy()
        gx, gy = self.food
        self.food_entity = Entity(
            model='cube',
            scale=0.6,
            color=color.red,
            position=(gx - OFF, 0.5, gy - OFF)
        )

    def update_score_text(self):
        self.score_text.text = 'Score: {}'.format(self.score)

    def game_over(self):
        self.state = 'over'
        self.over_text.text = 'GAME OVER  -  press R to restart'

    def sync_snake_entities(self):
        while len(self.snake_entities) < len(self.snake):
            self.snake_entities.append(Entity(model='cube', scale=0.75, color=color.lime))
        while len(self.snake_entities) > len(self.snake):
            self.snake_entities.pop().destroy()

        for i, e in enumerate(self.snake_entities):
            gx, gy = self.snake[i]
            e.position = (gx - OFF, 0.45, gy - OFF)
            e.color = color.yellow if i == 0 else color.lime
            e.scale = 0.85 if i == 0 else 0.75

    def step(self):
        if self.state != 'playing':
            return
        if self.turn_queue:
            self.direction = self.turn_queue.pop(0)

        hx, hy = self.snake[0]
        nh = (hx + self.direction[0], hy + self.direction[1])
        eating = nh == self.food

        body_check = set(self.snake) if eating else set(self.snake[:-1])
        out = nh[0] < 0 or nh[0] >= GRID or nh[1] < 0 or nh[1] >= GRID

        if out or nh in body_check:
            self.game_over()
            return

        self.snake.insert(0, nh)

        if eating:
            self.score += 1
            self.step_interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * SPEED_STEP)
            self.update_score_text()
            self.spawn_food()
        else:
            self.snake.pop()

        self.sync_snake_entities()

    def update(self, dt):
        self.anim_time += dt

        if self.food_entity is not None:
            self.food_entity.rotation_y += dt * 3
            self.food_entity.y = 0.5 + math.sin(self.anim_time * 5) * 0.12

        if self.state != 'playing':
            return

        self.step_timer += dt
        if self.step_timer >= self.step_interval:
            self.step_timer -= self.step_interval
            self.step()


game = SnakeGame()


def input(key):
    game.on_input(key)


def update(dt):
    game.update(dt)


app.run()
