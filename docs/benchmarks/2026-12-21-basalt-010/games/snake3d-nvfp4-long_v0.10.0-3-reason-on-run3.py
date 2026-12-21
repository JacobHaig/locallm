from ursina import *
import random

GRID = 20
START_SPEED = 0.25
MIN_SPEED = 0.09


def cell_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
scene.clear_entities()
scene.color = (0.12, 0.12, 0.16)

camera.position = (0, 21, -17)
camera.rotation_x = 55
camera.fov = 60

# board
board = Entity(model='plane', scale=(GRID, GRID), y=0, color=(0.20, 0.45, 0.28))

# grid lines
line_color = color.rgba(255, 255, 255, 60)
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model=Line([(p, 0.02, -GRID / 2), (p, 0.02, GRID / 2)], thickness=2), color=line_color)
    Entity(model=Line([(-GRID / 2, 0.02, p), (GRID / 2, 0.02, p)], thickness=2), color=line_color)

# walls
wall_color = (0.55, 0.45, 0.35)
h = GRID / 2 + 0.25
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, h), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -h), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(h, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-h, 0.5, 0), color=wall_color)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
        self.center_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=3, color=color.orange)
        self.food = Entity(model='cube', scale=0.9, color=color.red)
        self.timer = None
        self.setup()

    def setup(self):
        # clear old snake entities
        for e in getattr(self, 'entities_list', []):
            destroy(e)

        self.alive = True
        self.score = 0
        self.speed = START_SPEED
        self.direction = Vec3(1, 0, 0)
        self.pending = self.direction
        self.grow = 0
        self.cells = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        self.entities_list = []
        for (cx, cz) in self.cells:
            e = Entity(model='cube', scale=1, position=cell_to_world(cx, cz), color=color.lime)
            self.entities_list.append(e)

        self.spawn_food()
        self.update_score()
        self.center_text.text = ''
        self.reschedule()

    def reschedule(self):
        if self.timer:
            self.timer.cancel()
        self.timer = invoke(self.step, delay=self.speed, repeats=True)

    def update_score(self):
        self.score_text.text = 'Score: %d' % self.score

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.cells]
        if not free:
            self.alive = False
            if self.timer:
                self.timer.cancel()
            self.center_text.text = 'YOU WIN!\nPress R to restart'
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(*self.food_cell)

    def try_turn(self, new_dir):
        # ignore direct reversal
        if new_dir.x == -self.direction.x and new_dir.z == -self.direction.z:
            return
        if new_dir.x == self.direction.x and new_dir.z == self.direction.z:
            return
        self.pending = new_dir

    def game_over(self):
        self.alive = False
        if self.timer:
            self.timer.cancel()
            self.timer = None
        self.center_text.text = 'GAME OVER\nScore: %d\nPress R to restart' % self.score

    def step(self):
        if not self.alive:
            return

        self.direction = self.pending
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction.x, hz + self.direction.z

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        # self collision
        body_to_check = self.cells[:-1] if self.grow == 0 else self.cells
        if (nx, nz) in body_to_check:
            self.game_over()
            return

        # move forward
        self.cells.insert(0, (nx, nz))
        if self.grow > 0:
            self.grow -= 1
            new_seg = Entity(model='cube', scale=1, position=cell_to_world(nx, nz), color=color.lime)
            self.entities_list.insert(0, new_seg)
        else:
            old = self.entities_list.pop()
            destroy(old)

        for i, (cx, cz) in enumerate(self.cells):
            e = self.entities_list[i]
            e.position = cell_to_world(cx, cz)
            e.color = color.lime if i == 0 else color.green

        # eat food
        if (nx, nz) == self.food_cell:
            self.score += 1
            self.grow += 1
            self.speed = max(MIN_SPEED, START_SPEED - self.score * 0.008)
            self.reschedule()
            self.update_score()
            self.spawn_food()

    def update(self):
        # animate food
        self.food.rotation_y += time.dt * 120
        self.food.rotation_x += time.dt * 60

        if not self.alive:
            if held_keys.get('r') or held_keys.get('R'):
                self.setup()
            return

        if held_keys.get('up arrow') or held_keys.get('up') or held_keys.get('w'):
            self.try_turn(Vec3(0, 0, 1))
        elif held_keys.get('down arrow') or held_keys.get('down') or held_keys.get('s'):
            self.try_turn(Vec3(0, 0, -1))
        elif held_keys.get('left arrow') or held_keys.get('left') or held_keys.get('a'):
            self.try_turn(Vec3(-1, 0, 0))
        elif held_keys.get('right arrow') or held_keys.get('right') or held_keys.get('d'):
            self.try_turn(Vec3(1, 0, 0))


game = SnakeGame()

app.run()
