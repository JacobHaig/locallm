from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID = 20
HALF = GRID / 2 - 0.5


class SnakeGame:
    def __init__(self):
        self.app = Ursina()
        window.title = '3D Snake'
        window.borderless = False
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # Camera looking down at the board at an angle
        Camera.position = (0, 22, -20)
        Camera.rotation = (48, 0, 0)

        # Board floor
        self.floor = Entity(model='square', scale=(GRID, GRID, 1),
                            rotation_x=90, color=color.from_hex('#2e7d32'))

        # Grid lines
        for i in range(GRID + 1):
            p = i - GRID / 2
            Entity(model='line', points=[(p, 0.01, -GRID / 2), (p, 0.01, GRID / 2)],
                   color=color.dark_gray, scale=0.02)
            Entity(model='line', points=[(-GRID / 2, 0.01, p), (GRID / 2, 0.01, p)],
                   color=color.dark_gray, scale=0.02)

        # UI
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.hint_text = Text(text='Arrows / WASD to move | R to restart',
                              position=(-0.85, -0.45), scale=1, color=color.light_gray)
        self.gameover_text = Text(text='', position=(0, 0), scale=3,
                                  color=color.red, origin=(0, 0), enabled=False)

        self.reset()

        self.direction = Vec3(0, 0, 1)
        self.pending_dir = self.direction
        self.next_move_time = time.time()
        self.dead = False

        self.input_handler = self.on_key

        application.update = self.update

        self.app.run()

    def cell_to_world(self, cell):
        return Vec3(cell[0] - HALF, 0.5, cell[1] - HALF)

    def reset(self):
        # Clear old entities
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food'):
            destroy(self.food)

        self.snake_entities = []
        start = (GRID // 2, GRID // 2)
        self.snake = [(start[0], start[1]),
                      (start[0], start[1] - 1),
                      (start[0], start[1] - 2)]

        for i, cell in enumerate(self.snake):
            c = color.lime if i == 0 else color.green
            e = Entity(model='cube', position=self.cell_to_world(cell),
                       scale=0.9, color=c)
            self.snake_entities.append(e)

        self.score = 0
        self.score_text.text = 'Score: 0'
        self.gameover_text.enabled = False
        self.dead = False
        self.direction = Vec3(0, 0, 1)
        self.pending_dir = self.direction
        self.next_move_time = time.time()
        self.spawn_food()

    def free_cells(self):
        occupied = set(self.snake)
        return [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]

    def spawn_food(self):
        free = self.free_cells()
        if not free:
            self.win()
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', position=self.cell_to_world(cell),
                           scale=0.7, color=color.red)
        self.food.animate_scale(0.85, duration=0.4, loop=True)

    def current_interval(self):
        return max(0.06, 0.22 - self.score * 0.004)

    def on_key(self, key):
        if key == 'r':
            self.reset()
            return
        if self.dead:
            return
        d = None
        if key in ('up arrow', 'w'):
            d = Vec3(0, 0, 1)
        elif key in ('down arrow', 's'):
            d = Vec3(0, 0, -1)
        elif key in ('left arrow', 'a'):
            d = Vec3(-1, 0, 0)
        elif key in ('right arrow', 'd'):
            d = Vec3(1, 0, 0)
        if d is not None:
            # Prevent reversing into yourself
            if (d.x != -self.direction.x or d.y != -self.direction.y
                    or d.z != -self.direction.z):
                self.pending_dir = d

    def game_over(self):
        self.dead = True
        self.gameover_text.text = 'GAME OVER\nPress R to restart'
        self.gameover_text.enabled = True

    def win(self):
        self.dead = True
        self.gameover_text.text = 'YOU WIN!\nPress R to restart'
        self.gameover_text.enabled = True

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x),
                    head[1] + int(self.direction.z))

        # Wall collision
        x, y = new_head
        if x < 0 or x >= GRID or y < 0 or y >= GRID:
            self.game_over()
            return

        eating = new_head == self.snake[-1] or new_head == tuple(
            int(v) for v in (self.food.position.x + HALF, self.food.position.z + HALF))

        # Self collision (tail will move unless eating)
        body = self.snake if eating else self.snake[:-1]
        if new_head in body:
            self.game_over()
            return

        # Move
        self.snake.insert(0, new_head)
        e = Entity(model='cube', position=self.cell_to_world(new_head),
                   scale=0.9, color=color.lime)
        self.snake_entities.insert(0, e)
        # Recolor head, restore previous head
        self.snake_entities[0].color = color.lime
        if len(self.snake_entities) > 1:
            self.snake_entities[1].color = color.green

        if new_head == (int(self.food.position.x + HALF),
                        int(self.food.position.z + HALF)):
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()
        else:
            old = self.snake.pop()
            oe = self.snake_entities.pop()
            destroy(oe)

    def update(self):
        if not self.dead and time.time() >= self.next_move_time:
            self.step()
            self.next_move_time = time.time() + self.current_interval()
            # Gentle food pulse handled by animate; rotate snake head slightly
            if self.snake_entities:
                self.snake_entities[0].rotation_y += time.dt * 90


if __name__ == '__main__':
    SnakeGame()
