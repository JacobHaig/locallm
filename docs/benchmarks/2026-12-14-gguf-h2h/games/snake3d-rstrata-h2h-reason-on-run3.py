from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)

# --- camera looking down at an angle ---
camera.position = (0, 26, 18)
camera.rotation_x = 56

# --- board ---
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(35, 90, 35), y=-0.5)

# subtle checker lines
for i in range(0, GRID + 1, 2):
    x = i - GRID / 2
    Entity(model='plane', scale=(0.05, 1, GRID), position=(x, -0.49, 0), color=color.rgb(30, 78, 30))
    Entity(model='plane', scale=(GRID, 1, 0.05), position=(0, -0.49, x), color=color.rgb(30, 78, 30))

# --- walls ---
wall_h = 1.0
wall_color = color.rgb(120, 120, 140)
half = GRID / 2
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, -half - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, half + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-half - 0.25, wall_h / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(half + 0.25, wall_h / 2 - 0.5, 0), color=wall_color)

score_text = Text(text='', position=(0, 0.92, 0), scale=1.6, origin=(0, 0), color=color.white, anchorPosition='center')
gameover_text = Text(text='', position=(0, 0.5, 0), scale=1.4, origin=(0, 0), color=color.rgb(255, 60, 60), anchorPosition='center')


def cell_pos(x, y):
    return Vec3(x - GRID / 2 + 0.5, 0, y - GRID / 2 + 0.5)


class Game:
    def __init__(self):
        self.segments = []
        self.direction = Vec3(0, 0, 1)
        self.score = 0
        self.dead = False
        self.timer = 0.0
        self.food = None
        self.reset()

    def reset(self):
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.direction = Vec3(0, 0, 1)
        self.score = 0
        self.dead = False
        self.timer = 0.0
        start_x, start_y = GRID // 2, GRID // 2
        for i in range(3):
            self.add_segment(start_x, start_y + i)
        gameover_text.text = ''
        self.spawn_food()

    def add_segment(self, x, y):
        headless = not self.segments
        e = Entity(model='cube', scale=0.9,
                   color=color.lime if headless else color.rgb(60, 200, 60),
                   position=cell_pos(x, y))
        self.segments.append(e)

    def cells(self):
        return [(round(e.x + GRID / 2 - 0.5), round(e.z + GRID / 2 - 0.5)) for e in self.segments]

    def spawn_food(self):
        occupied = set(self.cells())
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.win()
            return
        x, y = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red, position=cell_pos(x, y))
        self.food_pos = (x, y)

    def step_interval(self):
        return max(0.07, 0.25 * (0.96 ** self.score))

    def set_direction(self, d):
        # forbid 180-degree reversal
        if d != -self.direction:
            self.direction = d

    def game_over(self):
        self.dead = True
        gameover_text.text = 'GAME OVER — press R to restart'

    def win(self):
        self.dead = True
        gameover_text.text = 'YOU WIN — press R to restart'

    def step(self):
        head = self.segments[0]
        hx, hy = round(head.x + GRID / 2 - 0.5), round(head.z + GRID / 2 - 0.5)
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.game_over()
            return

        eating = (nx, ny) == self.food_pos
        cells = self.cells()
        if not eating:
            cells = cells[:-1]  # tail moves away

        # self collision
        if (nx, ny) in cells:
            self.game_over()
            return

        # move head
        new_head = Entity(model='cube', scale=0.9, color=color.lime, position=cell_pos(nx, ny))
        self.segments[0].color = color.rgb(60, 200, 60)
        self.segments.insert(0, new_head)

        if eating:
            self.score += 1
            self.spawn_food()
        else:
            tail = self.segments.pop()
            destroy(tail)

        # food pulse
        if self.food:
            self.food.y = 0.15 + 0.1 * abs(sin(time.real_time * 4))
            self.food.rotation_y += time.dt * 120

    def update(self):
        if self.dead:
            if held_keys['r']:
                self.reset()
            return

        # input: arrows + WASD
        if held_keys['up arrow'] or held_keys['w']:
            self.set_direction(Vec3(0, 0, -1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.set_direction(Vec3(0, 0, 1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.set_direction(Vec3(-1, 0, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.set_direction(Vec3(1, 0, 0))

        score_text.text = f'Score: {self.score}'

        self.timer += time.dt
        if self.timer >= self.step_interval():
            self.timer = 0.0
            self.step()


game = Game()


def update():
    pass


app.run()
