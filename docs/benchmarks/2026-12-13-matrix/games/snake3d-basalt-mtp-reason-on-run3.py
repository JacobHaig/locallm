from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.borderless = False
window.exit_on_button_press = False

# --- Board ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.from_hex('#2a5d34'),
               position=(0, -0.05, 0))

# border walls
wall_color = color.from_hex('#7a5230')
Entity(model='cube', scale=(GRID + 1, 0.6, 0.5), color=wall_color, position=(0, 0.25, GRID / 2 + 0.25))
Entity(model='cube', scale=(GRID + 1, 0.6, 0.5), color=wall_color, position=(0, 0.25, -GRID / 2 - 0.25))
Entity(model='cube', scale=(0.5, 0.6, GRID + 1), color=wall_color, position=(GRID / 2 + 0.25, 0.25, 0))
Entity(model='cube', scale=(0.5, 0.6, GRID + 1), color=wall_color, position=(-GRID / 2 - 0.25, 0.25, 0))

# checker pattern on floor
for gx in range(GRID):
    for gy in range(GRID):
        if (gx + gy) % 2 == 0:
            Entity(model='plane', scale=(1, 1), color=color.rgba(0, 0, 0, 40),
                   position=(cell_x(gx), 0.001, cell_z(gy)))

def cell_x(gx):
    return gx - (GRID - 1) / 2

def cell_z(gy):
    return gy - (GRID - 1) / 2

# --- Camera ---
camera.position = (0, 20, -16)
camera.rotation = (52, 0, 0)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, anchor=Anchor.center)

# --- Game state ---
SNAKE_COLOR = color.lime
HEAD_COLOR = color.from_hex('#4caf50')
FOOD_COLOR = color.red


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.clear_board()
        self.snake_cells = [(10, 10), (9, 10), (8, 10)]  # head first
        self.direction = (1, 0)  # (dx, dy)
        self.pending_direction = (1, 0)
        self.direction_queue = []
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.base_speed = 0.22  # seconds per move
        self.food = None
        self.spawn_food()
        self.build_snake_entities()
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        speed_text.text = ''

    def clear_board(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        self.snake_entities = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

    def build_snake_entities(self):
        for i, (gx, gy) in enumerate(self.snake_cells):
            ent = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                         position=(cell_x(gx), 0.5, cell_z(gy)),
                         color=HEAD_COLOR if i == 0 else SNAKE_COLOR)
            self.snake_entities.append(ent)

    def current_speed(self):
        speed = self.base_speed - self.score * 0.006
        return max(0.07, speed)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake_cells]
        if not free:
            self.win()
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(cell_x(cell[0]), 0.5, cell_z(cell[1])),
                           color=FOOD_COLOR)
        self.food.rotation_y = 45

    def queue_direction(self, new_dir):
        last = self.direction_queue[-1] if self.direction_queue else self.direction
        if (new_dir[0] + last[0], new_dir[1] + last[1]) != (0, 0):
            if len(self.direction_queue) < 2:
                self.direction_queue.append(new_dir)

    def step(self):
        if self.direction_queue:
            self.direction = self.direction_queue.pop(0)

        hx, hy = self.snake_cells[0]
        nx = hx + self.direction[0]
        ny = hy + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            return self.die()

        new_head = (nx, ny)
        # self collision (tail cell will move away unless we grow this step)
        will_grow = (new_head == (self.food.x, self.food.z) and self.food is not None
                     and round(self.food.x) == nx and round(self.food.z) == ny)
        food_cell = None
        if self.food is not None:
            fx = round(self.food.x)
            fz = round(self.food.z)
            if (fx, fz) == new_head:
                food_cell = (fx, fz)
        tail_cells = self.snake_cells if food_cell is None else self.snake_cells[:-1]
        if new_head in tail_cells:
            return self.die()

        # move snake
        self.snake_cells.insert(0, new_head)
        if food_cell is not None:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {1 / self.current_speed():.1f} moves/s'
            destroy(self.food)
            self.food = None
            self.spawn_food()
            # add new tail segment entity
            tx, ty = self.snake_cells[-1]
            self.snake_entities.append(
                Entity(model='cube', scale=(0.95, 0.95, 0.95),
                       position=(cell_x(tx), 0.5, cell_z(ty)), color=SNAKE_COLOR))
        else:
            self.snake_cells.pop()

        # update entities
        for i, ent in enumerate(self.snake_entities):
            gx, gy = self.snake_cells[i]
            ent.position = (cell_x(gx), 0.5, cell_z(gy))
        self.snake_entities[0].color = HEAD_COLOR

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER - press R to restart'
        for ent in self.snake_entities:
            ent.color = color.from_hex('#8b0000')

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN! - press R to restart'


game = Game()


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


def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    interval = game.current_speed()
    while game.move_timer >= interval and not game.game_over:
        game.move_timer -= interval
        game.step()
    # food spin animation
    if game.food is not None:
        game.food.rotation_y += 90 * time.dt


if __name__ == '__main__':
    app.run()
