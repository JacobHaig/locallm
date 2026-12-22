from ursina import *
import random

GRID = 20
START_INTERVAL = 0.25
MIN_INTERVAL = 0.06

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -18)
camera.rotation_x = 60
Sky(color=color.rgb(15, 15, 30))

# ---- Board ----
floor = Entity(model='plane', scale=(GRID, GRID), y=0,
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.from_hex('#2a2a3a'), collider=None)

wall_mat = color.from_hex('#4a7a4a')
for pos, sc in [((0, .5, GRID / 2 + .25), (GRID + 1, 1, .5)),
                ((0, .5, -GRID / 2 - .25), (GRID + 1, 1, .5)),
                ((GRID / 2 + .25, .5, 0), (.5, 1, GRID + 1)),
                ((-GRID / 2 - .25, .5, 0), (.5, 1, GRID + 1))]:
    Entity(model='cube', position=pos, scale=sc, color=wall_mat, collider=None)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
status_text = Text(text='', position=(0, -0.4), scale=1.4,
                   color=color.gold, origin=(0.5, 0.5))


class Game(Entity):
    def __init__(self):
        super().__init__(update_interval=0.016)
        self.snake = []
        self.food = None
        self.reset()

    def cell_to_world(self, cell):
        return Vec3(cell[0] - GRID / 2 + .5, .5, cell[1] - GRID / 2 + .5)

    def reset(self):
        for e in self.snake:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = []
        mid = GRID // 2
        start = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        for c in start:
            self.snake.append(Entity(model='cube', scale=.9,
                                     color=color.from_hex('#55cc55'),
                                     position=self.cell_to_world(c),
                                     collider=None))
        self.cells = list(start)
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.spawn_food()
        score_text.text = f'Score: {self.score}'
        status_text.text = 'Arrow keys / WASD to steer'

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.cells]
        if not free:
            self.end_game('You win! Press R to play again')
            return
        c = random.choice(free)
        self.food = Entity(model='cube', scale=.8, color=color.red,
                           position=self.cell_to_world(c),
                           rotation_y=45, collider=None)

    def end_game(self, message='GAME OVER - press R to restart'):
        self.game_over = True
        status_text.text = message

    def step(self):
        self.direction = self.next_direction
        head = self.cells[0]
        new = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.end_game()
            return

        eating = self.food and new == (int(self.food.position.x + GRID / 2 - .5),
                                       int(self.food.position.z + GRID / 2 - .5))
        body_to_check = self.cells if eating else self.cells[:-1]
        if new in body_to_check:
            self.end_game()
            return

        # move snake
        head_entity = Entity(model='cube', scale=.9,
                             color=color.from_hex('#77ff77'),
                             position=self.cell_to_world(new), collider=None)
        self.snake.insert(0, head_entity)
        self.cells.insert(0, new)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            tail = self.snake.pop()
            self.cells.pop()
            destroy(tail)

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
        if self.game_over:
            return
        interval = max(MIN_INTERVAL, START_INTERVAL - self.score * 0.004)
        self.move_timer += time.dt
        if self.move_timer >= interval:
            self.move_timer = 0.0
            self.step()


game = Game()

DIRS = {
    'up': Vec3(0, 0, 1), 'w': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0),
}


def input(key):
    if key == 'r':
        game.reset()
        return
    if key in DIRS:
        d = DIRS[key]
        if d + game.direction != Vec3(0, 0, 0):
            game.next_direction = d


app.run()
