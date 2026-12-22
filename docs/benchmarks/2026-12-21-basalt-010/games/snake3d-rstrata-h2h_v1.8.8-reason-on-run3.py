from ursina import *
import random
import math

GRID = 20
HALF = (GRID - 1) / 2


def world_pos(gx, gz):
    return Vec3(gx - HALF, 0.5, gz - HALF)


class Game(Ursina):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake'
        window.color = color.rgb(15, 15, 25)
        camera.position = (0, 22, -20)
        camera.rotation_x = 52
        camera.fov = 55

        self.build_board()

        self.score_text = Text(text='', position=(-0.87, 0.45), scale=1.6, color=color.white)
        self.message = Text(text='', position=(0, 0), origin=(0, 0), scale=2.2, color=color.orange)

        self.segments = []
        self.food = None
        self.timer = 0.0
        self.alive = True
        self.reset()

    def build_board(self):
        Entity(model='plane', scale=(GRID + 2, 1, GRID + 2), texture='white_cube',
               texture_scale=(GRID + 2, GRID + 2), color=color.rgb(28, 85, 40), y=-0.02)
        line_color = color.rgb(40, 105, 55)
        for i in range(GRID + 1):
            p = i - GRID / 2
            Entity(model='cube', scale=(GRID, 0.01, 0.04), position=(0, 0.0, p), color=line_color)
            Entity(model='cube', scale=(0.04, 0.01, GRID), position=(p, 0.0, 0), color=line_color)
        wall = color.rgb(90, 70, 45)
        e = GRID / 2 + 0.5
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -e), color=wall)
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, e), color=wall)
        Entity(model='cube', scale=(1, 1, GRID + 2), position=(-e, 0.5, 0), color=wall)
        Entity(model='cube', scale=(1, 1, GRID + 2), position=(e, 0.5, 0), color=wall)

    def reset(self):
        for ent in self.segments:
            ent.destroy()
        self.segments = []
        if self.food:
            self.food.destroy()
            self.food = None
        self.cells = [(10, 10), (10, 9), (10, 8)]
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.score = 0
        self.grow_pending = 0
        self.timer = 0.0
        self.alive = True
        self.message.text = ''
        for i, (gx, gz) in enumerate(self.cells):
            seg = Entity(model='cube', scale=0.95, position=world_pos(gx, gz),
                         color=color.lime if i == 0 else color.green)
            self.segments.append(seg)
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in set(self.cells)]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, position=world_pos(*self.food_pos),
                           color=color.red)

    def set_dir(self, d):
        if not (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            self.pending = d

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self, title):
        self.alive = False
        self.message.text = f'{title}\nScore: {self.score}\nPress R to restart'

    def step(self):
        self.direction = self.pending
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game('GAME OVER - hit the wall!')

        occupied = set(self.cells)
        if self.grow_pending <= 0:
            occupied.discard(self.cells[-1])
        if (nx, nz) in occupied:
            return self.end_game('GAME OVER - hit yourself!')

        eaten = (nx == self.food_pos[0] and nz == self.food_pos[1])

        self.cells.insert(0, (nx, nz))
        if eaten:
            self.score += 1
            self.grow_pending += 1
            head = Entity(model='cube', scale=0.95, position=world_pos(nx, nz), color=color.lime)
            self.segments.insert(0, head)
            self.food.destroy()
            self.food = None
            self.spawn_food()
            self.update_score()
        else:
            self.cells.pop()
            self.segments.pop().destroy()

        for i, (ent, (gx, gz)) in enumerate(zip(self.segments, self.cells)):
            ent.position = world_pos(gx, gz)
            ent.color = color.lime if i == 0 else color.green

    def update(self):
        if held_keys['up arrow'] or held_keys['w']:
            self.set_dir((0, 1))
        if held_keys['down arrow'] or held_keys['s']:
            self.set_dir((0, -1))
        if held_keys['left arrow'] or held_keys['a']:
            self.set_dir((-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            self.set_dir((1, 0))

        if self.alive:
            self.timer += time.dt
            interval = max(0.07, 0.25 - self.score * 0.01)
            if self.timer >= interval:
                self.timer = 0.0
                self.step()
        else:
            if held_keys['r']:
                self.reset()

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + math.sin(time.time() * 4) * 0.12


if __name__ == '__main__':
    Game().run()
