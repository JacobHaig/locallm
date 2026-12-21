from ursina import *
import random
import math

GRID = 20
HALF = (GRID - 1) / 2.0


def cell_to_world(gx, gz):
    return Vec3(gx - HALF, 0, gz - HALF)


class Snake3D(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.window.title = '3D Snake'

        # board floor
        Entity(model='cube', position=(0, -0.5, 0), scale=(GRID, 1, GRID),
               color=color.rgb(30, 70, 30), collider=None)

        # border walls
        wall_color = color.rgb(90, 90, 100)
        for pos, scale in [((0, -0.25, HALF + 0.75), (GRID + 3, 1.5, 1.5)),
                           ((0, -0.25, -HALF - 0.75), (GRID + 3, 1.5, 1.5)),
                           ((HALF + 0.75, -0.25, 0), (1.5, 1.5, GRID + 3)),
                           ((-HALF - 0.75, -0.25, 0), (1.5, 1.5, GRID + 3))]:
            Entity(model='cube', position=pos, scale=scale,
                   color=wall_color, collider=None)

        # UI
        self.score_text = Text(text='', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.msg_text = Text(text='', position=(0, 0.3), anchor='center',
                             scale=2.5, color=color.red)
        Text(text='Arrow keys / WASD to steer  |  R to restart',
             position=(-0.85, -0.45), scale=1.5, color=color.light_gray)

        # food
        self.food = Entity(model='cube', scale=0.9, color=color.red, collider=None)
        self.food_cell = None

        self.snake = []
        self.parts = []
        self.direction = Vec3(1, 0, 0)
        self.next_direction = self.direction
        self.timer = 0
        self.interval = 0.22
        self.score = 0
        self.game_over = False
        self.r_held = False

        self.new_game()

    def new_game(self):
        for e in self.parts:
            destroy(e)
        self.parts = []
        self.snake = [(5, 10), (4, 10), (3, 10)]
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.interval = 0.22
        self.timer = 0
        self.game_over = False
        self.msg_text.text = ''
        for i, (gx, gz) in enumerate(self.snake):
            e = Entity(model='cube', scale=0.95, collider=None,
                       color=color.lime if i == 0 else color.green,
                       position=cell_to_world(gx, gz))
            self.parts.append(e)
        self.spawn_food()
        self.update_ui()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.game_over = True
            self.msg_text.text = 'YOU WIN!'
            return
        gx, gz = random.choice(free)
        self.food_cell = (gx, gz)
        w = cell_to_world(gx, gz)
        self.food.position = w

    def update_ui(self):
        self.score_text.text = f'Score: {self.score}'

    def read_input(self):
        dirs = {
            'up arrow':   Vec3(0, 0, 1),  'w': Vec3(0, 0, 1),
            'down arrow': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
            'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
            'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
        }
        for key, d in dirs.items():
            if held_keys[key]:
                if (d + self.direction).length > 0.01:  # no 180-degree turns
                    self.next_direction = d
                break

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.z)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.die()

        grows = (self.food_cell is not None and (nx, nz) == self.food_cell)

        # self collision (tail cell moves away unless we grow)
        body = self.snake if grows else self.snake[:-1]
        if (nx, nz) in body:
            return self.die()

        self.snake.insert(0, (nx, nz))

        if grows:
            self.score += 1
            e = Entity(model='cube', scale=0.95, color=color.green,
                       position=cell_to_world(*self.snake[-1]), collider=None)
            self.parts.append(e)
            if len(self.parts) > 1:
                self.parts[-2].color = color.green
            self.parts[0].color = color.lime
            # gradual speed increase
            self.interval = max(0.07, 0.22 - self.score * 0.006)
            self.spawn_food()
            self.update_ui()
        else:
            self.snake.pop()

        for i, (gx, gz) in enumerate(self.snake):
            self.parts[i].position = cell_to_world(gx, gz)

    def die(self):
        self.game_over = True
        self.msg_text.text = 'GAME OVER  —  press R to restart'

    def start(self):
        camera.position = (0, 24, -19)
        camera.look_at(Vec3(0, 0, 0))

    def update(self):
        # restart on R (edge triggered)
        if held_keys['r'] and not self.r_held:
            self.new_game()
        self.r_held = held_keys['r']

        if self.game_over:
            return

        self.read_input()
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0
            self.step()

        # food animation
        self.food.rotation_y += time.dt * 90
        self.food.y = 0.15 + math.sin(time.time() * 4) * 0.15


app = Snake3D()
app.run()
