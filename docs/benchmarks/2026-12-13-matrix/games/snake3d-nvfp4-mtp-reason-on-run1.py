from ursina import *
import random

GRID = 20


def world_pos(cx, cy):
    return Vec3(cx - (GRID - 1) / 2, 0, cy - (GRID - 1) / 2)


class Game:
    def __init__(self):
        floor = Entity(model='cube', scale=(GRID + 1, 0.4, GRID + 1), y=-0.2,
                       color=color.rgb(34, 100, 34))
        wall_color = color.rgb(80, 80, 80)
        w = (GRID + 1) / 2
        Entity(model='cube', scale=(GRID + 1, 1, 0.5), z=w, y=0.3, color=wall_color)
        Entity(model='cube', scale=(GRID + 1, 1, 0.5), z=-w, y=0.3, color=wall_color)
        Entity(model='cube', scale=(0.5, 1, GRID + 1), x=w, y=0.3, color=wall_color)
        Entity(model='cube', scale=(0.5, 1, GRID + 1), x=-w, y=0.3, color=wall_color)

        self.segments = []
        self.cells = []
        self.food = None
        self.food_cell = None
        self.score = 0
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.move_timer = 0.0
        self.game_over = False

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2,
                               color=color.white)
        self.message_text = Text(text='', origin=(0, 0), anchor='center',
                                 position=(0, 0), scale=3, color=color.red)
        self.reset()

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments.clear()
        if self.food:
            destroy(self.food)
            self.food = None

        start = GRID // 2
        for i in range(3):
            cx = start - i
            seg = Entity(model='cube', scale=0.9, position=world_pos(cx, start),
                         color=color.lime if i == 0 else color.green)
            self.segments.append(seg)
            self.cells.append((cx, start))

        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.message_text.text = ''
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.win_game()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=world_pos(*self.food_cell) + Vec3(0, 0.15, 0),
                           color=color.red)

    def turn(self, dx, dy):
        if self.game_over:
            return
        if (dx, dy) == (-self.direction[0], -self.direction[1]):
            return
        self.pending_direction = (dx, dy)

    def end_game(self):
        self.game_over = True
        self.message_text.text = 'GAME OVER!\nScore: %d\nPress R to restart' % self.score
        self.message_text.color = color.red

    def win_game(self):
        self.game_over = True
        self.message_text.text = 'YOU WIN!\nPress R to restart'
        self.message_text.color = color.gold

    def step(self):
        self.direction = self.pending_direction
        hx, hy = self.cells[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        eating = (self.food_cell is not None and (nx, ny) == self.food_cell)
        body = self.cells if eating else self.cells[:-1]
        if (nx, ny) in body:
            self.end_game()
            return

        # shift segment entities down the body
        for i in range(len(self.segments) - 1, 0, -1):
            self.segments[i].position = Vec3(self.segments[i - 1].position)

        self.cells.insert(0, (nx, ny))
        self.segments[0].position = world_pos(nx, ny)

        if eating:
            self.score += 1
            destroy(self.food)
            self.food = None
            self.food_cell = None
            tail = Entity(model='cube', scale=0.9,
                          position=Vec3(self.segments[-1].position),
                          color=color.green)
            self.segments.append(tail)
            self.cells.append(self.cells[-1])
            self.spawn_food()
        else:
            self.cells.pop()
            self.segments.pop()

    def update(self, dt):
        if self.game_over:
            return

        if held_keys['arrow up'] or held_keys['w']:
            self.turn(0, 1)
        if held_keys['arrow down'] or held_keys['s']:
            self.turn(0, -1)
        if held_keys['arrow left'] or held_keys['a']:
            self.turn(-1, 0)
        if held_keys['arrow right'] or held_keys['d']:
            self.turn(1, 0)

        self.score_text.text = 'Score: %d' % self.score

        if self.food:
            self.food.rotation_y += 90 * dt

        interval = max(0.08, 0.25 - self.score * 0.008)
        self.move_timer += dt
        if self.move_timer >= interval:
            self.move_timer = 0.0
            self.step()


app = Ursina()
window.title = '3D Snake'
camera.position = (0, 22, -20)
camera.rotation_x = 48
game = Game()


def update():
    game.update(time.dt)


def input(key):
    if key == 'r' and game.game_over:
        game.reset()


app.run()
