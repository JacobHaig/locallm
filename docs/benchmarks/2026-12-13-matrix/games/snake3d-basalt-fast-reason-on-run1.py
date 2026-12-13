from ursina import *
import random

GRID = 20

def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5)

app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 26, -22)
camera.rotation_x = 50

# Board
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.color(150, 0, 0.25),
              texture='white_cube', texture_scale=(GRID, GRID))
border = Entity(parent=board, model='plane', y=0.01, scale=(GRID, 1, GRID),
               color=color.clear, texture='shore')

# Walls
wall_h = 0.6
for pos, scale in [((0, wall_h/2, -GRID/2), (GRID+1, wall_h, 1)),
                   ((0, wall_h/2,  GRID/2), (GRID+1, wall_h, 1)),
                   ((-GRID/2, wall_h/2, 0), (1, wall_h, GRID+1)),
                   (( GRID/2, wall_h/2, 0), (1, wall_h, GRID+1))]:
    Entity(model='cube', position=pos, scale=scale, color=color.azure)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart', origin=(-0.5, 0.5),
                     position=(0, 0), scale=3, color=color.red, visible=False)

class Game:
    def __init__(self):
        self.segments = []
        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        self.score = 0
        self.timer = 0.0
        self.interval = 0.2
        self.game_over = False
        self.food = None
        self.spawn_snake()
        self.spawn_food()

    def spawn_snake(self):
        start = [(6, 10), (5, 10), (4, 10)]
        for (x, z) in start:
            seg = Entity(model='cube', scale=0.9, position=cell_pos(x, z),
                         color=color.lime)
            self.segments.append((x, z, seg))

    def occupied(self, x, z):
        return any(s[0] == x and s[1] == z for s in self.segments)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if not self.occupied(x, z)]
        if not free:
            return
        x, z = random.choice(free)
        self.food = Entity(model='cube', scale=0.7, position=cell_pos(x, z),
                           y=0.45, color=color.red)
        self.food_pos = (x, z)
        self.food_spin = True

    def set_direction(self, d):
        if d.x == -self.pending.x and d.z == -self.pending.z:
            return
        self.pending = d

    def tick(self):
        self.direction = self.pending
        hx, hz, head = self.segments[0]
        nx, nz = hx + self.direction.x, hz + self.direction.z

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or self.occupied(nx, nz):
            self.end_game()
            return

        eating = (nx, nz) == self.food_pos

        new_seg = Entity(model='cube', scale=0.9, position=cell_pos(nx, nz),
                         color=color.lime if not eating else color.yellow)
        self.segments.insert(0, (nx, nz, new_seg))

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()
            self.interval = max(0.06, 0.2 - self.score * 0.006)
        else:
            _, _, tail = self.segments.pop()
            destroy(tail)

    def end_game(self):
        self.game_over = True
        gameover_text.visible = True
        for _, _, s in self.segments:
            s.color = color.red

game = Game()

def update():
    if game.game_over:
        if game.food and game.food_spin:
            game.food.rotation_y += time.dt * 90
        return
    game.timer += time.dt
    if game.timer >= game.interval:
        game.timer = 0
        game.tick()
    if game.food:
        game.food.rotation_y += time.dt * 180
        game.food.y = 0.45 + abs(sin(time.time * 4)) * 0.2

def input(key):
    keys = {'up arrow': Vec3(0, 0, 1), 'w': Vec3(0, 0, 1),
            'down arrow': Vec3(0, 0, -1), 's': Vec3(0, 0, -1),
            'left arrow': Vec3(-1, 0, 0), 'a': Vec3(-1, 0, 0),
            'right arrow': Vec3(1, 0, 0), 'd': Vec3(1, 0, 0)}
    if key in keys:
        game.set_direction(keys[key])
    if key == 'r' and game.game_over:
        global game
        for _, _, s in game.segments:
            destroy(s)
        if game.food:
            destroy(game.food)
        gameover_text.visible = False
        score_text.text = 'Score: 0'
        game = Game()

app.run()
