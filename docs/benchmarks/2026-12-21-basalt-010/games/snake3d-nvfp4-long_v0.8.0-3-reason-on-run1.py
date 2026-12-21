from ursina import *
import random
import math

GRID = 20
OFF = (GRID - 1) / 2
BASE_INTERVAL = 0.24
MIN_INTERVAL = 0.08

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

Sky(color=Color(25, 30, 55))
DirectionalLight(y=60, rotation=(50, -40, 0), shadows=True)
AmbientLight(-0.25)

camera.position = (0, 26, 18)
camera.rotation = (55, 0, 0)

# Board
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.from_hex('#1b5e20'), y=0)
wall_col = color.from_hex('#37474f')
walls = [
    Entity(model='cube', position=(0, 0.5, -(OFF + 1)), scale=(GRID + 2, 1, 1), color=wall_col),
    Entity(model='cube', position=(0, 0.5, (OFF + 1)), scale=(GRID + 2, 1, 1), color=wall_col),
    Entity(model='cube', position=(-(OFF + 1), 0.5, 0), scale=(1, 1, GRID), color=wall_col),
    Entity(model='cube', position=((OFF + 1), 0.5, 0), scale=(1, 1, GRID), color=wall_col),
]

hud = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
msg = Text(text='Steer with Arrow Keys or WASD', position=(-0.42, -0.46), scale=1.1, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='', position=(-0.4, 0.05), scale=1.8, color=color.red)

KEY_DIRS = {
    'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0),
    'up arrow': (0, 1), 'down arrow': (0, -1), 'left arrow': (-1, 0), 'right arrow': (1, 0),
}


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake_ents = []
        self.food = None
        self.food_pos = None
        self.reset()

    def world(self, cx, cy):
        return (cx - OFF, 0.5, cy - OFF)

    def reset(self):
        for e in self.snake_ents:
            destroy(e)
        self.snake_ents = []
        if self.food:
            destroy(self.food)
            self.food = None
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.queue = []
        self.score = 0
        self.timer = 0.0
        self.dead = False
        hud.text = 'Score: 0'
        game_over_text.text = ''
        self.sync()
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.dead = True
            game_over_text.text = 'YOU WIN!\nPress R to play again'
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=self.world(*self.food_pos))

    def try_turn(self, d):
        last = self.queue[-1] if self.queue else self.direction
        if d == last:
            return
        if d[0] == -last[0] and d[1] == -last[1]:
            return
        if len(self.queue) < 2:
            self.queue.append(d)

    def sync(self):
        while len(self.snake_ents) < len(self.snake):
            self.snake_ents.append(Entity(model='cube', scale=0.92, color=color.green))
        for i, e in enumerate(self.snake_ents):
            e.color = color.lime if i == 0 else color.green
            e.position = self.world(*self.snake[i])

    def game_over(self):
        self.dead = True
        game_over_text.text = f'GAME OVER  -  Score: {self.score}\nPress R to restart'

    def move(self):
        if self.queue:
            self.direction = self.queue.pop(0)
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]
        if not (0 <= nx < GRID and 0 <= ny < GRID) or (nx, ny) in self.snake:
            self.game_over()
            return
        self.snake.insert(0, (nx, ny))
        if (nx, ny) == self.food_pos:
            self.score += 1
            hud.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()
        self.sync()

    def update(self):
        if held_keys['escape']:
            application.quit()
        if self.dead:
            if held_keys['r']:
                self.reset()
            return
        for key, d in KEY_DIRS.items():
            if held_keys[key]:
                self.try_turn(d)
                break
        self.timer += time.dt
        interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.006)
        if self.timer >= interval:
            self.timer = 0.0
            self.move()
        if self.food:
            s = 0.8 + 0.1 * math.sin(time.real_time * 6)
            self.food.scale = Vec3(s, s, s)


game = Game()

app.run()
