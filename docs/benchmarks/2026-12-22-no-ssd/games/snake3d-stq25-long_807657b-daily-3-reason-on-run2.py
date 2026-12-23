from ursina import *
import random
import time

GRID = 20


def cell_to_world(cell):
    x, y = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.snake_cubes = []
        self.food = None
        self.food_pos = None
        self.path = []
        self.dir = Vec3(0, 0, 1)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.interval = 0.22
        self.last_time = time.time()
        self.reset()

    # ---------- setup / reset ----------
    def reset(self):
        if self.food:
            destroy(self.food)
        for c in self.snake_cubes:
            destroy(c)
        if getattr(self, 'score_text', None):
            destroy(self.score_text)
        if getattr(self, 'game_over_text', None):
            destroy(self.game_over_text)

        self.snake_cubes = []
        self.dir = Vec3(0, 0, 1)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.interval = 0.22
        self.last_time = time.time()

        # start in the middle, length 3, heading "north" (+z)
        self.path = [(GRID // 2, GRID // 2),
                     (GRID // 2, GRID // 2 - 1),
                     (GRID // 2, GRID // 2 - 2)]
        for i, cell in enumerate(self.path):
            cube = Cube(position=cell_to_world(cell), scale=0.9,
                        color=color.green if i else color.lime)
            self.snake_cubes.append(cube)

        self.score_text = Text(text='Score: 0', parent=camera,
                               position=(-0.85, 0.45), scale=1.4,
                               color=color.white)
        self.game_over_text = Text(text='', parent=camera, origin=(0, 0),
                                   scale=2, color=color.red)
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.path]
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=cell_to_world(self.food_pos))

    # ---------- input ----------
    def steer(self):
        new = None
        if input('up arrow') or input('w'):
            new = Vec3(0, 0, 1)
        elif input('down arrow') or input('s'):
            new = Vec3(0, 0, -1)
        elif input('left arrow') or input('a'):
            new = Vec3(-1, 0, 0)
        elif input('right arrow') or input('d'):
            new = Vec3(1, 0, 0)
        if new is None:
            return
        # ignore reversing into yourself
        if new.x == -self.dir.x and new.z == -self.dir.z:
            return
        self.dir = new

    # ---------- game step ----------
    def step(self):
        head = self.path[0]
        nh = (head[0] + int(self.dir.x), head[1] + int(self.dir.z))

        # wall collision
        if not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID):
            return self.die()

        eating = (nh == self.food_pos)
        # if not eating, the tail cell vacates this tick so it's safe
        body = self.path if eating else self.path[:-1]
        # self collision
        if nh in body:
            return self.die()

        self.path.insert(0, nh)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            # speed increases gradually with score
            self.interval = max(0.07, 0.22 - self.score * 0.006)
            destroy(self.food)
            self.spawn_food()
            # grow: add a new segment at the head
            self.snake_cubes.insert(0, Cube(position=cell_to_world(nh),
                                            scale=0.9, color=color.lime))
        else:
            destroy(self.snake_cubes.pop())  # tail moves forward

        for i, (cube, cell) in enumerate(zip(self.snake_cubes, self.path)):
            cube.position = cell_to_world(cell)
            cube.color = color.lime if i == 0 else color.green

    def die(self):
        self.game_over = True
        self.snake_cubes[0].color = color.red
        self.game_over_text.text = 'Game Over!\nPress R to restart'

    # ---------- main loop ----------
    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.steer()

        now = time.time()
        self.timer += now - self.last_time
        self.last_time = now
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

        # little food animation
        if self.food:
            self.food.rotation_y += time.dt * 90
            self.food.scale = 0.8 + 0.1 * sin(time.time() * 5)


# ---------- scene ----------
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)

camera.position = (0, 26, -26)
camera.rotation_x = 45

# ground board
Entity(model='plane', scale=(GRID, GRID),
       color=color.dark_green, texture_scale=(GRID, GRID))

# walls
wall_h = 1.0
Entity(model='cube', origin_y=-0.5, scale=(GRID + 2, wall_h, 1),
       position=(0, 0, -(GRID / 2 + 0.5)), color=color.gray)
Entity(model='cube', origin_y=-0.5, scale=(GRID + 2, wall_h, 1),
       position=(0, 0, GRID / 2 + 0.5), color=color.gray)
Entity(model='cube', origin_y=-0.5, scale=(1, wall_h, GRID + 2),
       position=(-(GRID / 2 + 0.5), 0, 0), color=color.gray)
Entity(model='cube', origin_y=-0.5, scale=(1, wall_h, GRID + 2),
       position=(GRID / 2 + 0.5, 0, 0), color=color.gray)

game = SnakeGame()

app.run()
