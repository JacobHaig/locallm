from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random
import sys

GRID = 20
CELL = 1.0
WALL_HEIGHT = 0.5

app = Ursina()

window.title = '3D Snake'
window.borderless = False
window.color = color.rgb(20, 20, 30)

# ---------- World ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(GRID / 2, 0, GRID / 2),
               texture='white_cube', texture_scale=(GRID, GRID), color=color.rgb(60, 110, 60))

# checkerboard-ish grid lines using thin boxes
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(i, 0.01, GRID / 2), color=color.rgb(80, 140, 80))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(GRID / 2, 0.01, i), color=color.rgb(80, 140, 80))

# walls
wall_mat = color.rgb(120, 120, 130)
Entity(model='cube', scale=(GRID + 2 * WALL_HEIGHT, WALL_HEIGHT, WALL_HEIGHT),
       position=(GRID / 2, WALL_HEIGHT / 2, -WALL_HEIGHT / 2), color=wall_mat)
Entity(model='cube', scale=(GRID + 2 * WALL_HEIGHT, WALL_HEIGHT, WALL_HEIGHT),
       position=(GRID / 2, WALL_HEIGHT / 2, GRID + WALL_HEIGHT / 2), color=wall_mat)
Entity(model='cube', scale=(WALL_HEIGHT, WALL_HEIGHT, GRID),
       position=(-WALL_HEIGHT / 2, WALL_HEIGHT / 2, GRID / 2), color=wall_mat)
Entity(model='cube', scale=(WALL_HEIGHT, WALL_HEIGHT, GRID),
       position=(GRID + WALL_HEIGHT / 2, WALL_HEIGHT / 2, GRID / 2), color=wall_mat)

camera.position = (GRID / 2, 22, GRID / 2 + 14)
camera.look_at(Vector3(GRID / 2, 0, GRID / 2))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5), scale=2, color=color.gold)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5), scale=1.4, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), scale=3,
                      color=color.red, enabled=False)

# ---------- Game state ----------
SNAKE_COLOR = color.rgb(255, 200, 40)
HEAD_COLOR = color.rgb(255, 140, 0)
FOOD_COLOR = color.rgb(255, 60, 60)

class SnakeGame:
    def __init__(self):
        self.segments = []          # list of Entity, index 0 = head
        self.cells = []             # list of (x, z), index 0 = head
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.pending_directions = []
        self.score = 0
        self.move_interval = 0.25   # seconds per step
        self.timer = 0.0
        self.game_over = False
        self.food = None
        self.build_snake()
        self.spawn_food()

    def cell_to_world(self, cell):
        return (cell[0] + 0.5, 0.5, cell[1] + 0.5)

    def build_snake(self):
        start = [(5, 10), (4, 10), (3, 10)]
        for i, c in enumerate(start):
            pos = self.cell_to_world(c)
            seg = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=pos,
                         color=HEAD_COLOR if i == 0 else SNAKE_COLOR)
            self.segments.append(seg)
            self.cells.append(c)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.cells]
        if not free:
            self.win()
            return
        c = random.choice(free)
        if self.food:
            destroy(self.food)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=self.cell_to_world(c), color=FOOD_COLOR)
        self.food.animation_speed = 2
        self.food.animate('y', 0.9, duration=0.6, direction='both', loop=True)

    def queue_direction(self, d):
        if self.game_over:
            return
        last = self.pending_directions[-1] if self.pending_directions else self.direction
        # forbid reversing directly
        if d.x == -last.x and d.z == -last.z:
            return
        if d == last:
            return
        if len(self.pending_directions) < 2:
            self.pending_directions.append(d)

    def step(self):
        if self.pending_directions:
            self.direction = self.pending_directions.pop(0)

        head = self.cells[0]
        new_cell = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # wall collision
        nx, nz = new_cell
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        grew = new_cell == (int(round(self.food.position.x - 0.5)),
                            int(round(self.food.position.z - 0.5)))

        # self collision (tail cell will move away unless growing)
        check_cells = self.cells if grew else self.cells[:-1]
        if new_cell in check_cells:
            self.die()
            return

        # move head
        new_seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=self.cell_to_world(new_cell), color=SNAKE_COLOR)
        self.segments.insert(0, new_seg)
        self.cells.insert(0, new_cell)
        self.segments[0].color = HEAD_COLOR
        if len(self.segments) > 1:
            self.segments[-1].color = SNAKE_COLOR

        if grew:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_interval = max(0.07, 0.25 - self.score * 0.008)
            speed_text.text = f'Speed: {(1 / self.move_interval):.1f} cells/s'
            self.spawn_food()
        else:
            tail = self.segments.pop()
            destroy(tail)
            self.cells.pop()

    def die(self):
        self.game_over = True
        game_over_text.enabled = True
        for seg in self.segments:
            seg.color = color.rgb(200, 40, 40)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        if self.food:
            destroy(self.food)
        self.segments.clear()
        self.cells.clear()
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.pending_directions.clear()
        self.score = 0
        self.move_interval = 0.25
        self.timer = 0.0
        self.game_over = False
        self.food = None
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False
        game_over_text.text = 'GAME OVER\nPress R to restart'
        self.build_snake()
        self.spawn_food()

    def update(self, time_elapsed):
        if self.game_over:
            return
        self.timer += time_elapsed
        while self.timer >= self.move_interval:
            self.timer -= self.move_interval
            self.step()
            if self.game_over:
                break

game = SnakeGame()

def update():
    game.update(time.dt)

def input(key):
    if key in ('up arrow', 'w'):
        game.queue_direction(Vec3(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.queue_direction(Vec3(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.queue_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.queue_direction(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()

app.run()
