from ursina import *
import random

GRID = 20


def cell_pos(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_environment()
        self.build_ui()
        self.restart()

    def build_environment(self):
        # ground far below for looks
        Entity(model='plane', texture='white_cube', scale=300,
               color=color.dark_gray, position=(0, -1.5, 0))

        # playfield floor
        Entity(model='cube', scale=(GRID, 1, GRID), texture='white_cube',
               position=(0, -0.5, GRID / 2 - 0.5), color=color.dark_olive)

        # grid lines
        for i in range(GRID + 1):
            v = -GRID / 2 + i
            Entity(model='cube', scale=(0.04, 0.02, GRID),
                   position=(v, 0.01, GRID / 2 - 0.5), color=color.olive)
            Entity(model='cube', scale=(GRID, 0.02, 0.04),
                   position=(0, 0.01, v - 0.5), color=color.olive)

        # walls
        zc = GRID / 2 - 0.5
        Entity(model='cube', scale=(GRID + 2, 1.5, 1), color=color.maroon,
               position=(0, 0.25, zc - GRID / 2 - 1))
        Entity(model='cube', scale=(GRID + 2, 1.5, 1), color=color.maroon,
               position=(0, 0.25, zc + GRID / 2 + 1))
        Entity(model='cube', scale=(1, 1.5, GRID), color=color.maroon,
               position=(-GRID / 2 - 1, 0.25, zc))
        Entity(model='cube', scale=(1, 1.5, GRID), color=color.maroon,
               position=(GRID / 2 + 1, 0.25, zc))

        # camera looking down at an angle
        camera.position = (0, 26, -12)
        camera.rotation = (55, 0, 0)

    def build_ui(self):
        self.score_text = Text(text='Score: 0', parent=camera.ui,
                               position=(-0.85, 0.45), scale=1.6,
                               color=color.light_green)
        self.over_text = Text(text='', parent=camera.ui,
                              position=(-0.5, 0), scale=2.2,
                              color=color.red, alignment='center')
        self.help_text = Text(text='Arrows / WASD to steer   |   R to restart',
                              parent=camera.ui, position=(-0.85, -0.45),
                              scale=1.0, color=color.gray)

    def restart(self):
        # clear old snake / food
        if hasattr(self, 'segments'):
            for s in self.segments:
                destroy(s)
        if hasattr(self, 'food'):
            destroy(self.food)

        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.direction = (1, 0)
        self.over_text.text = ''
        self.score_text.text = 'Score: 0'

        start_z = GRID // 2
        start_xs = [GRID // 2 - 1, GRID // 2 - 2, GRID // 2 - 3]
        self.cells = [(x, start_z) for x in start_xs]  # head first
        self.segments = []
        for i, c in enumerate(self.cells):
            col = color.green if i else color.lime
            seg = Entity(model='cube', scale=0.9, color=col,
                         position=cell_pos(*c))
            self.segments.append(seg)

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.gold,
                           position=cell_pos(*self.food_cell))
        self.food.rotation_y = 45
        self.food.animate_rotation_y(duration=1, rotation_y=405,
                                     loop=True)

    def win(self):
        self.game_over = True
        self.over_text.text = 'YOU WIN!  Press R to play again'

    def game_over_fn(self):
        self.game_over = True
        self.over_text.text = 'GAME OVER  -  Press R to restart'
        for s in self.segments:
            s.color = color.orange_red

    def input(self, key):
        if key in ('r',):
            self.restart()
            return
        if self.game_over:
            return
        dirs = {
            'up arrow': (0, -1), 'w': (0, -1),
            'down arrow': (0, 1), 's': (0, 1),
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0),
        }
        if key in dirs:
            nd = dirs[key]
            dx, dz = self.direction
            # forbid reversing directly into yourself
            if (nd[0] + dx, nd[1] + dz) == (0, 0):
                return
            self.direction = nd

    def step(self):
        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over_fn()
            return

        eating = (nx, nz) == self.food_cell
        body = self.cells if eating else self.cells[:-1]
        if (nx, nz) in body:
            self.game_over_fn()
            return

        # move
        self.cells.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            new_seg = Entity(model='cube', scale=0.9, color=color.green,
                             position=cell_pos(nx, nz))
            self.segments.append(new_seg)
            self.spawn_food()
        else:
            old = self.segments.pop()
            destroy(old)

        for i, seg in enumerate(self.segments):
            seg.position = cell_pos(*self.cells[i])
            seg.color = color.green if i else color.lime

    def update(self):
        if self.game_over:
            return
        interval = max(0.07, 0.22 - self.score * 0.006)
        self.timer += time.dt
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


app = Ursina()
window.title = '3D Snake'
window.color = color.gray.darker(2)
Sky(color=(0.1, 0.1, 0.15))
DirectionalLight()
game = SnakeGame()
app.run()
