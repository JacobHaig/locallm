from ursina import *
import random

GRID = 20
OFF = (GRID - 1) / 2.0
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07


def cell_pos(cell):
    return Vec3(cell[0] - OFF, 0.5, cell[1] - OFF)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation_x = 55

DirectionalLight(y_rot=45, x_rot=50, shadows=False)
AmbientLight(intensity=0.4)

# floor
Entity(model='plane', scale=GRID, color=color.rgb(35, 95, 45))

# grid lines
for i in range(GRID + 1):
    x = i - GRID / 2.0
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(x, 0.011, 0),
           color=color.rgb(70, 140, 80), unlit=True)
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.011, x),
           color=color.rgb(70, 140, 80), unlit=True)

# walls
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, -GRID / 2 - 0.25), color=color.gray)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, GRID / 2 + 0.25), color=color.gray)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-GRID / 2 - 0.25, 0.6, 0), color=color.gray)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(GRID / 2 + 0.25, 0.6, 0), color=color.gray)


class SnakeGame:
    def __init__(self):
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
        self.hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                              position=(-0.85, -0.46), scale=1.2,
                              color=color.rgba(255, 255, 255, 180))
        self.game_over_text = Text(text='GAME OVER\nPress R to restart',
                                   position=(0, 0.15), scale=3.5,
                                   color=color.red, origin=(0, 0), enabled=False)
        self.snake_entities = []
        self.food = None
        self.food_cell = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.cells = [(10, 10), (9, 10), (8, 10)]
        self.dir = (1, 0)
        self.timer = 0.0
        self.interval = START_INTERVAL
        self.game_over = False
        self.score = 0

        for i, c in enumerate(self.cells):
            e = Entity(model='cube', scale=0.9, position=cell_pos(c),
                       color=color.lime if i == 0 else color.green)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()
        self.game_over_text.enabled = False

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.85, position=cell_pos(self.food_cell),
                           color=color.red)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def get_input_dir(self):
        if held_keys['w'] or held_keys['up arrow']:
            return (0, 1)
        if held_keys['s'] or held_keys['down arrow']:
            return (0, -1)
        if held_keys['a'] or held_keys['left arrow']:
            return (-1, 0)
        if held_keys['d'] or held_keys['right arrow']:
            return (1, 0)
        return None

    def tick(self):
        nd = self.get_input_dir()
        if nd and (nd[0] != -self.dir[0] or nd[1] != -self.dir[1]):
            self.dir = nd

        head = self.cells[0]
        new = (head[0] + self.dir[0], head[1] + self.dir[1])

        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID) or new in self.cells:
            self.end_game()
            return

        ate = (new == self.food_cell)
        self.cells.insert(0, new)

        if ate:
            old_tail = self.cells[-1]
            self.snake_entities.append(
                Entity(model='cube', scale=0.9, position=cell_pos(old_tail),
                       color=color.green))
            self.score += 1
            self.interval = max(MIN_INTERVAL, START_INTERVAL - self.score * 0.006)
            self.update_score()
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.snake_entities.pop())

        for e, c in zip(self.snake_entities, self.cells):
            e.position = cell_pos(c)

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True
        if self.food:
            destroy(self.food)
            self.food = None

    def animate(self, dt):
        if self.food:
            self.food.rotation_y += dt * 120
            s = 0.75 + 0.12 * abs(sin(time.time() * 6))
            self.food.scale = s


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.game = SnakeGame()

    def update(self):
        g = self.game
        g.animate(time.dt)

        if held_keys['r'] and g.game_over:
            g.reset()
            return

        if g.game_over:
            return

        g.timer += time.dt
        while g.timer >= g.interval and not g.game_over:
            g.timer -= g.interval
            g.tick()


game = Game()

app.run()
