from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.22   # seconds per step at start
MIN_INTERVAL = 0.07    # fastest speed

def cell_to_world(cell):
    gx, gy = cell
    return Vec3(gx - (GRID - 1) / 2, 0, gy - (GRID - 1) / 2)

class Game(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.build_ui()
        self.reset()

    def build_board(self):
        # ground
        Entity(model='plane', scale=(GRID, 1, GRID),
               color=color.rgb(34, 100, 50), position=(0, -0.5, 0))
        # checker pattern
        off = (GRID - 1) / 2
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    Entity(model='cube', scale=(1, 0.02, 1),
                           position=(x - off, -0.49, z - off),
                           color=color.rgba(0, 0, 0, 60), collider=None)
        # walls
        wc = color.rgb(120, 80, 40)
        h = GRID / 2
        for pos, scale in [
            ((0, 0, -h - 0.5), (GRID + 2, 1, 1)),
            ((0, 0,  h + 0.5), (GRID + 2, 1, 1)),
            ((-h - 0.5, 0, 0), (1, 1, GRID)),
            (( h + 0.5, 0, 0), (1, 1, GRID)),
        ]:
            Entity(model='cube', position=pos, scale=scale, color=wc)

    def build_ui(self):
        self.score_text = Text('Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.over_text = Text('', origin=(-0.5, 0.5), position=(0, 0),
                              scale=4, color=color.red)
        self.over_text.enabled = False

    def reset(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food', None):
            destroy(self.food)

        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.snake_entities = []
        for i, cell in enumerate(self.snake):
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=cell_to_world(cell) + Vec3(0, 0.05, 0),
                       color=color.lime if i == 0 else color.green,
                       collider='box')
            self.snake_entities.append(e)

        self.dir = (1, 0)
        self.pending = None
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.food_cell = None
        self.food = None

        self.score_text.text = 'Score: 0'
        self.over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                           position=cell_to_world(self.food_cell) + Vec3(0, 0.1, 0),
                           color=color.red, collider='box')

    def end_game(self):
        self.game_over = True
        self.over_text.text = 'GAME OVER\n\nPress R to restart'
        self.over_text.enabled = True

    def current_interval(self):
        return max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.004)

    def update(self):
        # restart
        if held_keys['r']:
            self.reset()
            return

        # steering
        keys = held_keys
        nd = None
        if 'w' in keys or 'arrow_up' in keys:
            nd = (0, 1)
        elif 's' in keys or 'arrow_down' in keys:
            nd = (0, -1)
        elif 'a' in keys or 'arrow_left' in keys:
            nd = (-1, 0)
        elif 'd' in keys or 'arrow_right' in keys:
            nd = (1, 0)
        if nd and (nd[0] != -self.dir[0] or nd[1] != -self.dir[1]):
            self.pending = nd

        # spin the food a bit
        if self.food and not self.game_over:
            self.food.rotation_y += 120 * time.dt
            self.food.y = 0.2 + 0.1 * abs(sin(time.time() * 4))

        if self.game_over:
            return

        self.timer += time.dt
        if self.timer >= self.current_interval():
            self.timer = 0.0
            self.step()

    def step(self):
        if self.pending:
            self.dir = self.pending
            self.pending = None

        hx, hy = self.snake[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        grow = ((nx, ny) == self.food_cell)

        # self collision (tail cell frees up if not growing)
        body_to_check = self.snake if grow else self.snake[:-1]
        if (nx, ny) in body_to_check:
            self.end_game()
            return

        # move
        self.snake.insert(0, (nx, ny))
        if grow:
            self.score += 1
            self.score_text.text = 'Score: %d' % self.score
            new_seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                             color=color.green, collider='box')
            self.snake_entities.append(new_seg)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        # sync entities with snake cells
        for i, e in enumerate(self.snake_entities):
            target = cell_to_world(self.snake[i]) + Vec3(0, 0.05, 0)
            e.position = lerp(e.position, target, 20 * time.dt / self.current_interval())
            e.color = color.lime if i == 0 else color.green

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

Sky(color=(0.4, 0.6, 1.0))
DirectionalLight(y=30, z=10, shadows=True)

camera.position = (0, 20, -15)
camera.rotation = (52, 0, 0)

game = Game()

app.run()
