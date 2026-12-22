from ursina import *
import random

GRID = 20
START_SPEED = 4.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
scene.background.color = color.rgb(15, 15, 25)

camera.position = (0, 25, -21)
camera.rotation = (50, 0, 0)
camera.fov = 55

DirectionalLight(y=10, rotation=(50, -30, 0))


def cell_to_world(gx, gy):
    return (gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


# board
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 80, 45), double_sided=True)

# grid lines
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='cube', position=(0, 0.011, p), scale=(GRID, 0.02, 0.06),
           color=color.rgb(60, 120, 75), unlit=True)
    Entity(model='cube', position=(p, 0.011, 0), scale=(0.06, 0.02, GRID),
           color=color.rgb(60, 120, 75), unlit=True)

# walls
wall_color = color.rgb(90, 90, 110)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID), color=wall_color)

# UI
score_text = Text(parent=hud, text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
Text(parent=hud, text='Steer: Arrow keys / WASD    Restart: R',
     position=(-0.85, -0.45), scale=1.2, color=color.gray(0.7))
gameover_text = Text(parent=hud, text='GAME OVER  -  Press R to restart',
                     origin=(0, 0), position=(0, 0.45), scale=2.5,
                     color=color.red, enabled=False)

food = Entity(model='cube', scale=0.8, color=color.rgb(220, 60, 60))


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.reset()

    def reset(self):
        for part in getattr(self, 'parts', []):
            destroy(part)
        self.parts = []
        self.coords = [(10, 10), (9, 10), (8, 10)]
        for i, c in enumerate(self.coords):
            self.add_segment(c)
        self.direction = Vec2(1, 0)
        self.pending = Vec2(1, 0)
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.game_over = False
        score_text.text = 'Score: 0'
        gameover_text.enabled = False
        self.spawn_food()

    def add_segment(self, c):
        p = Entity(model='cube', scale=0.92, position=cell_to_world(*c),
                   color=color.rgb(40, 160, 70))
        self.parts.append(p)
        return p

    def spawn_food(self):
        occupied = set(self.coords)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.end(won=True)
            return
        self.food_pos = random.choice(free)
        food.position = cell_to_world(*self.food_pos)

    def end(self, won=False):
        self.game_over = True
        gameover_text.text = 'YOU WIN!  Press R to restart' if won \
            else 'GAME OVER  -  Press R to restart'
        gameover_text.enabled = True

    def step(self):
        self.direction = self.pending
        hx, hy = self.coords[0]
        nx, ny = hx + self.direction.x, hy + self.direction.y
        eating = (nx, ny) == self.food_pos
        # ignore the tail cell only if it will be vacated this tick
        body = self.coords[1:] if eating else self.coords[:-1]
        if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in body:
            self.end()
            return
        self.coords.insert(0, (nx, ny))
        head = Entity(model='cube', scale=0.95, position=cell_to_world(nx, ny),
                      color=color.rgb(120, 255, 120))
        self.parts.insert(0, head)
        if eating:
            self.score += 1
            self.speed = min(self.speed + 0.25, 14)
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.coords.pop()
            destroy(self.parts.pop())

    def update(self):
        food.rotation_y += time.dt * 90
        food.y = 0.55 + sin(time.time() * 4) * 0.12
        if self.game_over:
            return
        self.timer += time.dt
        interval = 1.0 / self.speed
        if self.timer >= interval:
            self.timer -= interval
            self.step()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    mapping = {
        'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
        'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
        'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
        'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
    }
    if key in mapping:
        new = mapping[key]
        if new != -game.direction and new != -game.pending:
            game.pending = new


game = Game()

app.run()
