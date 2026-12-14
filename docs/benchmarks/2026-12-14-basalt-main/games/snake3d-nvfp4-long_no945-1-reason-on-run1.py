from ursina import *
import random

GRID = 20
BASE_SPEED = 0.22          # seconds per step
MIN_SPEED = 0.06
SPEEDUP_PER_FOOD = 0.008

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 35)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -19)
camera.rotation = (58, 0, 0)

# ---------------- board ----------------
floor = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.rgb(45, 90, 50),
               position=(0, 0, 0))

# checker pattern for readability
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=(1, 1), color=color.rgb(55, 105, 60),
                   position=(x - (GRID - 1) / 2, 0.01, z - (GRID - 1) / 2))

# walls
wall_mat = color.rgb(120, 120, 130)
wall_h = 1.0
off = GRID / 2
Entity(model='cube', scale=(GRID + 2, wall_h, 1), color=wall_mat,
       position=(0, wall_h / 2,  off + 0.5))
Entity(model='cube', scale=(GRID + 2, wall_h, 1), color=wall_mat,
       position=(0, wall_h / 2, -off - 0.5))
Entity(model='cube', scale=(1, wall_h, GRID + 2), color=wall_mat,
       position=( off + 0.5, wall_h / 2, 0))
Entity(model='cube', scale=(1, wall_h, GRID + 2), color=wall_mat,
       position=(-off - 0.5, wall_h / 2, 0))

# ---------------- UI ----------------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.55), origin=(-0.5, 0.5),
                      scale=3, color=color.red)
restart_text = Text(text='', position=(0, 0.42), origin=(-0.5, 0.5),
                    scale=1.6, color=color.yellow)
title_text = Text(text='3D SNAKE  —  arrows / WASD to steer',
                  position=(0, -0.45), origin=(-0.5, 0.5),
                  scale=1.2, color=color.rgba(255, 255, 255, 180))

# ---------------- game state ----------------
def cell_pos(x, z):
    return Vec3(x - (GRID - 1) / 2, 0.5, z - (GRID - 1) / 2)

class Game:
    def __init__(self):
        self.entities = []          # snake + food entities for cleanup
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities.clear()

        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.dir = Vec3(1, 0, 0)
        self.pending = self.dir
        self.score = 0
        self.alive = True
        self.step_timer = 0.0
        self.step_time = BASE_SPEED

        head_mat = color.rgb(60, 220, 90)
        body_mat = color.rgb(30, 170, 70)
        for i, (x, z) in enumerate(self.snake):
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       color=head_mat if i == 0 else body_mat,
                       position=cell_pos(x, z))
            self.entities.append(e)

        self.food_pos = None
        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        restart_text.text = ''

    def free_cells(self):
        occupied = set(self.snake)
        return [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.end_game()
            return
        self.food_pos = random.choice(cells)
        x, z = self.food_pos
        self.food = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           color=color.rgb(230, 60, 60),
                           position=cell_pos(x, z),
                           rotation_y=45)
        self.entities.append(self.food)

    def end_game(self):
        self.alive = False
        game_over_text.text = 'GAME OVER'
        restart_text.text = f'Score: {self.score}   —   press R to restart'

    def step(self):
        self.dir = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.dir.x, hz + self.dir.z

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        ate = (self.food_pos is not None and (nx, nz) == self.food_pos)

        # self collision (tail cell frees up if not growing)
        body = self.snake if ate else self.snake[:-1]
        if (nx, nz) in body:
            self.end_game()
            return

        # move
        self.snake.insert(0, (nx, nz))
        head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      color=color.rgb(60, 220, 90), position=cell_pos(nx, nz))
        # recolor previous head to body
        self.entities[-2].color = color.rgb(30, 170, 70)
        self.entities.append(head)

        if ate:
            destroy(self.food)
            self.food_pos = None
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.step_time = max(MIN_SPEED,
                                 BASE_SPEED - self.score * SPEEDUP_PER_FOOD)
            self.spawn_food()
        else:
            tail = self.snake.pop()
            for e in self.entities:
                if e is not head and e.position == cell_pos(*tail):
                    destroy(e)
                    self.entities.remove(e)
                    break

def update():
    if not game.alive:
        if held_keys['r']:
            game.reset()
        return

    # steering (block 180-degree reversal)
    nd = None
    if held_keys['up arrow'] or held_keys['w']:
        nd = Vec3(0, 0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        nd = Vec3(0, 0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        nd = Vec3(-1, 0, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        nd = Vec3(1, 0, 0)
    if nd and not (nd + game.dir == Vector2(0, 0) or (nd.x == -game.dir.x and nd.z == -game.dir.z)):
        game.pending = nd

    # spin the food a bit for flair
    if hasattr(game, 'food') and game.food:
        game.food.rotation_y += time.deltaTime * 120

    game.step_timer += time.deltaTime
    if game.step_timer >= game.step_time:
        game.step_timer = 0.0
        game.step()

def input(key):
    if key == 'r' and not game.alive:
        game.reset()

game = Game()
app.run()
