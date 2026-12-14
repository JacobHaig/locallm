from ursina import *
import random

GRID = 20
START_INTERVAL = 0.20
MIN_INTERVAL = 0.06

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -22)
camera.rotation = (55, 0, 0)

# Board
board = Entity(model='plane', scale=(GRID + 1, 1, GRID + 1), color=color.rgb(46, 100, 55))

# Walls
wall_color = color.rgb(95, 95, 100)
half = GRID / 2 + 0.5
Entity(model='cube', position=(0, 0.5, half), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, -half), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(half, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)
Entity(model='cube', position=(-half, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)

# HUD
hud_score = Text(text='Score: 0', position=(0, 0.42, 0), scale=1.6, color=color.gold)
hud_msg = Text(text='', position=(0, -0.05, 0), scale=2, color=color.white)


def cell_pos(cx, cz):
    return Vec3(-GRID / 2 + 0.5 + cx, 0.5, -GRID / 2 + 0.5 + cz)


class Game:
    def __init__(self):
        self.cells = []
        self.segment_entities = []
        self.food = None
        self.food_cell = None
        self.score = 0
        self.dead = False
        self.timer = 0.0
        self.direction = (0, 1)
        self.pending_dir = (0, 1)
        self.reset()

    def destroy_all(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities.clear()
        if self.food:
            destroy(self.food)
        self.food = None

    def reset(self):
        self.destroy_all()
        self.cells = []
        self.score = 0
        self.dead = False
        self.timer = 0.0
        self.direction = (0, 1)
        self.pending_dir = (0, 1)
        center = GRID // 2
        start_cells = [(center, center), (center, center - 1), (center, center - 2)]
        for cx, cz in start_cells:
            e = Entity(model='cube', position=cell_pos(cx, cz), scale=0.9, color=color.green)
            self.cells.append((cx, cz))
            self.segment_entities.append(e)
        self.segment_entities[0].color = color.lime
        hud_msg.text = ''
        self.spawn_food()
        self.update_hud()

    def update_hud(self):
        hud_score.text = f'Score: {self.score}'

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.game_over('YOU WIN! press R to play again')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=cell_pos(*self.food_cell), scale=0.8,
                           color=color.red, rotation=(0, 45, 0))

    def game_over(self, msg='GAME OVER - press R to restart'):
        self.dead = True
        hud_msg.text = msg

    @property
    def interval(self):
        return max(MIN_INTERVAL, START_INTERVAL - self.score * 0.005)

    def step(self):
        if self.dead:
            return
        self.direction = self.pending_dir
        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        growing = (nx, nz) == self.food_cell
        body_to_check = self.cells if growing else self.cells[:-1]
        if (nx, nz) in body_to_check:
            self.game_over()
            return

        # move head
        head = Entity(model='cube', position=cell_pos(nx, nz), scale=0.9, color=color.lime)
        self.segment_entities[0].color = color.green
        self.cells.insert(0, (nx, nz))
        self.segment_entities.insert(0, head)

        if growing:
            self.score += 1
            if self.food:
                destroy(self.food)
                self.food = None
            self.update_hud()
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segment_entities.pop())


game = Game()


def input(key):
    if key == 'r':
        game.reset()


def update():
    if game.dead:
        return

    # steering
    if held_keys['up arrow'] or held_keys['w']:
        new_dir = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        new_dir = (0, -1)
    elif held_keys['right arrow'] or held_keys['d']:
        new_dir = (1, 0)
    elif held_keys['left arrow'] or held_keys['a']:
        new_dir = (-1, 0)
    else:
        new_dir = None

    if new_dir is not None:
        dx, dz = new_dir
        # block 180-degree reversals
        if (dx + game.direction[0], dz + game.direction[1]) != (0, 0):
            game.pending_dir = new_dir

    game.timer += time.dt
    if game.timer >= game.interval:
        game.timer = 0.0
        game.step()


app.run()
