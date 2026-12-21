from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.20
MIN_INTERVAL = 0.07
SPEEDUP = 0.006


def world(pos):
    return Vec3(pos[0] - (GRID - 1) / 2, 0.5, pos[1] - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---- Camera looking down at an angle ----
camera.position = (0, 24, -18)
camera.rotation = (52, 0, 0)

# ---- Lighting ----
light = DirectionalLight()
light.look_at(Vec3(1, -2, 1))
AmbientLight(color=color.rgb(80, 80, 80))

# ---- Floor ----
floor = Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25,
               color=color.rgb(35, 85, 35))

# ---- Grid lines ----
verts = []
half = GRID / 2
for i in range(GRID + 1):
    x = i - half
    verts.extend([Vec3(x, 0.02, -half), Vec3(x, 0.02, half)])
    verts.extend([Vec3(-half, 0.02, x), Vec3(half, 0.02, x)])
grid = Entity(model=Mesh(vertices=verts, mode='lines'),
              color=color.rgb(120, 180, 120))

# ---- Walls ----
wall_color = color.rgb(90, 90, 90)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.25, z=-half - 0.25, color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.25, z=half + 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.25, x=-half - 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.25, x=half + 0.25, color=wall_color)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0.05), origin=(0, 0), scale=2.5,
                      color=color.red, enabled=False, parent=camera.ui)


class Game:
    def __init__(self):
        self.food = None
        self.restart()

    def restart(self):
        for e in getattr(self, 'segments', []):
            destroy(e)
        if self.food:
            destroy(self.food)
            self.food = None
        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.segments = [
            Entity(model='cube', scale=(0.95, 0.95, 0.95), color=color.lime,
                   position=world(p)) for p in self.snake
        ]
        self.segments[0].color = color.rgb(60, 220, 60)
        self.direction = (0, -1)
        self.pending = self.direction
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.game_over = False
        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                               color=color.red, position=world(self.food_pos))
        else:
            self.food.position = world(self.food_pos)
            self.food.rotation_y = 0

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def handle_input(self):
        d = self.direction
        new = None
        if held_keys['up arrow'] or held_keys['w']:
            new = (0, -1)
        elif held_keys['down arrow'] or held_keys['s']:
            new = (0, 1)
        elif held_keys['left arrow'] or held_keys['a']:
            new = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            new = (1, 0)
        if new and (new[0] != -d[0] or new[1] != -d[1]):
            self.pending = new

    def step(self):
        self.direction = self.pending
        head = self.snake[0]
        nh = (head[0] + self.direction[0], head[1] + self.direction[1])
        eat = (nh == self.food_pos)

        # collisions
        out = not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID)
        body = self.snake if eat else self.snake[:-1]
        if out or nh in body:
            self.end_game()
            return

        # move
        head_entity = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                             color=color.rgb(60, 220, 60), position=world(nh))
        self.segments.insert(0, head_entity)
        self.snake.insert(0, nh)

        if eat:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP)
            self.spawn_food()
        else:
            destroy(self.segments.pop())
            self.snake.pop()


game = Game()


def update():
    # animate food
    if game.food:
        game.food.rotation_y += time.dt * 120
        game.food.y = 0.5 + abs(sin(time.time * 4)) * 0.2

    if held_keys['r']:
        game.restart()
        return

    if game.game_over:
        return

    game.handle_input()
    game.timer += time.dt
    while game.timer >= game.interval and not game.game_over:
        game.timer -= game.interval
        game.step()


def input(key):
    if key == 'escape':
        application.quit()


app.run()
