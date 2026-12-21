from ursina import *
import random

app = Ursina()
window.title = '3D Snake'
window.borderless = False

GRID = 20

# ---------- Camera ----------
camera.position = (0, 26, -22)
camera.rotation = (56, 0, 0)

# ---------- Board ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.from_hex('#3a7d3a'),
               double_sided=True)

wall_mat = color.from_hex('#224422')
walls = [
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), y=0.6, z=-GRID / 2 - 0.25, color=wall_mat),
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), y=0.6, z=GRID / 2 + 0.25, color=wall_mat),
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1), x=-GRID / 2 - 0.25, y=0.6, color=wall_mat),
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1), x=GRID / 2 + 0.25, y=0.6, color=wall_mat),
]

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white)
game_over_text = Text(text='', position=(0, 0.05), origin=(0, 0), scale=2.5, color=color.red)

# ---------- Helpers ----------
def cell_to_world(col, row):
    return Vec3(col - GRID / 2 + 0.5, 0.5, row - GRID / 2 + 0.5)

def random_free_cell(occupied):
    while True:
        c = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
        if c not in occupied:
            return c

# ---------- Game state ----------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        # clear existing snake / food entities
        for e in self.snake_entities if hasattr(self, 'snake_entities') else []:
            destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake = [(GRID // 2, GRID // 2), (GRID // 2 - 1, GRID // 2), (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.alive = True
        self.delay = 0.18
        self.step_timer = 0.0
        self.grow = False

        self.snake_entities = []
        for i, (c, r) in enumerate(self.snake):
            col = color.from_hex('#00c853') if i == 0 else color.from_hex('#009624')
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=cell_to_world(c, r), color=col)
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.text = ''

    def spawn_food(self):
        cell = random_free_cell(set(self.snake))
        self.food = cell
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  position=cell_to_world(*cell), color=color.red)

    def handle_input(self):
        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = (1, 0)
        if d and (d[0] != -self.direction[0] or d[1] != -self.direction[1]):
            self.pending_dir = d

    def step(self):
        self.direction = self.pending_dir
        dc, dr = self.direction
        head_c, head_r = self.snake[0]
        nc, nr = head_c + dc, head_r + dr

        # wall collision
        if nc < 0 or nc >= GRID or nr < 0 or nr >= GRID:
            self.game_over()
            return

        new_head = (nc, nr)
        body = self.snake if self.grow else self.snake[:-1]
        if new_head in body:
            self.game_over()
            return

        # move head entity
        self.snake_entities[0].position = cell_to_world(nc, nr)
        self.snake.insert(0, new_head)

        if (nc, nr) == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.delay = max(0.06, self.delay - 0.004)
            self.grow = True
            self.spawn_food()

        if self.grow:
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=cell_to_world(*self.snake[-1]),
                       color=color.from_hex('#009624'))
            self.snake_entities.append(e)
            self.grow = False
        else:
            destroy(self.snake_entities.pop())
            self.snake.pop()

    def game_over(self):
        self.alive = False
        self.snake_entities[0].color = color.red
        game_over_text.text = 'GAME OVER\nPress R to restart'

game = Game()

def update():
    # food spin animation
    game.food_entity.rotation_y += time.dt * 120
    game.food_entity.rotation_x += time.dt * 90

    if not game.alive:
        if held_keys['r']:
            game.reset()
        return

    game.handle_input()
    game.step_timer += time.dt
    if game.step_timer >= game.delay:
        game.step_timer = 0.0
        game.step()

app.run()
