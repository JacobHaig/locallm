from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)

camera.position = (0, 22, 18)
camera.rotation = (50, 0, 0)
camera.fov = 55

# board floor
floor = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.rgb(35, 70, 45))

# walls around the board
wall_color = color.rgb(90, 90, 110)
wall_h = 0.8
walls = [
    Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.2), y=wall_h / 2 - 0.1, z=GRID / 2 + 0.1, color=wall_color),
    Entity(model='cube', scale=(GRID + 0.4, wall_h, 0.2), y=wall_h / 2 - 0.1, z=-GRID / 2 - 0.1, color=wall_color),
    Entity(model='cube', scale=(0.2, wall_h, GRID + 0.4), x=GRID / 2 + 0.1, y=wall_h / 2 - 0.1, color=wall_color),
    Entity(model='cube', scale=(0.2, wall_h, GRID + 0.4), x=-GRID / 2 - 0.1, y=wall_h / 2 - 0.1, color=wall_color),
]


class Game:
    food = None

    def __init__(self):
        self.score_label = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.gold)
        self.status_label = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0))
        self.base_interval = 0.22
        self.reset()

    def reset(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if self.food:
            destroy(self.food)
            self.food = None
        self.game_over = False
        self.acc = 0.0
        self.score = 0
        start = GRID // 2
        self.path = [(start + 2, start), (start + 1, start), (start, start)]
        self.dir = (1, 0)
        self.pending = (1, 0)
        self.snake_entities = []
        for i, cell in enumerate(self.path):
            col = color.lime if i == 0 else color.green
            e = Entity(model='cube', position=self.world(cell), scale=0.9, color=col)
            self.snake_entities.append(e)
        self.status_label.text = ''
        self.update_score()
        self.spawn_food()

    @staticmethod
    def world(cell):
        gx, gy = cell
        return Vec3(gx - (GRID - 1) / 2, 0.45, gy - (GRID - 1) / 2)

    def spawn_food(self):
        occupied = set(self.path)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.game_over = True
            self.status_label.text = 'YOU WIN! Press R to play again'
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=self.world(self.food_cell),
                           scale=0.8, color=color.red)
        self.food.rotation_y = 45

    def update_score(self):
        self.score_label.text = f'Score: {self.score}'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return
        mapping = {
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0),
            'up arrow': (0, 1), 'w': (0, 1),
            'down arrow': (0, -1), 's': (0, -1),
        }
        if key in mapping:
            d = mapping[key]
            # ignore direct reversal
            if d != (-self.dir[0], -self.dir[1]):
                self.pending = d

    def interval(self):
        # speed gradually increases with score
        return max(0.07, self.base_interval - self.score * 0.006)

    def die(self):
        self.game_over = True
        self.status_label.text = 'GAME OVER — press R to restart'

    def step(self):
        self.dir = self.pending
        hx, hy = self.path[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.die()
            return

        eaten = (self.food is not None and self.food_cell == (nx, ny))
        new_path = [(nx, ny)] + self.path
        if not eaten:
            new_path.pop()

        # self collision
        if (nx, ny) in new_path[1:]:
            self.die()
            return

        self.path = new_path

        if eaten:
            self.score += 1
            self.update_score()
            if self.food:
                destroy(self.food)
                self.food = None
            tail = Entity(model='cube', position=self.world(self.path[-1]),
                          scale=0.9, color=color.green)
            self.snake_entities.append(tail)
            self.spawn_food()

        for e, cell in zip(self.snake_entities, self.path):
            e.position = self.world(cell)

    def update(self):
        if self.game_over:
            return
        self.acc += time.dt
        while self.acc >= self.interval():
            self.acc -= self.interval()
            self.step()
            if self.game_over:
                break


game = Game()
app.run()
