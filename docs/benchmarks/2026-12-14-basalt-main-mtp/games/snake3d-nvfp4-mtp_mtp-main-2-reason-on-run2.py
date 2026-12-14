from ursina import *
import random
import sys

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
scene.background.color = color.rgb(15, 15, 25)

# --- Camera looking down at an angle ---
camera.position = (0, 22, -20)
camera.look_at(Vec3(0, 0, 0))

# --- Board ---
floor = Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25,
               color=color.rgb(34, 95, 46))

# subtle grid lines
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', position=(p, 0.01, 0), scale=(0.04, 0.02, GRID),
           color=color.rgb(50, 120, 65))
    Entity(model='cube', position=(0, 0.01, p), scale=(GRID, 0.02, 0.04),
           color=color.rgb(50, 120, 65))

# --- Walls ---
wall_color = color.rgb(100, 100, 115)
for p, s in [
    ((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1, 1)),
    ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
    ((GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2)),
    ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID + 2)),
]:
    Entity(model='cube', position=p, scale=s, color=wall_color)

# --- UI ---
score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0.55), origin=(0, 0), scale=3,
                color=color.rgb(255, 70, 70))
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(0, -0.85), origin=(0, 0), scale=1.4,
                 color=color.rgb(200, 200, 200))

# --- Helpers ---
def cell_pos(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.segments = []       # list of (gx, gz), head first
        self.entities = []       # visual entities
        self.food_entity = None
        self.food = None
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.over = False
        self.move_timer = 0.0
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)
        self.entities = []
        self.food_entity = None
        self.segments = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.over = False
        self.move_timer = 0.0
        for i, seg in enumerate(self.segments):
            self.entities.append(self.make_entity(seg, head=(i == 0)))
        self.spawn_food()
        msg_text.text = ''
        self.update_score_text()

    def make_entity(self, seg, head=False):
        return Entity(model='cube',
                      scale=(0.9, 0.9, 0.9) if head else (0.8, 0.8, 0.8),
                      position=cell_pos(*seg),
                      color=color.rgb(220, 240, 90) if head
                      else color.rgb(60, 200, 90))

    def free_cells(self):
        occupied = set(self.segments)
        return [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]

    def spawn_food(self):
        free = self.free_cells()
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=0.8,
                                  position=cell_pos(*self.food),
                                  color=color.rgb(230, 50, 50))

    def speed(self):
        return max(0.075, 0.28 - self.score * 0.012)

    def update_score_text(self):
        score_text.text = f'Score: {self.score}'

    def set_direction(self, d):
        if not self.over:
            self.pending_direction = d

    def step(self):
        # apply direction (block 180-degree reversal)
        d = self.pending_direction
        if (d[0] + self.direction[0], d[1] + self.direction[1]) != (0, 0):
            self.direction = d

        hx, hz = self.segments[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        eating = (nx, nz) == self.food

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over('You hit the wall!')
            return

        # self collision (tail cell frees up if not eating)
        body = self.segments if eating else self.segments[:-1]
        if (nx, nz) in body:
            self.game_over('You hit yourself!')
            return

        # move
        new_seg = (nx, nz)
        self.entities[0].color = color.rgb(60, 200, 90)  # old head becomes body
        head_ent = self.make_entity(new_seg, head=True)
        self.entities.insert(0, head_ent)
        self.segments.insert(0, new_seg)

        if eating:
            self.score += 1
            self.update_score_text()
            self.spawn_food()
        else:
            self.segments.pop()
            tail_ent = self.entities.pop()
            destroy(tail_ent)

    def game_over(self, reason):
        self.over = True
        msg_text.text = f'GAME OVER - {reason}\nPress R to restart'

    def win(self):
        self.over = True
        msg_text.text = 'YOU WIN!\nPress R to restart'

    def update(self):
        if self.over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.speed():
            self.move_timer = 0.0
            self.step()
        # pulse the food
        if self.food_entity:
            s = 0.75 + 0.15 * abs(sin(time.time() * 6))
            self.food_entity.scale = (s, s, s)
            self.food_entity.rotation_y += 90 * time.dt


game = SnakeGame()


def update():
    game.update()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r' and game.over:
        game.reset()


app.run()
