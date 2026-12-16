from ursina import *
import random

GRID = 20
BASE_SPEED = 0.24      # seconds per step at score 0
MIN_SPEED = 0.07       # fastest step interval
SPEED_STEP = 0.008     # speedup per food eaten

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# --- camera looking down at an angle ---
camera.position = (GRID / 2 - 0.5, 24, -9)
camera.rotation_x = 60

# --- floor ---
Entity(model='plane', scale=(GRID, 1, GRID),
       position=(GRID / 2 - 0.5, -0.5, GRID / 2 - 0.5),
       color=color.rgb(35, 65, 35))

# --- grid lines ---
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.03, 0.02, GRID),
           position=(i - 0.5, 0.01, GRID / 2 - 0.5),
           color=color.rgb(80, 110, 80))
    Entity(model='cube', scale=(GRID, 0.02, 0.03),
           position=(GRID / 2 - 0.5, 0.01, i - 0.5),
           color=color.rgb(80, 110, 80))

# --- border walls ---
wall_color = color.rgb(90, 90, 110)
Entity(model='cube', scale=(GRID + 1.5, 1, 0.5),
       position=(GRID / 2 - 0.5, 0, -0.75), color=wall_color)
Entity(model='cube', scale=(GRID + 1.5, 1, 0.5),
       position=(GRID / 2 - 0.5, 0, GRID - 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1.5),
       position=(-0.75, 0, GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1.5),
       position=(GRID - 0.25, 0, GRID / 2 - 0.5), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.48, 0.46, 0),
                  origin=(-0.5, 0.5), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.48, -0.46, 0), origin=(-0.5, 0.5),
                 scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0.08, 0), origin=(0, 0),
                      scale=2.5, color=color.red, visible=False)


def cell_pos(c):
    return Vec3(c[0], 0.5, c[1])


class Game:
    def __init__(self):
        self.entities = []
        self.cells = []
        self.food = None
        self.food_cell = None
        self.dir = (1, 0)
        self.desired = (1, 0)
        self.timer = 0.0
        self.score = 0
        self.alive = True
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.entities = []
        self.dir = (1, 0)
        self.desired = (1, 0)
        self.timer = 0.0
        self.score = 0
        self.alive = True
        self.cells = [(10, 9), (9, 9), (8, 9)]
        score_text.text = 'Score: 0'
        game_over_text.visible = False
        for i, c in enumerate(self.cells):
            e = Entity(model='cube', scale=0.9, position=cell_pos(c),
                       color=color.lime if i == 0 else color.green)
            self.entities.append(e)
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.game_over()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.9,
                           position=cell_pos(self.food_cell),
                           color=color.red)

    def handle_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            self.try_turn(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            self.try_turn(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            self.try_turn(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            self.try_turn(1, 0)

    def try_turn(self, dx, dz):
        if (dx, dz) != (-self.dir[0], -self.dir[1]):
            self.desired = (dx, dz)

    def step(self):
        # apply steering (never allow a 180-degree reversal)
        if self.desired != (-self.dir[0], -self.dir[1]):
            self.dir = self.desired

        head = self.cells[0]
        nh = (head[0] + self.dir[0], head[1] + self.dir[1])

        # wall collision
        if not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID):
            self.game_over()
            return
        # self collision (tail cell is excluded, it moves away)
        if nh in self.cells[:-1]:
            self.game_over()
            return

        eaten = (nh == self.food_cell)

        # recolor the old head, add the new one at the front
        self.entities[0].color = color.green
        new_head = Entity(model='cube', scale=0.9,
                          position=cell_pos(nh), color=color.lime)
        self.entities.insert(0, new_head)
        self.cells.insert(0, nh)

        if eaten:
            self.score += 1
            score_text.text = 'Score: {}'.format(self.score)
            self.spawn_food()
        else:
            old_tail = self.entities.pop()
            destroy(old_tail)
            self.cells.pop()

    def game_over(self):
        self.alive = False
        game_over_text.text = ('GAME OVER\n\nScore: {}\n\nPress R to restart'
                               .format(self.score))
        game_over_text.visible = True


game = Game()


def input(key):
    if key == 'r' and not game.alive:
        game.reset()


def update():
    game.handle_input()
    if not game.alive:
        return

    # gradually increasing speed
    interval = max(MIN_SPEED, BASE_SPEED - game.score * SPEED_STEP)
    game.timer += time.dt
    if game.timer >= interval:
        game.timer = 0.0
        game.step()

    # animate the food cube
    if game.food:
        game.food.y = 0.5 + math.sin(time.real_time * 5) * 0.12
        game.food.rotation_y += 120 * time.dt


app.run()
