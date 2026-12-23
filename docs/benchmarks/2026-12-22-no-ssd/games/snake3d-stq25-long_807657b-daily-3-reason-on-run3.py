from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
window.color = color.rgb(24, 26, 38)

# --- camera ---
cam_target = Entity(position=(0, 0, 0))
camera.position = (0, 17, -20)
camera.look_at(cam_target)

# --- floor and grid lines ---
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.05, 0),
               color=color.dark_gray)
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0, 0),
           color=color.gray)
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0, p),
           color=color.gray)

# --- walls ---
wall_color = color.rgb(100, 100, 130)
h = GRID / 2
Entity(model='cube', scale=(GRID + 0.6, 0.9, 0.3), position=(0, 0.25, h + 0.3),
       color=wall_color)
Entity(model='cube', scale=(GRID + 0.6, 0.9, 0.3), position=(0, 0.25, -h - 0.3),
       color=wall_color)
Entity(model='cube', scale=(0.3, 0.9, GRID + 0.6), position=(h + 0.3, 0.25, 0),
       color=wall_color)
Entity(model='cube', scale=(0.3, 0.9, GRID + 0.6), position=(-h - 0.3, 0.25, 0),
       color=wall_color)

# --- food ---
food = Entity(model='cube', scale=0.85, color=color.rgb(230, 60, 60))
food.cell = (0, 0)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white)
gameover_text = Text(text='GAME OVER  -  press R to restart', origin=(0, 0),
                     position=(0, 0), scale=2.2, color=color.rgb(255, 90, 90),
                     enabled=False)

snake_entities = []


def cell_pos(x, z):
    return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.reset()

    def reset(self):
        self.alive = True
        self.score = 0
        self.timer = 0.0
        self.direction = (0, 1)   # (dx, dz)
        self.pending = self.direction
        mid = GRID // 2
        self.cells = [(mid, mid), (mid, mid - 1), (mid, mid - 2)]
        for e in snake_entities:
            destroy(e)
        snake_entities.clear()
        for i, c in enumerate(self.cells):
            e = Entity(model='cube', scale=0.9, position=cell_pos(*c),
                       color=color.rgb(80, 220, 90) if i == 0 else color.lime)
            snake_entities.append(e)
        self.spawn_food()
        score_text.text = 'Score: 0'
        gameover_text.enabled = False

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.game_over(won=True)
            return
        fx, fz = random.choice(free)
        food.position = cell_pos(fx, fz)
        food.cell = (fx, fz)

    def game_over(self, won=False):
        self.alive = False
        gameover_text.text = ('YOU WIN!  -  press R to restart' if won
                              else 'GAME OVER  -  press R to restart')
        gameover_text.enabled = True
        for e in snake_entities:
            e.color = color.rgb(220, 70, 70)

    def step(self):
        # apply queued turn, but never allow reversing
        d = self.pending
        if (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            d = self.direction
        self.direction = d

        hx, hz = self.cells[0]
        nx, nz = hx + d[0], hz + d[1]

        # collision with wall or self
        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.cells:
            self.game_over()
            return

        self.cells.insert(0, (nx, nz))

        if (nx, nz) == food.cell:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # grow: keep the tail cell, add one more entity
            e = Entity(model='cube', scale=0.9, color=color.lime,
                       position=cell_pos(*self.cells[-1]))
            snake_entities.append(e)
            self.spawn_food()
        else:
            self.cells.pop()

        # sync entities to cells
        for i, c in enumerate(self.cells):
            snake_entities[i].position = cell_pos(*c)

    def update(self):
        food.rotation_y += time.dt * 120
        food.y = 0.6 + sin(time.time() * 4) * 0.15
        if not self.alive:
            return
        self.timer += time.dt
        interval = max(0.07, 0.2 - 0.005 * self.score)  # speed increases
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


game = Game()


def input(key):
    if not game.alive:
        if key == 'r':
            game.reset()
        return
    if key in ('up arrow', 'w') and game.direction != (0, -1):
        game.pending = (0, 1)
    elif key in ('down arrow', 's') and game.direction != (0, 1):
        game.pending = (0, -1)
    elif key in ('left arrow', 'a') and game.direction != (1, 0):
        game.pending = (-1, 0)
    elif key in ('right arrow', 'd') and game.direction != (-1, 0):
        game.pending = (1, 0)


app.run()
