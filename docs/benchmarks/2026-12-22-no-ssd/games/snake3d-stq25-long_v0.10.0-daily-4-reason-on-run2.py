from ursina import *
import random

# ---------------------------------------------------------------- settings
GRID = 20                 # 20 x 20 board
BASE_STEP = 0.22          # seconds per move at the start
MIN_STEP = 0.07           # fastest allowed move
STEP_PER_POINT = 0.007    # how much faster each point makes you

app = Ursina()
window.title = '3D Snake'
window.size = (1280, 720)
window.color = color.rgb(16, 18, 26)
window.exit_button.visible = False
window.fps_counter.enabled = False

DirectionalLight()
camera.position = (0, 27, -23)
camera.rotation = (52, 0, 0)


def cell_pos(gx, gz, y=0.5):
    """world position of a grid cell"""
    return Vec3(gx - GRID / 2 + 0.5, y, gz - GRID / 2 + 0.5)


# ---------------------------------------------------------------- game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.build_ui()
        self.head = Entity(model='cube', scale=0.95, color=color.rgb(120, 220, 90))
        self.food = Entity(model='cube', scale=0.8, color=color.rgb(235, 70, 70))
        self.reset()

    # ---------------------------------------------------- static scenery
    def build_board(self):
        Entity(model='cube', color=color.rgb(45, 72, 45),
               scale=(GRID, 1, GRID), position=(0, -0.5, 0))

        line = color.rgb(72, 104, 72)
        for i in range(GRID + 1):
            p = i - GRID / 2
            Entity(model='cube', color=line, scale=(0.05, 0.03, GRID), position=(p, 0.02, 0))
            Entity(model='cube', color=line, scale=(GRID, 0.03, 0.05), position=(0, 0.02, p))

        wc = color.rgb(130, 140, 165)
        Entity(model='cube', color=wc, scale=(1, 1, GRID + 2), position=(-(GRID / 2 + 0.5), 0, 0))
        Entity(model='cube', color=wc, scale=(1, 1, GRID + 2), position=(GRID / 2 + 0.5, 0, 0))
        Entity(model='cube', color=wc, scale=(GRID + 2, 1, 1), position=(0, 0, -(GRID / 2 + 0.5)))
        Entity(model='cube', color=wc, scale=(GRID + 2, 1, 1), position=(0, 0, GRID / 2 + 0.5))

    def build_ui(self):
        self.score_text = Text('', parent=camera.ui, position=(-0.87, 0.45),
                               scale=1.5, color=color.rgb(255, 210, 90))
        self.speed_text = Text('', parent=camera.ui, position=(-0.87, 0.39),
                               scale=1.1, color=color.gray)
        Text('Arrows / WASD  -  steer        R  -  restart        P  -  pause',
             parent=camera.ui, position=(-0.87, -0.45), scale=1.05, color=color.gray)
        self.over_text = Text('', parent=camera.ui, position=(0, 0.06),
                              scale=2.2, color=color.rgb(255, 80, 80))

    # ---------------------------------------------------- state
    def reset(self):
        destroy(self.head)
        self.head = Entity(model='cube', scale=0.95, color=color.rgb(120, 220, 90))

        for e in getattr(self, 'body', []):
            destroy(e)
        self.body = []

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_dir = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.dead = False
        self.paused = False
        self.step_time = BASE_STEP

        self.head.position = cell_pos(*self.snake[0])
        self.spawn_food()
        self.over_text.text = ''
        self.update_hud()

    def update_hud(self):
        self.score_text.text = f'Score: {self.score}     Length: {len(self.snake)}'
        self.speed_text.text = f'Speed: {1 / self.step_time:.1f} cells / sec'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.finish('YOU WIN!\n\nPress R to restart')
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_pos(*self.food_pos)

    def finish(self, message):
        self.dead = True
        self.head.color = color.rgb(235, 70, 70)
        self.over_text.text = message

    # ---------------------------------------------------- one grid step
    def do_step(self):
        self.direction = self.next_dir
        old_head = self.snake[0]
        new = (old_head[0] + self.direction[0], old_head[1] + self.direction[1])

        gx, gz = new
        if not (0 <= gx < GRID and 0 <= gz < GRID):
            return self.finish(f'GAME OVER\n\nScore: {self.score}\n\nPress R to restart')

        eating = (new == self.food_pos)
        cells_to_check = self.snake if eating else self.snake[:-1]
        if new in cells_to_check:
            return self.finish(f'GAME OVER\n\nScore: {self.score}\n\nPress R to restart')

        self.snake.insert(0, new)
        self.head.position = cell_pos(*new)

        if eating:
            self.score += 1
            self.step_time = max(MIN_STEP, BASE_STEP - self.score * STEP_PER_POINT)
            self.body.append(Entity(model='cube', scale=0.9,
                                    color=color.rgb(70, 170, 240),
                                    position=cell_pos(*old_head)))
            self.spawn_food()
        else:
            tail = self.body.pop()
            self.snake.pop()
            destroy(tail)

        self.update_hud()

    # ---------------------------------------------------- loop
    def update(self):
        self.food.rotation_y += time.dt * 120
        self.food.rotation_x += time.dt * 60
        self.food.position.y = 0.5 + sin(time.time() * 4) * 0.1

        if self.dead or self.paused:
            return

        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.do_step()


game = SnakeGame()

# ---------------------------------------------------------------- input
DIRS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def set_direction(d):
    dx, dz = d
    if game.dead:
        return
    if (dx, dz) == (-game.direction[0], -game.direction[1]):
        return          # no 180 degree turns
    game.next_dir = d


def input(key):
    if key == 'r':
        game.reset()
    elif key == 'p':
        if game.dead:
            return
        game.paused = not game.paused
        game.over_text.text = '' if not game.paused else 'PAUSED\n\nPress P to resume'
    elif key in DIRS:
        set_direction(DIRS[key])


app.run()
