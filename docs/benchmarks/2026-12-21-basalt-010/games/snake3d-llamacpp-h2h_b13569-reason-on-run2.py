from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()

# --- Board ---
board = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.from_hex('#2e5d34'), position=(0, 0, 0))

# Walls
wall_color = color.gray
wall_h = 0.6
half = GRID * CELL / 2
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.4), color=wall_color, position=(0, wall_h / 2, half + 0.2))
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.4), color=wall_color, position=(0, wall_h / 2, -half - 0.2))
Entity(model='cube', scale=(0.4, wall_h, GRID * CELL + 0.4), color=wall_color, position=(half + 0.2, wall_h / 2, 0))
Entity(model='cube', scale=(0.4, wall_h, GRID * CELL + 0.4), color=wall_color, position=(-half - 0.2, wall_h / 2, 0))

# --- Camera ---
camera.position = (0, 24, -20)
camera.rotation_x = 55

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0), anchor='center')

# --- Game state ---
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []
        self.snake_entities = []
        mid = GRID // 2
        self.snake_cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]  # head first
        self.direction = Vec3(1, 0, 0)
        self.pending_direction = self.direction
        self.score = 0
        self.game_over = False
        self.speed = 4.0  # steps per second
        self.move_timer = 0
        self.move_interval = 1.0 / self.speed
        for i, (x, z) in enumerate(self.snake_cells):
            c = Entity(model='cube', scale=(CELL * 0.95,) * 3,
                       color=color.lime if i == 0 else color.green,
                       position=self.cell_pos(x, z))
            self.snake_entities.append(c)
        score_text.text = 'Score: 0'
        msg_text.text = ''
        self.spawn_food()

    @staticmethod
    def cell_pos(x, z):
        return Vec3((x - GRID / 2 + 0.5) * CELL, CELL / 2, (z - GRID / 2 + 0.5) * CELL)

    def free_cells(self):
        occupied = set(self.snake_cells)
        return [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]

    def spawn_food(self):
        free = self.free_cells()
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        if not self.food_entity:
            self.food_entity = Entity(model='cube', scale=(CELL * 0.7,) * 3,
                                      color=color.red)
        self.food_entity.position = self.cell_pos(*self.food_cell)
        self.food_entity.rotation_y = 0

    def set_direction(self, new_dir):
        # prevent reversing
        if new_dir + self.direction == Vec3(0, 0, 0):
            return
        self.pending_direction = new_dir

    def end_game(self):
        self.game_over = True
        msg_text.text = 'GAME OVER\nScore: %d\n\nPress R to restart' % self.score

    def step(self):
        if self.game_over:
            return

        self.direction = self.pending_direction

        head_x, head_z = self.snake_cells[0]
        new_head = (head_x + int(self.direction.x), head_z + int(self.direction.z))

        # wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game()
            return

        # self collision (tail will move away unless eating)
        eating = new_head == self.food_cell
        body_to_check = self.snake_cells if eating else self.snake_cells[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        # move: insert head
        self.snake_cells.insert(0, new_head)
        if eating:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.speed += 0.15
            self.move_interval = 1.0 / self.speed
            self.spawn_food()
            head = self.snake_entities[0]
            head.color = color.lime
            new_seg = Entity(model='cube', scale=(CELL * 0.95,) * 3,
                             color=color.green,
                             position=self.cell_pos(*self.snake_cells[-1]))
            self.snake_entities.append(new_seg)
        else:
            self.snake_cells.pop()
            tail = self.snake_entities.pop()
            destroy(tail)

        # update entity positions and colors
        self.snake_entities[0].color = color.lime
        for i, ent in enumerate(self.snake_entities[1:], start=1):
            ent.color = color.green
        for ent, (x, z) in zip(self.snake_entities, self.snake_cells):
            ent.position = self.cell_pos(x, z)

    def update(self):
        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = CELL * 0.5 + 0.1 * abs(sin(time.time * 4))
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()


game = Game()

# --- Input ---
def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()

def update():
    game.update()

app.run()
