from ursina import *
import random
import math

GRID = 20
HALF = GRID // 2


def cell_to_world(x, z):
    return Vec3(x - HALF + 0.5, 0.5, z - HALF + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text(text='', position=(-0.87, 0.45), scale=2,
                               color=color.white, background=True)
        self.msg_text = Text(text='', position=(0, 0.05), origin=(0, 0),
                             scale=3, color=color.orange, background=True)
        self.food = None
        self.reset()

    # ---------- setup ----------
    def reset(self):
        for e in getattr(self, 'segments', []):
            destroy(e)
        if self.food:
            destroy(self.food)
            self.food = None
        self.segments = []
        mid = GRID // 2
        start = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        for i, (x, z) in enumerate(start):
            e = Entity(model='cube', position=cell_to_world(x, z),
                       scale=0.95, color=color.lime if i else color.green)
            e.cell = (x, z)
            self.segments.append(e)
        self.dir = (1, 0)
        self.queue = []
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.msg_text.text = ''
        self.spawn_food()
        self.update_score()

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        occupied = {e.cell for e in self.segments}
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game('You WIN! Press R to restart')
            return
        x, z = random.choice(free)
        self.food = Entity(model='cube', position=cell_to_world(x, z),
                           scale=0.7, color=color.red)
        self.food.cell = (x, z)

    def end_game(self, message):
        self.game_over = True
        self.msg_text.text = message
        self.segments[0].color = color.red

    def input(self, key):
        if key == 'r' and self.game_over:
            self.reset()

    # ---------- logic ----------
    def step(self):
        if self.queue:
            self.dir = self.queue.pop(0)

        head = self.segments[0].cell
        nx, nz = head[0] + self.dir[0], head[1] + self.dir[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game('Game Over - hit a wall! Press R to restart')
            return

        eating = (nx, nz) == self.food.cell
        cells = [e.cell for e in self.segments]
        check = cells if eating else cells[:-1]  # tail moves away unless growing
        if (nx, nz) in check:
            self.end_game('Game Over - hit yourself! Press R to restart')
            return

        # move body
        for i in range(len(self.segments) - 1, 0, -1):
            self.segments[i].cell = cells[i - 1]
            self.segments[i].position = cell_to_world(*cells[i - 1])
        self.segments[0].cell = (nx, nz)
        self.segments[0].position = cell_to_world(nx, nz)

        if eating:
            self.score += 1
            self.update_score()
            tail = cells[-1]
            e = Entity(model='cube', position=cell_to_world(*tail),
                       scale=0.95, color=color.lime)
            e.cell = tail
            self.segments.append(e)
            destroy(self.food)
            self.spawn_food()

    def update(self):
        # animate food
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.6 + 0.15 * math.sin(time.time() * 5)

        if self.game_over:
            return

        # steering
        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = (1, 0)
        if d is not None:
            candidate = self.queue[-1] if self.queue else self.dir
            reverse = (-candidate[0], -candidate[1])
            if d != candidate and d != reverse and len(self.queue) < 3:
                self.queue.append(d)

        # speed increases gradually with score
        interval = max(0.07, 0.22 - self.score * 0.004)
        self.move_timer += time.dt
        if self.move_timer >= interval:
            self.move_timer = 0.0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    # camera looking down at an angle
    camera.position = Vec3(0, 26, -22)
    camera.look_at(Vec3(0, 0, 0))

    # floor
    Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
           color=color(35, 40, 55))

    # grid lines
    for i in range(GRID + 1):
        p = i - HALF
        Entity(model='cube', scale=(0.04, 0.02, GRID),
               position=(p, 0.02, 0), color=color(60, 65, 85))
        Entity(model='cube', scale=(GRID, 0.02, 0.04),
               position=(0, 0.02, p), color=color(60, 65, 85))

    # walls
    wall_color = color(90, 100, 140)
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5),
           position=(0, 0.6, -HALF - 0.25), color=wall_color)
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5),
           position=(0, 0.6, HALF + 0.25), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1),
           position=(-HALF - 0.25, 0.6, 0), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1),
           position=(HALF + 0.25, 0.6, 0), color=wall_color)

    # lighting
    DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
    Entity(model='cube', scale=(0.01, 0.01, 0.01), enabled=False)

    Text(text='Arrows / WASD to steer  |  R to restart',
         position=(-0.87, 0.38), scale=1.2, color=color.gray)

    Game()

    app.run()


if __name__ == '__main__':
    main()
