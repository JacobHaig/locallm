from ursina import *
from random import randint, choice
import time

GRID = 20
CELL = 1.0
BOARD_SIZE = GRID * CELL

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_interval = 0.35
        self.timer = 0.0
        self.spawn_food()
        self.build_scene()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake]
        self.food_pos = choice(free) if free else (0, 0)

    def build_scene(self):
        # Clear previous entities except camera
        for e in list(scene.entities):
            if e is not camera:
                destroy(e)

        # Board base
        Entity(
            model='cube',
            position=(0, -0.5, 0),
            scale=(BOARD_SIZE + 1, 1, BOARD_SIZE + 1),
            color=color.dark_gray,
            collider='box'
        )

        # Checkerboard tiles
        for x in range(GRID):
            for y in range(GRID):
                wx = x - GRID / 2 + 0.5
                wz = y - GRID / 2 + 0.5
                c = color.light_gray if (x + y) % 2 == 0 else color.gray
                Entity(
                    model='cube',
                    position=(wx, 0.05, wz),
                    scale=(CELL * 0.98, 0.1, CELL * 0.98),
                    color=c,
                    collider='box'
                )

        # Snake segments
        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            wx = x - GRID / 2 + 0.5
            wz = y - GRID / 2 + 0.5
            is_head = i == 0
            e = Entity(
                model='cube',
                position=(wx, 0.5, wz),
                scale=(0.9, 0.9, 0.9),
                color=color.lime if is_head else color.green,
                collider='box'
            )
            if is_head:
                # Eyes
                for dx, dz in [(-0.2, -0.2), (0.2, -0.2)]:
                    Entity(parent=e, model='sphere', position=(dx, 0.2, dz - 0.45), scale=0.15, color=color.black)
            self.snake_entities.append(e)

        # Food
        wx = self.food_pos[0] - GRID / 2 + 0.5
        wz = self.food_pos[1] - GRID / 2 + 0.5
        self.food_entity = Entity(
            model='cube',
            position=(wx, 0.5, wz),
            scale=(0.7, 0.7, 0.7),
            color=color.red,
            collider='box'
        )

        # HUD
        self.score_text = Text(
            f'Score: {self.score}',
            position=(0.5, 0.95),
            origin=(0.5, 0.5),
            scale=2,
            color=color.white,
            background=True
        )
        self.info_text = Text(
            'Arrow Keys / WASD to move  |  R to restart',
            position=(0.5, 0.05),
            origin=(0.5, 0.5),
            scale=1,
            color=color.white,
            background=True
        )
        if self.game_over:
            self.over_text = Text(
                'GAME OVER!\nPress R to restart',
                position=(0.5, 0.5),
                origin=(0.5, 0.5),
                scale=4,
                color=color.red,
                background=True
            )
        else:
            self.over_text = None

    def update_snake_visuals(self):
        # Rebuild snake visuals only (keep board/food)
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            wx = x - GRID / 2 + 0.5
            wz = y - GRID / 2 + 0.5
            is_head = i == 0
            e = Entity(
                model='cube',
                position=(wx, 0.5, wz),
                scale=(0.9, 0.9, 0.9),
                color=color.lime if is_head else color.green,
                collider='box'
            )
            if is_head:
                for dx, dz in [(-0.2, -0.2), (0.2, -0.2)]:
                    Entity(parent=e, model='sphere', position=(dx, 0.2, dz - 0.45), scale=0.15, color=color.black)
            self.snake_entities.append(e)

        # Update food position
        wx = self.food_pos[0] - GRID / 2 + 0.5
        wz = self.food_pos[1] - GRID / 2 + 0.5
        self.food_entity.position = (wx, 0.5, wz)
        self.food_entity.rotation_y += time.dt * 180

        self.score_text.text = f'Score: {self.score}'

    def step(self):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over = True
            self.build_scene()
            return

        # Self collision (exclude tail that will move, unless eating)
        eating = new_head == self.food_pos
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over = True
            self.build_scene()
            return

        self.snake.insert(0, new_head)

        if eating:
            self.score += 1
            self.move_interval = max(0.12, self.move_interval * 0.97)
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def update(self, dt):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if key == 'r':
            self.reset()
            return
        if self.game_over:
            return
        # Prevent reversing into itself
        if key in ('up', 'w') and self.direction != (0, -1):
            self.next_direction = (0, -1)
        elif key in ('down', 's') and self.direction != (0, 1):
            self.next_direction = (0, 1)
        elif key in ('left', 'a') and self.direction != (1, 0):
            self.next_direction = (-1, 0)
        elif key in ('right', 'd') and self.direction != (-1, 0):
            self.next_direction = (1, 0)

app = Ursina()
game = SnakeGame()

# Camera looking down at an angle
camera.position = (0, 22, 14)
camera.rotation = (-55, 0, 0)
camera.fov = 60

def update(dt):
    game.update(dt)

def input(key):
    game.input(key)

app.run()
