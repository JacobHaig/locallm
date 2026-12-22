from ursina import *
import random
import math

GRID = 20


def world_pos(cell):
    gx, gz = cell
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(28, 28, 42)

camera.position = (0, 21, 16)
camera.rotation = (55, 0, 0)

# Checkerboard floor
light = color.rgb(76, 135, 76)
dark = color.rgb(58, 108, 58)
for x in range(GRID):
    for z in range(GRID):
        Entity(model='cube', scale=(1, 0.2, 1),
               position=(x - GRID / 2 + 0.5, -0.1, z - GRID / 2 + 0.5),
               color=(light if (x + z) % 2 == 0 else dark))

# Walls
wall_color = color.rgb(95, 95, 115)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, -GRID / 2 - 0.5), color=wall_color)
Entity(model='cube', scale=(GRID + 2, 1, 1), position=(0, 0.5, GRID / 2 + 0.5), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(-GRID / 2 - 0.5, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(1, 1, GRID), position=(GRID / 2 + 0.5, 0.5, 0), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
gameover_text = Text(text='', origin=(0, 0), scale=2.2, color=color.red)

DIRECTIONS = {
    'up arrow': (0, -1), 'w': (0, -1),
    'down arrow': (0, 1), 's': (0, 1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


class Game:
    def __init__(self):
        self.entities = []
        self.cells = []
        self.food = None
        self.food_cell = None
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.timer = 0.0
        self.reset()

    def reset(self):
        if self.entities:
            destroy(self.entities)
        if self.food:
            destroy(self.food)
        self.entities = []
        self.food = None
        self.cells = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        for i, c in enumerate(self.cells):
            self.entities.append(Entity(model='cube', scale=0.95 if i == 0 else 0.9,
                                        position=world_pos(c),
                                        color=color.lime if i == 0 else color.green,
                                        texture='white_cube'))
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        gameover_text.text = ''
        self.update_score()
        self.spawn_food()

    def update_score(self):
        score_text.text = 'Score: {}'.format(self.score)

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.end_game('You Win! Press R to restart')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=world_pos(self.food_cell),
                           color=color.red, texture='white_cube')

    def end_game(self, message='Game Over! Press R to restart'):
        self.game_over = True
        gameover_text.text = message

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.cells[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.z)

        eating = (nx, nz) == self.food_cell
        body_to_check = self.cells if eating else self.cells[:-1]

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in body_to_check:
            self.end_game()
            return

        if eating:
            self.score += 1
            self.update_score()
            self.entities[0].color = color.green
            self.cells.append((nx, nz))
            self.entities.append(Entity(model='cube', scale=0.95,
                                        position=world_pos((nx, nz)),
                                        color=color.lime, texture='white_cube'))
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.entities.pop())

        for e, c in zip(self.entities, self.cells):
            e.position = world_pos(c)


game = Game()


def update():
    interval = max(0.07, 0.22 - game.score * 0.004)
    if not game.game_over:
        game.timer += time.dt
        if game.timer >= interval:
            game.timer = 0.0
            game.step()
    if game.food:
        game.food.rotation_y += time.dt * 120
        game.food.y = 0.7 + math.sin(time.time() * 4) * 0.1


def input(key):
    if key in DIRECTIONS and not game.game_over:
        dx, dz = DIRECTIONS[key]
        if (dx, dz) != (-game.direction.x, -game.direction.z):
            game.next_direction = Vec3(dx, 0, dz)
    if key == 'r':
        game.reset()


app.run()
