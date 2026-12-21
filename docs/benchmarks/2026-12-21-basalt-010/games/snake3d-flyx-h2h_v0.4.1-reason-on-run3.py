from ursina import *
import random

GRID = 20
OFF = GRID // 2 - 0.5  # 9.5

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(10, 10, 20)

# Camera looking down at an angle
camera.position = (0, 19, -15)
camera.rotation = (55, 0, 0)

def wpos(x, z):
    return Vec3(x - OFF, 0.5, z - OFF)

# Checkered board
for x in range(GRID):
    for z in range(GRID):
        c = color.rgb(60, 95, 60) if (x + z) % 2 == 0 else color.rgb(45, 75, 45)
        Entity(model='plane', scale=(1, 1), rotation=(90, 0, 0),
               position=wpos(x, z), color=c)

# Walls
wall_c = color.rgb(130, 110, 85)
w = GRID / 2
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, w), color=wall_c)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0.5, -w), color=wall_c)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(w, 0.5, 0), color=wall_c)
Entity(model='cube', scale=(1, 1, GRID + 1), position=(-w, 0.5, 0), color=wall_c)

score_text = Text(text='', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
msg_text = Text(text='', position=(0, 0), origin=(0, 0),
                scale=4, color=color.orange, enabled=False)


class Game:
    def __init__(self):
        self.alive = True
        self.score = 0
        self.timer = 0.0
        self.direction = Vec3(1, 0, 0)
        self.pending = self.direction
        self.entities = []
        start = GRID // 2
        self.positions = [(start, start), (start - 1, start), (start - 2, start)]
        for i, (x, z) in enumerate(self.positions):
            c = color.green if i == 0 else color.lime
            self.entities.append(Entity(model='cube', scale=0.9, color=c,
                                        position=wpos(x, z)))
        self.food = None
        self.food_pos = None
        self.spawn_food()
        self.update_score()

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.positions]
        if not free:
            self.end_game('YOU WIN!')
            return
        x, z = random.choice(free)
        self.food_pos = (x, z)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=wpos(x, z))

    def set_direction(self, d):
        # block reversing into yourself
        if d != -self.direction and d != self.pending:
            self.pending = d

    def end_game(self, message):
        self.alive = False
        msg_text.text = f'{message}\nScore: {self.score}\n\nPress R to restart'
        msg_text.enabled = True

    def step(self):
        self.direction = self.pending
        hx, hz = self.positions[0]
        nx, nz = hx + self.direction.x, hz + self.direction.z

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game('GAME OVER - Hit the wall!')
            return

        eats = (nx, nz) == self.food_pos
        # tail moves away unless we grow, so exclude it if not eating
        body = self.positions if eats else self.positions[:-1]
        if (nx, nz) in body:
            self.end_game('GAME OVER - Hit yourself!')
            return

        # grow
        if eats:
            tx, tz = self.positions[-1]
            e = Entity(model='cube', scale=0.9, color=color.lime,
                       position=wpos(tx, tz))
            self.entities.append(e)
            self.positions.append((tx, tz))
            self.score += 1
            self.update_score()
            destroy(self.food)
            self.spawn_food()

        # move
        self.positions.insert(0, (nx, nz))
        if not eats:
            self.positions.pop()

        for e, (x, z) in zip(self.entities, self.positions):
            e.position = wpos(x, z)

    @property
    def delay(self):
        # speed increases with score
        return max(0.06, 0.22 - 0.008 * self.score)

    def animate_food(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.6 + math.sin(time.time() * 4) * 0.15


game = Game()


def update():
    if game.alive:
        game.animate_food()
        game.timer += time.dt
        if game.timer >= game.delay:
            game.timer = 0.0
            game.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        restart()


def restart():
    for e in game.entities:
        destroy(e)
    if game.food:
        destroy(game.food)
    msg_text.enabled = False
    global game
    game = Game()


app.run()
