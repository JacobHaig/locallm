from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.25   # seconds per move at start
MIN_INTERVAL = 0.08    # fastest speed
SPEEDUP_PER_FOOD = 0.008

def to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


class SnakeGame(Application):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        window.title = '3D Snake'
        window.color = Color(0.08, 0.1, 0.08)
        camera.position = (0, 22, 18)
        camera.look_at(Vec3(0, 0, 0))

        self.snake_entities = []
        self.food = None
        self.food_cell = None
        self.game_over = False

        self.build_board()

        self.score_text = Text(text='', parent=camera.ui,
                               position=(-0.85, 0.45), scale=1.4, color=color.white)
        self.over_text = Text(text='', parent=camera.ui,
                              origin=(0, 0), scale=2.5, color=color.red)

        self.reset_game()

    def build_board(self):
        Entity(model='plane', scale=(GRID, 1, GRID), y=-0.05,
               color=Color(0.18, 0.45, 0.22))
        wall = Color(0.45, 0.3, 0.18)
        w = GRID / 2
        Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.6), position=(0, 0.3, -w - 0.3), color=wall)
        Entity(model='cube', scale=(GRID + 0.6, 0.6, 0.6), position=(0, 0.3, w + 0.3), color=wall)
        Entity(model='cube', scale=(0.6, 0.6, GRID + 0.6), position=(-w - 0.3, 0.3, 0), color=wall)
        Entity(model='cube', scale=(0.6, 0.6, GRID + 0.6), position=(w + 0.3, 0.3, 0), color=wall)

    def reset_game(self):
        for seg in self.snake_entities:
            destroy(seg)
        if self.food:
            destroy(self.food)

        self.snake_entities = []
        self.snake_cells = [(10, 10), (10, 11), (10, 12)]
        for cell in self.snake_cells:
            e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                       position=to_world(cell), color=color.green)
            self.snake_entities.append(e)
        self.snake_entities[0].color = color.light_green

        self.direction = Vec2(0, -1)
        self.pending = Vec2(0, -1)
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.over_text.text = ''
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.food = None
            self.food_cell = None
            self.end_game('YOU WIN! Press R to restart')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=to_world(self.food_cell), color=color.yellow)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self, message='GAME OVER — press R to restart'):
        self.game_over = True
        self.over_text.text = message

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key == 'r':
            self.reset_game()
            return

        dirs = {
            'up': (0, -1), 'w': (0, -1),
            'down': (0, 1), 's': (0, 1),
            'left': (-1, 0), 'a': (-1, 0),
            'right': (1, 0), 'd': (1, 0),
        }
        if key in dirs:
            dx, dz = dirs[key]
            # block reversing into itself
            if (dx, dz) == (-self.direction.x, -self.direction.y):
                return
            self.pending = Vec2(dx, dz)

    def step(self):
        self.direction = self.pending
        hx, hz = self.snake_cells[0]
        nx, nz = hx + self.direction.x, hz + self.direction.y

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game()

        eating = (self.food_cell is not None and (nx, nz) == self.food_cell)

        # self collision (tail cell vacates this step unless we grow)
        occupied = set(self.snake_cells)
        if not eating:
            occupied.discard(self.snake_cells[-1])
        if (nx, nz) in occupied:
            return self.end_game()

        # move snake
        self.snake_cells.insert(0, (nx, nz))
        head = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                      position=to_world((nx, nz)), color=color.light_green)
        self.snake_entities.insert(0, head)

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP_PER_FOOD)
            self.update_score()
            self.spawn_food()
        else:
            tail = self.snake_entities.pop()
            destroy(tail)

    def update(self):
        if self.food:
            self.food.rotation.y += time.dt * 90
            self.food.y = 0.5 + (1 if False else 0) + 0.15 * abs(sin(time.time() * 3))

        if self.game_over:
            return

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


if __name__ == '__main__':
    SnakeGame().run()
