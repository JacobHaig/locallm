from ursina import *
import random

GRID_SIZE = 20
START_INTERVAL = 0.25
MIN_INTERVAL = 0.08
SPEEDUP_PER_FOOD = 0.006


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.timer = None
        self.overlay = None
        self.food = None
        self.food_pos = None
        self.cubes = []
        self.snake = []
        self.build_world()
        self.reset()

    def build_world(self):
        Entity(model='square', scale=(GRID_SIZE, GRID_SIZE), rotation_x=90,
               position=(0, 0, 0), color=Color(0.15, 0.32, 0.15), double_sided=True)
        t = 0.5
        h = GRID_SIZE / 2
        wall = Color(0.55, 0.55, 0.6)
        Entity(model='cube', scale=(GRID_SIZE + 2 * t, 1, t), position=(0, 0.5, h + t / 2), color=wall)
        Entity(model='cube', scale=(GRID_SIZE + 2 * t, 1, t), position=(0, 0.5, -h - t / 2), color=wall)
        Entity(model='cube', scale=(t, 1, GRID_SIZE), position=(h + t / 2, 0.5, 0), color=wall)
        Entity(model='cube', scale=(t, 1, GRID_SIZE), position=(-h - t / 2, 0.5, 0), color=wall)
        self.score_text = Text(text='Score: 0', parent=camera,
                               position=(-0.85, 0.45), scale=1.2, color=color.white)

    def cell_pos(self, x, y):
        return Vec3(x - GRID_SIZE / 2 + 0.5, 0.5, y - GRID_SIZE / 2 + 0.5)

    def on_key_press(self, key, modifiers):
        if key in ('right arrow', 'd'):
            self.pending = Vec3(1, 0, 0)
        elif key in ('left arrow', 'a'):
            self.pending = Vec3(-1, 0, 0)
        elif key in ('up arrow', 'w'):
            self.pending = Vec3(0, 0, 1)
        elif key in ('down arrow', 's'):
            self.pending = Vec3(0, 0, -1)
        elif key == 'r':
            self.reset()

    def reset(self):
        if self.timer:
            self.timer.cancel()
        if self.food:
            destroy(self.food)
            self.food = None
        for c in self.cubes:
            destroy(c)
        if self.overlay:
            destroy(self.overlay)
            self.overlay = None

        self.cubes = []
        self.snake = []
        c = GRID_SIZE // 2
        for x in (c + 1, c, c - 1):
            self.snake.append((x, c))
        for pos in self.snake:
            self.cubes.append(Entity(model='cube', scale=0.9, color=color.green,
                                      position=self.cell_pos(*pos)))
        self.cubes[0].color = color.lime

        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.interval = START_INTERVAL
        self.score_text.text = 'Score: 0'
        self.spawn_food()
        self.timer = invoke.repeats(self.tick, self.interval)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=self.cell_pos(*self.food_pos))

    def end_game(self):
        self.game_over = True
        if self.timer:
            self.timer.cancel()
        if self.food:
            destroy(self.food)
            self.food = None
        self.overlay = [
            Text(text='GAME OVER', parent=camera, position=(0, 0.08),
                 scale=2.2, color=color.red),
            Text(text=f'Score: {self.score}    Press R to restart', parent=camera,
                 position=(0, -0.1), scale=1.1, color=color.white),
        ]

    def tick(self):
        if self.pending != -self.direction:
            self.direction = self.pending

        hx, hy = self.snake[0]
        nx = hx + int(self.direction.x)
        ny = hy + int(self.direction.z)

        if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
            self.end_game()
            return

        new_head = (nx, ny)
        eating = (new_head == self.food_pos)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        old_head = self.cubes[0]
        if eating:
            old_head.color = color.green
        else:
            self.cubes.pop()
            destroy(old_head)

        self.cubes.insert(0, Entity(model='cube', scale=0.9, color=color.lime,
                                     position=self.cell_pos(nx, ny)))
        self.snake.insert(0, new_head)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            new_interval = max(MIN_INTERVAL, START_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            if new_interval != self.interval:
                self.interval = new_interval
                self.timer.cancel()
                self.timer = invoke.repeats(self.tick, self.interval)
            self.spawn_food()


def main():
    app = Ursina()
    window.title = '3D Snake'
    camera.position = (0, 24, -24)
    camera.rotation = (45, 0, 0)
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
