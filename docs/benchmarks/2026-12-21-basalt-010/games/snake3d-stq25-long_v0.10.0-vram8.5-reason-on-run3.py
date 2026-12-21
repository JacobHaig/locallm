from ursina import *
import random
from ursina.shaders import lit_with_shadows_shader

GRID = 20
BASE_SPEED = 0.25      # seconds per step
MIN_SPEED = 0.08
STEP_DECREASE = 0.006  # speed-up per food eaten

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------- Camera looking down at an angle ----------------
camera.position = (0, 22, -24)
camera.rotation = (42, 0, 0)

DirectionalLight()
AmbientLight()

# ---------------- Board ----------------
board_parent = Entity()
for i in range(GRID):
    for j in range(GRID):
        color = color.gray if (i + j) % 2 == 0 else color.dark_gray
        Entity(model='cube', scale=(1, 0.1, 1),
               position=(i - GRID / 2 + 0.5, -0.05, j - GRID / 2 + 0.5),
               color=color, parent=board_parent, collider='box')

# border walls (visual)
wall_color = color.brown
for i in range(GRID):
    x = i - GRID / 2 + 0.5
    Entity(model='cube', scale=(1, 0.6, 0.3), position=(x, 0.3, -GRID / 2 - 0.15), color=wall_color, parent=board_parent)
    Entity(model='cube', scale=(1, 0.6, 0.3), position=(x, 0.3,  GRID / 2 + 0.15), color=wall_color, parent=board_parent)
    Entity(model='cube', scale=(0.3, 0.6, 1), position=(-GRID / 2 - 0.15, 0.3, x), color=wall_color, parent=board_parent)
    Entity(model='cube', scale=(0.3, 0.6, 1), position=( GRID / 2 + 0.15, 0.3, x), color=wall_color, parent=board_parent)

def cell_pos(cell):
    """Grid cell (0..19, 0..19) -> world (x, z)"""
    return (cell[0] - GRID / 2 + 0.5, cell[1] - GRID / 2 + 0.5)

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.0, color=color.azure)
game_over_text = Text(text='', origin=(0, 0), position=(0, 0), scale=2.2, color=color.red)

# ---------------- Game ----------------
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.setup()

    def setup(self):
        self.game_over = False
        self.score = 0
        self.move_timer = 0.0
        self.move_interval = BASE_SPEED

        mid = GRID // 2
        # cells list: head first
        self.cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec3(1, 0, 0)   # x,z plane
        self.next_direction = Vec3(1, 0, 0)

        # snake body meshes
        self.body_entities = []
        for i, cell in enumerate(self.cells):
            c = color.lime if i == 0 else color.green
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=(*cell_pos(cell), 0.5), color=c)
            self.body_entities.append(e)

        self.food = None
        self.spawn_food()
        game_over_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1.0x'

    def free_cells(self):
        occupied = set(self.cells)
        return [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]

    def spawn_food(self):
        if self.food:
            destroy(self.food)
            self.food = None
        free = self.free_cells()
        if not free:
            self.end_game()  # board full - you win-ish
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(*cell_pos(cell), 0.5), color=color.red)
        self.food.cell = cell

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'

    def try_turn(self, new_dir):
        # ignore direct reversal
        if new_dir == -self.direction:
            return
        self.next_direction = new_dir

    def step(self):
        self.direction = self.next_direction

        head = self.cells[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # wall collision
        nx, ny = new_head
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.end_game()
            return

        # self collision (tail cell will move away unless we eat)
        will_eat = (new_head == self.food.cell)
        check_cells = self.cells if will_eat else self.cells[:-1]
        if new_head in check_cells:
            self.end_game()
            return

        # move: prepend new head
        self.cells.insert(0, new_head)

        # add visual segment
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                   position=(*cell_pos(new_head), 0.5), color=color.lime)
        self.body_entities.insert(0, e)

        if will_eat:
            self.score += 1
            self.move_interval = max(MIN_SPEED, self.move_interval - STEP_DECREASE)
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {BASE_SPEED / self.move_interval:.1f}x'
            self.spawn_food()
        else:
            old = self.cells.pop()
            tail = self.body_entities.pop()
            destroy(tail)

        # reposition all meshes
        for e, cell in zip(self.body_entities, self.cells):
            e.position = (*cell_pos(cell), 0.5)

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0.0
            self.step()

game = SnakeGame()

# ---------------- Input ----------------
def input(key):
    if key in ('up arrow', 'w'):
        game.try_turn(Vec3(0, 0, 1))    # +z on grid
    elif key in ('down arrow', 's'):
        game.try_turn(Vec3(0, 0, -1))   # -z on grid
    elif key in ('left arrow', 'a'):
        game.try_turn(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.try_turn(Vec3(1, 0, 0))
    elif key == 'r':
        game.setup()

app.run()
