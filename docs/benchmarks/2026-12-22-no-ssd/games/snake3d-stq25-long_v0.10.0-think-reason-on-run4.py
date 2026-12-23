from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2


def to_world(cell):
    return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 30)

camera.position = (0, 22, -17)
camera.look_at(Vec3(0, 0, 0))

# --- Board ---
Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray)

# Grid lines
line_color = color.rgb(55, 60, 80)
for i in range(GRID + 1):
    Entity(model='cube', scale=(GRID, 0.01, 0.03), position=(0, 0.02, i - GRID / 2), color=line_color)
    Entity(model='cube', scale=(0.03, 0.01, GRID), position=(i - GRID / 2, 0.02, 0), color=line_color)

# Walls
wall_color = color.rgb(120, 60, 60)
Entity(model='cube', scale=(GRID + 1, 0.5, 0.5), position=(0, 0.25, -GRID / 2 - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 0.5, 0.5), position=(0, 0.25, GRID / 2 + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 0.5, GRID + 1), position=(-GRID / 2 - 0.25, 0.25, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 0.5, GRID + 1), position=(GRID / 2 + 0.25, 0.25, 0), color=wall_color)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.msg = Text(text='', position=(0, 0.4), scale=3, color=color.orange)
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
        self.new_game()

    def new_game(self):
        self.game_over = False
        self.msg.text = ''
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.interval = 0.25
        self.timer = 0
        self.cells = [(5, 10), (4, 10), (3, 10)]
        self.direction = Vec3(1, 0, 0)
        self.pending = None
        self.segments = []
        for i, c in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            self.segments.append(Entity(model='cube', position=to_world(c), scale=1, color=col))
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.cells]
        if not free:
            self.game_over = True
            self.msg.text = 'YOU WIN! Press R to play again'
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=to_world(self.food_cell), scale=0.8, color=color.red)

    def input(self, key):
        if self.game_over:
            if key == 'r':
                if self.food:
                    self.food.destroy()
                for s in self.segments:
                    s.destroy()
                self.segments = []
                self.new_game()
            return

        dirs = {
            'up arrow': (0, 1), 'w': (0, 1),
            'down arrow': (0, -1), 's': (0, -1),
            'left arrow': (-1, 0), 'a': (-1, 0),
            'right arrow': (1, 0), 'd': (1, 0),
        }
        if key in dirs:
            dx, dy = dirs[key]
            nd = Vec3(dx, 0, dy)
            if nd != -self.direction:
                self.pending = nd

    def update(self):
        if self.game_over:
            return

        if self.food:
            self.food.rotation_y += time.dt * 120

        self.timer += time.dt
        if self.timer < self.interval:
            return
        self.timer = 0

        if self.pending:
            self.direction = self.pending
            self.pending = None

        head = self.cells[0]
        new = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        hit_wall = not (0 <= new[0] < GRID and 0 <= new[1] < GRID)
        if hit_wall or new in self.cells:
            self.game_over = True
            self.msg.text = 'GAME OVER - press R to restart'
            return

        grew = (new == self.food_cell)
        self.cells.insert(0, new)
        seg = Entity(model='cube', position=to_world(new), scale=1, color=color.green)
        self.segments.insert(0, seg)

        if grew:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(0.07, 0.25 - self.score * 0.006)
            self.food.destroy()
            self.food = None
            self.spawn_food()
        else:
            old = self.cells.pop()
            self.segments.pop().destroy()

        self.segments[0].color = color.lime


SnakeGame()

app.run()
