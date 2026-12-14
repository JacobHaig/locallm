from ursina import *
import random

GRID = 20
BASE_SPEED = 0.22
MIN_SPEED = 0.07

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
camera.position = (0, 23, -19)
camera.rotation = (50, 0, 0)

# ---------- Board ----------
board = Entity(model='quad', scale=(GRID, GRID), rotation=(90, 0, 0),
               position=(0, -0.5, 0), color=color.rgb(40, 85, 50))

# subtle checkerboard overlay
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='quad', scale=(1, 1), rotation=(90, 0, 0),
                   position=(x - GRID / 2 + 0.5, -0.49, z - GRID / 2 + 0.5),
                   color=color.rgb(50, 100, 60))

# ---------- Walls ----------
wall_color = color.rgb(90, 90, 110)
wall_h = 1.2
walls = [
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, -GRID / 2 - 0.25), color=wall_color),
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, GRID / 2 + 0.25), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(-GRID / 2 - 0.25, wall_h / 2 - 0.5, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), position=(GRID / 2 + 0.25, wall_h / 2 - 0.5, 0), color=wall_color),
]

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                 position=(-0.42, -0.47), scale=1.1, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin=(0, 0), enabled=False)

# ---------- Food ----------
food = Entity(model='cube', scale=0.7, color=color.rgb(230, 60, 60))


def cell_to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0, cell[1] - GRID / 2 + 0.5)


class Game:
    def __init__(self):
        self.entities = []
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.cells = [(10, 8), (10, 9), (10, 10)]  # head first
        self.direction = (0, 1)
        self.pending_dir = (0, 1)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0

        # head
        head = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=cell_to_world(self.cells[0]) + Vec3(0, 0.05, 0),
                      color=color.rgb(80, 220, 90))
        self.entities.append(head)
        for cell in self.cells[1:]:
            body = Entity(model='cube', scale=0.8,
                          position=cell_to_world(cell) + Vec3(0, 0, 0),
                          color=color.rgb(50, 180, 70))
            self.entities.append(body)

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.cells]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        food.position = cell_to_world(cell) + Vec3(0, 0.4, 0)
        food.visible = True

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        food.visible = False

    def interval(self):
        return max(MIN_SPEED, BASE_SPEED - self.score * 0.005)

    def step(self):
        # apply pending direction (never reverse)
        nd = self.pending_dir
        if (nd[0] + self.direction[0], nd[1] + self.direction[1]) != (0, 0):
            self.direction = nd

        head = self.cells[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall collision
        x, z = new_head
        if x < 0 or x >= GRID or z < 0 or z >= GRID:
            self.end_game()
            return

        eating = new_head == (int(food.x + GRID / 2 - 0.5), int(food.z + GRID / 2 + 0.5))

        # self collision (tail cell is safe if not eating)
        body_to_check = self.cells if eating else self.cells[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        # move head entity
        self.entities[0].position = cell_to_world(new_head) + Vec3(0, 0.05, 0)
        self.cells.insert(0, new_head)

        if eating:
            body = Entity(model='cube', scale=0.8,
                          position=cell_to_world(self.cells[-2]) if len(self.cells) > 1 else Vec3(0, 0, 0),
                          color=color.rgb(50, 180, 70))
            # place new segment at previous tail position
            body.position = cell_to_world(self.cells[-1])
            self.entities.append(body)
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            removed = self.cells.pop()
            if self.entities:
                tail_entity = self.entities.pop()
                destroy(tail_entity)


game = Game()


def input(key):
    if key == 'r':
        game.reset()


def update():
    # steering
    if held_keys['up arrow'] or held_keys['w']:
        game.pending_dir = (0, 1)
    elif held_keys['down arrow'] or held_keys['s']:
        game.pending_dir = (0, -1)
    elif held_keys['left arrow'] or held_keys['a']:
        game.pending_dir = (-1, 0)
    elif held_keys['right arrow'] or held_keys['d']:
        game.pending_dir = (1, 0)

    # animate food
    food.rotation_y += time.dt * 90
    food.y = 0.4 + sin(time.time() * 4) * 0.12

    if game.game_over:
        return

    game.move_timer += time.dt
    while game.move_timer >= game.interval() and not game.game_over:
        game.move_timer -= game.interval()
        game.step()


app.run()
