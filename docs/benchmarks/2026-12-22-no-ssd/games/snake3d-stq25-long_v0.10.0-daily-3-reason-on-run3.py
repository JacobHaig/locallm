from ursina import *
import random

GRID = 20


class SnakeGame(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_board()
        self.reset()

    def build_board(self):
        static = Entity(parent=self)
        floor = Entity(parent=static, model='cube', position=(0, -0.05, 0),
                       scale=(GRID, 0.1, GRID), color=color.dark_gray)
        # grid lines
        for i in range(1, GRID):
            p = i - GRID / 2
            Entity(parent=static, model='cube', position=(p, 0.01, 0),
                   scale=(0.03, 0.01, GRID), color=color.gray)
            Entity(parent=static, model='cube', position=(0, 0.01, p),
                   scale=(GRID, 0.01, 0.03), color=color.gray)
        # walls
        t = 0.3
        h = 1.0
        walls = [
            ((0, h / 2, -GRID / 2 - t / 2), (GRID + 2 * t, h, t)),
            ((0, h / 2, GRID / 2 + t / 2), (GRID + 2 * t, h, t)),
            ((-GRID / 2 - t / 2, h / 2, 0), (t, h, GRID + 2 * t)),
            ((GRID / 2 + t / 2, h / 2, 0), (t, h, GRID + 2 * t)),
        ]
        for pos, scale in walls:
            Entity(parent=static, model='cube', position=pos, scale=scale,
                   color=color.maroon)

    def to_world(self, cell):
        return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

    def reset(self):
        # clean up dynamic objects
        for e in list(self.cubes) + [self.food, self.score_text, self.over_text]:
            if e is not None:
                destroy(e)
        self.cubes = []
        self.dead = False
        self.score = 0
        self.snake = [(10, 10), (10, 9), (10, 8)]  # head first
        self.direction = (0, 1)
        self.pending_dir = (0, 1)
        self.timer = 0.0
        for i, cell in enumerate(self.snake):
            c = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=self.to_world(cell),
                       color=color.green if i == 0 else color.lime)
            self.cubes.append(c)
        self.spawn_food()
        self.score_text = Text(text=f'Score: {self.score}', parent=camera,
                               position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.over_text = Text(text='', parent=camera, origin=(0, 0), scale=2,
                              color=color.orange)

    def step_interval(self):
        return max(0.07, 0.22 - self.score * 0.008)

    def set_dir(self, d):
        if self.dead:
            return
        # forbid 180-degree reversal
        if (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            return
        self.pending_dir = d

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=self.to_world(self.food_pos),
                           color=color.red)

    def win(self):
        self.dead = True
        self.over_text.text = 'YOU WIN!\nPress R to restart'

    def die(self):
        self.dead = True
        destroy(self.food)
        self.food = None
        self.over_text.text = 'GAME OVER\nPress R to restart'

    def step(self):
        if self.dead:
            return
        self.direction = self.pending_dir
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.die()
            return
        # self collision (tail cell will move away unless we grow)
        eating = (nx, nz) == self.food_pos
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            self.die()
            return

        self.snake.insert(0, (nx, nz))

        if eating:
            # grow: add a new cube at the head spot, keep all cubes
            head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                          position=self.to_world((nx, nz)), color=color.green)
            self.cubes.insert(0, head)
            self.cubes[1].color = color.lime
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            destroy(self.cubes.pop())
            self.cubes[0].color = color.green
            self.cubes[1].color = color.lime

        # update positions
        for cube, cell in zip(self.cubes, self.snake):
            cube.position = self.to_world(cell)

    def update(self):
        if self.dead:
            return
        self.timer += time.dt
        if self.timer >= self.step_interval():
            self.timer = 0.0
            self.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_dir((0, 1))
    elif key in ('down arrow', 's'):
        game.set_dir((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_dir((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_dir((1, 0))
    elif key == 'r':
        game.reset()


if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'

    camera.position = (0, 18, -16)
    camera.rotation = (48, 0, 0)

    DirectionalLight()
    AmbientLight(color=color.Color(80, 80, 80))

    game = SnakeGame()

    app.run()
