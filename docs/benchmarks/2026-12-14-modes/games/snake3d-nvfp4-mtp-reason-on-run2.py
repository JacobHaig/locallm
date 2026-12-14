from ursina import *
import random

GRID = 20
START_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_STEP = 0.008

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
editor_camera = False

# ---------- Scene ----------
camera.position = (GRID / 2, 26, GRID + 6)
camera.rotation = (55, 0, 0)

floor = Entity(model='plane', scale=(GRID, 1, GRID),
               position=(GRID / 2, 0, GRID / 2),
               color=color.rgb(30, 110, 45))

# subtle checkerboard
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(x + 0.5, 0.01, z + 0.5),
                   color=color.rgb(38, 130, 55))

# border walls
wall_color = color.rgb(70, 70, 70)
for i in range(GRID):
    Entity(model='cube', scale=(1, 0.6, 0.3), position=(i + 0.5, 0.3, -0.15), color=wall_color)
    Entity(model='cube', scale=(1, 0.6, 0.3), position=(i + 0.5, 0.3, GRID + 0.15), color=wall_color)
    Entity(model='cube', scale=(0.3, 0.6, 1), position=(-0.15, 0.3, i + 0.5), color=wall_color)
    Entity(model='cube', scale=(0.3, 0.6, 1), position=(GRID + 0.15, 0.3, i + 0.5), color=wall_color)

# ---------- UI ----------
score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, origin=(-0.5, 0.5), color=color.white)
message_text = Text(text='', position=(0, 0), scale=2, origin=(0.5, 0.5), color=color.red)

# ---------- Game ----------
KEY_MAP = {
    'w': (0, -1), 'arrow_up': (0, -1),
    's': (0, 1),  'arrow_down': (0, 1),
    'a': (-1, 0), 'arrow_left': (-1, 0),
    'd': (1, 0),  'arrow_right': (1, 0),
}


def cell_pos(cell):
    return Vec3(cell[0] + 0.5, 0.5, cell[1] + 0.5)


class Game:
    def __init__(self):
        self.snake_entities = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.snake = [(10, 10), (10, 11), (10, 12)]  # head first, moving "up" (z decreasing)
        self.direction = (0, -1)
        self.direction_queue = []
        self.grow_pending = 0
        self.score = 0
        self.dead = False
        self.speed = START_SPEED
        self.timer = 0.0

        for i, cell in enumerate(self.snake):
            col = color.lime if i == 0 else color.rgb(0, 170, 60)
            e = Entity(model='cube', scale=0.9, position=cell_pos(cell), color=col)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_ui()
        message_text.text = ''

    def update_ui(self):
        score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.win()
            return
        cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.7, position=cell_pos(cell), color=color.red)

    def win(self):
        self.dead = True
        message_text.text = 'YOU WIN!\nPress R to restart'
        self.update_ui()

    def queue_direction(self, d):
        # compare against last queued (or current) direction; forbid 180-degree turns
        last = self.direction_queue[-1] if self.direction_queue else self.direction
        if (d[0] != -last[0] or d[1] != -last[1]) and d != last:
            self.direction_queue.append(d)

    def step(self):
        if self.direction_queue:
            self.direction = self.direction_queue.pop(0)

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.die()
            return

        # self collision (tail cell will move away unless we grow)
        body_to_check = self.snake[:-1] if self.grow_pending == 0 else self.snake
        if new_head in body_to_check:
            self.die()
            return

        # move
        self.snake.insert(0, new_head)
        head_entity = Entity(model='cube', scale=0.9, position=cell_pos(new_head), color=color.lime)
        self.snake_entities.insert(0, head_entity)

        if new_head == (self.food.x - 0.5, self.food.z - 0.5):
            self.score += 1
            self.speed = max(MIN_SPEED, self.speed - SPEED_STEP)
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.update_ui()
        else:
            self.snake.pop()
            destroy(self.snake_entities.pop())

    def die(self):
        self.dead = True
        message_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        self.update_ui()

    def update(self):
        if self.dead:
            if held_key('r'):
                self.reset()
            return

        for key, d in KEY_MAP.items():
            if pressed_key(key):
                self.queue_direction(d)

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + abs(sin(time.time * 4)) * 0.2

        self.timer += time.dt
        while self.timer >= self.speed:
            self.timer -= self.speed
            self.step()
            if self.dead:
                break


game = Game()


def update():
    game.update()


app.run()
