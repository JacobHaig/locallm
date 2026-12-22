from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.18
MIN_INTERVAL = 0.06

def cell_to_pos(x, z):
    return Vec3(x - (GRID - 1) / 2.0, 0.5, z - (GRID - 1) / 2.0)

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(25, 25, 35)
window.exit_button.visible = False

# --- Board ---
board = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.rgb(60, 115, 60), y=0)

# --- Walls ---
wall_data = [
    ((0, 0.5, GRID / 2),        (GRID + 1, 1, 0.5)),
    ((0, 0.5, -GRID / 2),       (GRID + 1, 1, 0.5)),
    ((GRID / 2, 0.5, 0),        (0.5, 1, GRID + 1)),
    ((-GRID / 2, 0.5, 0),       (0.5, 1, GRID + 1)),
]
for p, s in wall_data:
    Entity(model='cube', position=p, scale=s, color=color.rgb(90, 90, 105))

# --- Camera looking down at an angle ---
cam = Entity(main_camera)
cam.position = (0, 22, 24)
cam.look_at = Vec3(0, 0, 0)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  origin=(0, 0), color=color.white)
gameover_text = Text(text='', position=(0, 0), scale=2.2, origin=(0, 0),
                     color=color.red, visible=False)


class Game:
    def __init__(self):
        self.segment_entities = []
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.food_cell = None
        self.reset()

    def reset(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.direction = (1, 0)
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.alive = True
        score_text.text = 'Score: 0'
        gameover_text.text = ''
        gameover_text.visible = False
        self.sync_entities()
        self.spawn_food()

    def sync_entities(self):
        while len(self.segment_entities) < len(self.snake):
            e = Entity(model='cube', scale=0.92, color=color.rgb(40, 160, 60))
            self.segment_entities.append(e)
        while len(self.segment_entities) > len(self.snake):
            destroy(self.segment_entities.pop())
        for i, (e, cell) in enumerate(zip(self.segment_entities, self.snake)):
            e.position = cell_to_pos(*cell)
            e.color = color.rgb(20, 220, 90) if i == 0 else color.rgb(40, 160, 60)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_pos(*self.food_cell)

    def step(self):
        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        hit_wall = not (0 <= nx < GRID and 0 <= nz < GRID)
        # moving into the tail cell is safe if the tail moves away this step
        hit_self = (nx, nz) in self.snake[:-1]
        if hit_wall or hit_self:
            self.die()
            return

        self.snake.insert(0, (nx, nz))
        if (nx, nz) == self.food_cell:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.004)
            self.sync_entities()
            self.spawn_food()
        else:
            self.snake.pop()
            self.sync_entities()

    def die(self):
        self.alive = False
        gameover_text.text = 'GAME OVER  -  press R to restart'
        gameover_text.visible = True
        for e in self.segment_entities:
            e.color = color.rgb(200, 40, 40)

    def win(self):
        self.alive = False
        gameover_text.text = 'YOU WIN  -  press R to restart'
        gameover_text.visible = True

    def steer(self):
        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = (0, -1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = (0, 1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = (1, 0)
        if d is not None:
            # forbid 180-degree reversal
            if not (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
                self.direction = d

    def update(self):
        if self.alive:
            self.steer()

            # animate food
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + sin(time.time() * 5) * 0.12

            # step timer (speed increases with score)
            self.timer += time.dt
            while self.timer >= self.interval and self.alive:
                self.timer -= self.interval
                self.step()
        else:
            if held_keys['r']:
                self.reset()


game = Game()
app.run()
