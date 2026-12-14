from ursina import *
from ursina.prefabs.button import Button
import random

GRID = 20
CELL = 1.0
START_SPEED = 0.22      # seconds per step
MIN_SPEED = 0.08
SPEED_STEP = 0.004

app = Ursina()
window.title = '3D Snake'
window.borderless = False
window.exit_on_esc = False
scene.color = color.rgb(20, 20, 30)

# ---------- Camera looking down at an angle ----------
camera.position = (0, 24, -17)
camera.rotation = (53, 0, 0)

# ---------- Board ----------
board_size = GRID * CELL
Entity(model='cube', scale=(board_size, 0.2, board_size), y=-0.1,
       color=color.rgb(35, 70, 35), collider='box')
# border walls (visual)
wall_h = 0.6
for pos, scale in [((0,  board_size/2 + 0.25), (board_size + 1, wall_h, 0.5)),
                   ((0, -board_size/2 - 0.25), (board_size + 1, wall_h, 0.5))]:
    Entity(model='cube', position=(pos[0], wall_h/2, pos[1]), scale=scale,
           color=color.rgb(120, 90, 50))
    Entity(model='cube', position=(pos[1], wall_h/2, pos[0]), scale=(scale[2], scale[1], scale[0]),
           color=color.rgb(120, 90, 50))

# checker tiles
tile_mat_a = color.rgb(45, 90, 45)
tile_mat_b = color.rgb(55, 105, 55)
for gx in range(GRID):
    for gz in range(GRID):
        c = tile_mat_a if (gx + gz) % 2 == 0 else tile_mat_b
        Entity(model='cube', position=grid_to_world(gx, gz) if False else
               ((gx - GRID/2 + 0.5) * CELL, 0.01, (gz - GRID/2 + 0.5) * CELL),
               scale=(0.98, 0.02, 0.98), color=c)

def grid_to_world(gx, gz):
    return Vec3((gx - GRID/2 + 0.5) * CELL, 0.35, (gz - GRID/2 + 0.5) * CELL)

# ---------- Snake / Food entities ----------
head_mat = color.rgb(255, 200, 0)
body_mat = color.rgb(60, 180, 60)
food_mat = color.rgb(220, 50, 50)

snake_parts = []
food = Entity(model='cube', scale=(0.8, 0.8, 0.8), color=food_mat)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.4, color=color.gray)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.85, -0.45), scale=1.2, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

# ---------- Game state ----------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in snake_parts:
            destroy(e)
        snake_parts.clear()
        cx, cz = GRID // 2, GRID // 2
        self.cells = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]  # head first
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.grow = 0
        self.score = 0
        self.speed = START_SPEED
        self.alive = True
        self.timer = 0.0
        self.food = None

        for i, (gx, gz) in enumerate(self.cells):
            e = Entity(model='cube', position=grid_to_world(gx, gz),
                       scale=(0.9, 0.7, 0.9),
                       color=head_mat if i == 0 else body_mat)
            snake_parts.append(e)

        game_over_text.enabled = False
        spawn_food()
        update_hud()

    def queue_direction(self, d):
        # no reversing
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return
        self.pending = d

    def step(self):
        self.direction = self.pending
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            return self.die()

        new_head = (nx, nz)
        body_to_check = self.cells if self.grow > 0 else self.cells[:-1]
        if new_head in body_to_check:
            return self.die()

        self.cells.insert(0, new_head)
        if self.grow > 0:
            self.grow -= 0  # keep tail (growth handled by not popping)
            grew = True
        else:
            grew = False

        ate = (new_head == self.food)
        if ate:
            self.score += 1
            self.grow += 1
            self.speed = max(MIN_SPEED, self.speed - SPEED_STEP)
            spawn_food()
            update_hud()

        # rebuild visuals
        for i, (gx, gz) in enumerate(self.cells):
            if i < len(snake_parts):
                snake_parts[i].position = grid_to_world(gx, gz)
                snake_parts[i].color = head_mat if i == 0 else body_mat
            else:
                snake_parts.append(Entity(model='cube', position=grid_to_world(gx, gz),
                                          scale=(0.9, 0.7, 0.9), color=body_mat))

        if not ate and self.grow == 0:
            # remove tail
            tail = snake_parts.pop()
            destroy(tail)
        elif self.grow > 0:
            self.grow -= 1

    def die(self):
        self.alive = False
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True
        head_mat_color = color.rgb(255, 60, 60)
        if snake_parts:
            snake_parts[0].color = head_mat_color

def spawn_food():
    free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in game.cells]
    if not free:
        game.die()
        return
    game.food = random.choice(free)
    food.position = grid_to_world(*game.food)
    food.y = 0.45

def update_hud():
    score_text.text = f'Score: {game.score}'
    speed_text.text = f'Speed: {1.0 / game.speed:.1f} steps/s   Length: {len(game.cells)}'

game = Game()

# ---------- Input ----------
def input(key):
    if key in ('up arrow', 'w'):
        game.queue_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.queue_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.queue_direction((1, 0))
    elif key == 'r':
        game.reset()

# ---------- Main loop ----------
def update():
    food.rotation_y += time.dt * 90
    food.y = 0.45 + abs(sin(time.time() * 3)) * 0.15

    if game.alive:
        game.timer += time.dt
        while game.timer >= game.speed:
            game.timer -= game.speed
            game.step()
            if not game.alive:
                break

app.run()
