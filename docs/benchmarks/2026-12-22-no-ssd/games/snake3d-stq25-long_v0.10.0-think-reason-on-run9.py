from ursina import *
import random

GRID = 20

def to_world(x, y):
    return Vec3(x - (GRID - 1) / 2, 0.5, y - (GRID - 1) / 2)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food = None
        self.food_cell = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake_entities = []

        mid = GRID // 2
        self.positions = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec2(1, 0)
        self.pending_dir = Vec2(1, 0)
        self.score = 0
        self.interval = 0.25
        self.timer = 0.0
        self.game_over = False

        for (x, y) in self.positions:
            e = Entity(model='cube', color=color.green, scale=0.9, position=to_world(x, y))
            self.snake_entities.append(e)
        self.snake_entities[0].color = color.lime

        self.spawn_food()
        self.score_text.text = 'Score: 0'
        self.game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.positions)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.game_over = True
            self.game_over_text.text = 'YOU WIN! Press R to restart'
            self.game_over_text.enabled = True
            return
        x, y = random.choice(free)
        self.food_cell = (x, y)
        self.food = Entity(model='cube', color=color.red, scale=0.8, position=to_world(x, y))

    def set_direction(self, d):
        new = Vec2(d)
        if new == -self.direction:
            return
        self.pending_dir = new

    def die(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER  -  press R to restart'
        self.game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.dark_red

    def step(self):
        self.direction = self.pending_dir
        hx, hy = self.positions[0]
        nx = hx + int(self.direction.x)
        ny = hy + int(self.direction.y)

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            return self.die()

        eating = (nx, ny) == self.food_cell
        collision_cells = self.positions if eating else self.positions[:-1]
        if (nx, ny) in collision_cells:
            return self.die()

        old_head = self.snake_entities[0]
        old_head.color = color.green

        self.positions.insert(0, (nx, ny))
        head = Entity(model='cube', color=color.lime, scale=0.9, position=to_world(nx, ny))
        self.snake_entities.insert(0, head)

        if eating:
            self.score += 1
            self.interval = max(0.07, self.interval - 0.006)
            self.score_text.text = 'Score: %d' % self.score
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.positions.pop()
            destroy(self.snake_entities.pop())

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()
        if self.food:
            self.food.rotation_y += time.dt * 120


app = Ursina()
window.title = '3D Snake'
try:
    window.exit_button.visible = False
    window.fps_counter.visible = False
except AttributeError:
    pass

camera.position = (0, 18, -14)
camera.rotation_x = 50

floor = Entity(model='plane', scale=GRID, texture=None, color=color.gray.dark, position=(0, -0.01, 0))

wall_mat = color.brown
h = 1.0
Entity(model='cube', texture=None, color=wall_mat, scale=(GRID + 1, h, 1), position=(0, h / 2 - 0.5, (GRID) / 2))
Entity(model='cube', texture=None, color=wall_mat, scale=(GRID + 1, h, 1), position=(0, h / 2 - 0.5, -(GRID) / 2))
Entity(model='cube', texture=None, color=wall_mat, scale=(1, h, GRID + 1), position=(GRID / 2, h / 2 - 0.5, 0))
Entity(model='cube', texture=None, color=wall_mat, scale=(1, h, GRID + 1), position=(-GRID / 2, h / 2 - 0.5, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.4, color=color.white)
game_over_text = Text(text='', position=(0, 0), anchor=center, scale=2.2, color=color.red, enabled=False)

game = SnakeGame()
game.score_text = score_text
game.game_over_text = game_over_text


def update():
    game.update()


DIRECTIONS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    if key in DIRECTIONS:
        game.set_direction(DIRECTIONS[key])

app.run()
