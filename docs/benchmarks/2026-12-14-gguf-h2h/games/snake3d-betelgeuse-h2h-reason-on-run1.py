from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# --- Camera looking down at an angle ---
camera.position = (0, 17, 17)
camera.rotation = (45, 0, 0)

# --- Ambient light so cubes are visible ---
AmbientLight(color=color.rgb(90, 90, 90))
DirectionalLight(rotation=(50, -30, 0), color=color.rgb(160, 160, 160))

# --- Board ---
Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1, color=color.rgb(35, 85, 35))
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(0.98, 0.02, 0.98),
                   position=(x - (GRID - 1) / 2, 0.01, z - (GRID - 1) / 2),
                   color=color.rgb(48, 100, 48))

# --- Walls ---
wall_color = color.rgb(130, 85, 45)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -GRID / 2), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5,  GRID / 2), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-GRID / 2, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), position=( GRID / 2, 0.5, 0), color=wall_color)

# --- UI ---
score_text = Text(text='', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, parent=camera.ui)
game_over_text = Text(text='', origin=(0, 0), position=(0, 0), scale=2.2,
                      color=color.red, parent=camera.ui, enabled=False)


class SnakeGame:
    def __init__(self):
        self.food = None
        self.food_cell = None
        self.reset()

    def cell_to_world(self, cell):
        return (cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)

    def reset(self):
        # clear old snake / food
        for e in getattr(self, 'segments', []):
            destroy(e)
        if self.food:
            destroy(self.food)

        self.segments = []
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]  # head first
        for i, cell in enumerate(self.snake):
            seg = Entity(model='cube', scale=0.92,
                         position=self.cell_to_world(cell),
                         color=color.lime if i == 0 else color.green)
            self.segments.append(seg)

        self.direction = (1, 0)
        self.score = 0
        self.alive = True
        self.time_since_step = 0.0
        self.interval = 0.25
        self.spawn_food()
        self.update_score()
        game_over_text.enabled = False

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.game_over(won=True)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=self.cell_to_world(self.food_cell),
                           color=color.red)

    def game_over(self, won=False):
        self.alive = False
        if won:
            game_over_text.text = f'YOU WIN!  Score: {self.score}\nPress R to restart'
            game_over_text.color = color.lime
        else:
            game_over_text.text = f'GAME OVER  —  Score: {self.score}\nPress R to restart'
            game_over_text.color = color.red
        game_over_text.enabled = True

    def get_input(self):
        dirs = []
        if held_keys['up arrow'] or held_keys['w']:
            dirs.append((0, -1))
        if held_keys['down arrow'] or held_keys['s']:
            dirs.append((0, 1))
        if held_keys['left arrow'] or held_keys['a']:
            dirs.append((-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            dirs.append((1, 0))
        for d in dirs:
            # ignore reversing into yourself
            if d != (-self.direction[0], -self.direction[1]):
                self.direction = d
                break

    def step(self):
        self.get_input()

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over()
            return

        # self collision
        if new_head in self.snake:
            self.game_over()
            return

        eating = (new_head == self.food_cell)

        # new head segment
        head_seg = Entity(model='cube', scale=0.92,
                          position=self.cell_to_world(new_head),
                          color=color.lime)
        self.segments.append(head_seg)
        self.snake.insert(0, new_head)

        if eating:
            self.score += 1
            self.update_score()
            # speed up gradually
            self.interval = max(0.07, 0.25 - self.score * 0.006)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            tail_cell = self.snake.pop()
            tail_seg = self.segments.pop(0)
            destroy(tail_seg)
            del tail_cell


game = SnakeGame()


def update():
    if not game.alive:
        return
    # spin the food for flair
    if game.food:
        game.food.rotation_y += time.dt * 120
        game.food.y = 0.5 + abs(sin(time.time() * 3)) * 0.2
    game.time_since_step += time.dt
    if game.time_since_step >= game.interval:
        game.time_since_step = 0.0
        game.step()


def input(key):
    if key == 'r':
        game.reset()


app.run()
