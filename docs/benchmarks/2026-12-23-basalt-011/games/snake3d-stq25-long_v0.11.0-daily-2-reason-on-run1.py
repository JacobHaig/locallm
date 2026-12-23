import random
from ursina import *

GRID = 20


class SnakeGame(App):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake'
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # camera looking down at an angle at the board
        camera.position = (0, 20, -15)
        camera.rotation = (50, 0, 0)

        DirectionalLight(rotation=(50, -30, 0))

        # board floor
        Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.gray.dark)

        # walls around the board
        h = GRID / 2 + 0.15
        wall_color = color.gray
        Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.3), y=0.2, z=-h, color=wall_color)
        Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.3), y=0.2, z=h,  color=wall_color)
        Entity(model='cube', scale=(0.3, 0.6, GRID + 0.6), y=0.2, x=-h, color=wall_color)
        Entity(model='cube', scale=(0.3, 0.6, GRID + 0.6), y=0.2, x=h,  color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
        self.message_text = Text(text='', position=(0, 0.02), scale=2, color=color.white, visible=False)

        self.food = Entity(model='cube', scale=0.8, color=color.red)

        self.segments = []
        self.snake = []
        self._step_token = 0
        self.reset()

    def cell_pos(self, cx, cz):
        return Vec3(cx - (GRID - 1) / 2, 0.5, cz - (GRID - 1) / 2)

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        self.snake = [(10, 10), (9, 10), (8, 10)]
        for i, (cx, cz) in enumerate(self.snake):
            ent = Entity(model='cube', scale=0.9, position=self.cell_pos(cx, cz),
                         color=color.green.light if i == 0 else color.green)
            self.segments.append(ent)
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.message_text.visible = False
        self.alive = True
        self.spawn_food()
        self._step_token += 1
        invoke(self._step, 0.5, token=self._step_token)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.end_game('YOU WIN!  -  press R to restart')
            return False
        self.food_cell = random.choice(free)
        self.food.position = self.cell_pos(*self.food_cell)
        return True

    def end_game(self, msg):
        self.alive = False
        self.message_text.text = msg
        self.message_text.visible = True

    def _step(self, token):
        if not self.alive or token != self._step_token:
            return

        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake[:-1]:
            self.end_game('GAME OVER  -  press R to restart')
            return

        eating = (nx, nz) == self.food_cell

        self.snake.insert(0, (nx, nz))
        head = Entity(model='cube', scale=0.9, position=self.cell_pos(nx, nz),
                      color=color.green.light)
        self.segments.insert(0, head)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

        if self.alive:
            # speed increases gradually with the score
            delay = max(0.07, 0.22 - self.score * 0.006)
            invoke(self._step, delay, token=token)

    def update(self):
        self.food.rotation_y += time.dt * 120

        if not self.alive:
            if held_keys['r']:
                self.reset()
            return

        if (held_keys['right arrow'] or held_keys['d']) and self.direction != (-1, 0):
            self.pending = (1, 0)
        elif (held_keys['left arrow'] or held_keys['a']) and self.direction != (1, 0):
            self.pending = (-1, 0)
        elif (held_keys['up arrow'] or held_keys['w']) and self.direction != (0, -1):
            self.pending = (0, 1)
        elif (held_keys['down arrow'] or held_keys['s']) and self.direction != (0, 1):
            self.pending = (0, -1)


if __name__ == '__main__':
    SnakeGame().run()
