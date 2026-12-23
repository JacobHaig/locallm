from ursina import *
import random
import time

GRID = 20


def world(x, z):
    off = (GRID - 1) / 2
    return Vec3(x - off, 0.5, z - off)


class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        camera.position = (0, 22, -18)
        camera.rotation_x = 50

        DirectionalLight()

        # floor
        Entity(model='quad', scale=GRID, rotation_x=90, y=-0.01,
               texture='white_cube', color=color.rgb(35, 70, 45))

        # walls
        c = GRID / 2 + 0.5
        wall_color = color.rgb(90, 95, 130)
        Entity(model='cube', origin_y=-0.5, scale=(GRID + 2, 1, 1),
               position=(0, 0, -c), color=wall_color)
        Entity(model='cube', origin_y=-0.5, scale=(GRID + 2, 1, 1),
               position=(0, 0, c), color=wall_color)
        Entity(model='cube', origin_y=-0.5, scale=(1, 1, GRID),
               position=(-c, 0, 0), color=wall_color)
        Entity(model='cube', origin_y=-0.5, scale=(1, 1, GRID),
               position=(c, 0, 0), color=wall_color)

        # UI
        self.score_text = Text('', position=(-0.85, 0.42), scale=1.6, color=color.white)
        self.game_over_text = Text('GAME OVER\nPress R to restart', origin=(0, 0),
                                   scale=2.2, color=color.red, visible=False)

    def make_segment(self, head=False):
        return Entity(model='cube', scale=0.9, origin_y=-0.5,
                      color=color.lime if head else color.green)

    def reset(self):
        for e in getattr(self, 'segments', []):
            destroy(e)
        if getattr(self, 'food', None) is not None:
            destroy(self.food)

        self.segments = []
        self.snake = []
        mid = GRID // 2
        for i, x in enumerate((mid, mid - 1, mid - 2)):
            pos = (x, mid)
            self.snake.append(pos)
            seg = self.make_segment(head=(i == 0))
            seg.position = world(*pos)
            self.segments.append(seg)

        self.dir = (1, 0)
        self.pending = None
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.alive = True
        self.food_cell = None
        self.game_over_text.visible = False
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.game_over(won=True)
            return
        pos = random.choice(free)
        self.food_cell = pos
        self.food = Entity(model='cube', scale=0.8, color=color.orange,
                           origin_y=-0.5, position=world(*pos))

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def set_dir(self, d):
        cur = self.pending or self.dir
        if d[0] + cur[0] == 0 and d[1] + cur[1] == 0:
            return  # can't reverse
        self.pending = d

    def game_over(self, won=False):
        self.alive = False
        self.game_over_text.text = ('YOU WIN!\nPress R to restart' if won
                                    else 'GAME OVER\nPress R to restart')
        self.game_over_text.visible = True

    def step(self):
        if self.pending:
            self.dir = self.pending
            self.pending = None

        hx, hz = self.snake[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake:
            self.game_over()
            return

        self.snake.insert(0, (nx, nz))

        if (nx, nz) == self.food_cell:
            self.score += 1
            self.delay = max(0.07, 0.22 - 0.01 * self.score)
            seg = self.make_segment()
            seg.position = world(*self.snake[-1])
            self.segments.append(seg)
            self.spawn_food()
            self.update_score()
        else:
            self.snake.pop()

        for seg, pos in zip(self.segments, self.snake):
            seg.position = world(*pos)

    def update(self):
        if not self.alive:
            return
        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.3 + sin(time.time() * 5) * 0.15
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if self.alive:
            if key in ('up arrow', 'w'):
                self.set_dir((0, 1))
            elif key in ('down arrow', 's'):
                self.set_dir((0, -1))
            elif key in ('left arrow', 'a'):
                self.set_dir((-1, 0))
            elif key in ('right arrow', 'd'):
                self.set_dir((1, 0))
        if key == 'r':
            self.reset()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(15, 18, 25)
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
