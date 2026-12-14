from ursina import *
import random
import time

GRID = 20
HALF = GRID / 2.0


def grid_pos(gx, gy):
    """Convert grid coordinates to world position (cell centers)."""
    return Vec3(-HALF + 0.5 + gx, 0.5, -HALF + 0.5 + gy)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera looking down at an angle
camera.position = (0, 24, -20)
camera.rotation_x = 55

# Board floor
Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
       color=color.rgb(34, 120, 60))

# Border walls
wall_color = color.rgb(90, 60, 30)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, -HALF - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, HALF + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-HALF - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(HALF + 0.5, 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0.4), origin=(0, 0), scale=2.5, color=color.red)


class Game:
    def __init__(self):
        self.snake = []
        self.seg_entities = []
        self.food_entity = None
        self.food_pos = None
        self.score = 0
        self.dir = (0, 1)
        self.game_over = False
        self.interval = 0.25
        self.next_time = time.time() + self.interval
        self.reset()

    def reset(self):
        for e in self.seg_entities:
            destroy(e)
        self.seg_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(9, 10), (8, 10), (7, 10)]  # head first
        self.dir = (0, 1)
        self.score = 0
        self.game_over = False
        self.interval = 0.25
        self.next_time = time.time() + self.interval

        for i, (gx, gy) in enumerate(self.snake):
            e = Entity(model='cube', scale=0.9, position=grid_pos(gx, gy),
                       color=color.lime if i == 0 else color.green)
            self.seg_entities.append(e)

        msg_text.text = ''
        self.update_score_text()
        self.spawn_food()

    def update_score_text(self):
        score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.die(won=True)
            return
        self.food_pos = random.choice(free)
        self.food_entity = Entity(model='cube', scale=0.7,
                                  position=grid_pos(*self.food_pos),
                                  color=color.red)

    def die(self, won=False):
        self.game_over = True
        msg_text.text = 'You Win!' if won else 'Game Over - press R to restart'
        msg_text.color = color.green if won else color.red

    def step(self):
        if self.game_over:
            return
        now = time.time()
        if now < self.next_time:
            return
        self.next_time = now + self.interval

        hx, hy = self.snake[0]
        nx, ny = hx + self.dir[0], hy + self.dir[1]

        # Wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.die()
            return

        eating = ((nx, ny) == self.food_pos)
        body_to_check = self.snake if eating else self.snake[:-1]

        # Self collision
        if (nx, ny) in body_to_check:
            self.die()
            return

        self.snake.insert(0, (nx, ny))

        if eating:
            head = Entity(model='cube', scale=0.95, position=grid_pos(nx, ny),
                          color=color.cyan)
            self.seg_entities.insert(0, head)
            self.score += 1
            self.update_score_text()
            # Speed increases gradually
            self.interval = max(0.08, 0.25 - self.score * 0.008)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            self.snake.pop()
            if self.seg_entities:
                destroy(self.seg_entities.pop())

        # Sync entity positions with snake grid positions
        for e, (gx, gy) in zip(self.seg_entities, self.snake):
            e.position = grid_pos(gx, gy)
        self.seg_entities[0].color = color.cyan


game = Game()


def update():
    game.step()


def input(key):
    if key == 'r':
        game.reset()
        return
    if game.game_over:
        return

    nd = None
    if key in ('w', 'up arrow'):
        nd = (0, 1)
    elif key in ('s', 'down arrow'):
        nd = (0, -1)
    elif key in ('a', 'left arrow'):
        nd = (-1, 0)
    elif key in ('d', 'right arrow'):
        nd = (1, 0)

    if nd is not None:
        # Prevent reversing into yourself
        if (nd[0], nd[1]) != (-game.dir[0], -game.dir[1]):
            game.dir = nd


app.run()
