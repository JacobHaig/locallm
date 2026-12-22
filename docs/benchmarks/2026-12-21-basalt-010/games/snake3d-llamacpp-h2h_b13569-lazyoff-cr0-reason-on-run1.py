from ursina import *
import random

GRID = 20
CELL = 1.0

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 18, 28)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---- board ----
Entity(model='plane', scale=(GRID * CELL + 2, 1, GRID * CELL + 2),
       color=color.rgb(40, 46, 64), y=-0.01)

wall_color = color.rgb(90, 100, 130)
half = GRID * CELL / 2
Entity(model='cube', position=(0, 0.4, -half - 0.5), scale=(GRID * CELL + 2, 0.8, 1), color=wall_color)
Entity(model='cube', position=(0, 0.4, half + 0.5), scale=(GRID * CELL + 2, 0.8, 1), color=wall_color)
Entity(model='cube', position=(-half - 0.5, 0.4, 0), scale=(1, 0.8, GRID * CELL + 2), color=wall_color)
Entity(model='cube', position=(half + 0.5, 0.4, 0), scale=(1, 0.8, GRID * CELL + 2), color=wall_color)

# ---- camera ----
camera.position = (0, 20, 17)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 55

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6,
                  color=color.white, origin=(-0.5, 0.5))
over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                 origin=(0, 0), enabled=False)


def world_pos(gx, gz):
    return Vec3((gx - (GRID - 1) / 2) * CELL, 0.5, (gz - (GRID - 1) / 2) * CELL)


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.segments = []
        self.food = None
        self.food_pos = None
        self.timer = 0.0
        self.reset()

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments.clear()
        if self.food:
            destroy(self.food)
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        over_text.enabled = False
        over_text.text = ''
        for i, (gx, gz) in enumerate(self.snake):
            if i == 0:
                seg = Entity(model='cube', scale=0.95, color=color.rgb(80, 220, 90),
                             position=world_pos(gx, gz))
            else:
                seg = Entity(model='cube', scale=0.85, color=color.rgb(50, 170, 70),
                             position=world_pos(gx, gz))
            self.segments.append(seg)
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.game_over = True
            over_text.text = 'YOU WIN!\nPress R to restart'
            over_text.enabled = True
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.rgb(230, 60, 60),
                           position=world_pos(*self.food_pos))

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def set_direction(self, d):
        # block 180-degree turns
        if (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            return
        self.next_direction = d

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        nh = (head[0] + self.direction[0], head[1] + self.direction[1])

        hit_wall = not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID)
        hit_self = (nh in self.snake) and (nh != self.snake[-1])
        if hit_wall or hit_self:
            self.game_over = True
            over_text.text = 'GAME OVER\nPress R to restart'
            over_text.enabled = True
            return

        self.snake.insert(0, nh)
        if nh == self.food_pos:
            self.score += 1
            destroy(self.food)
            self.food = None
            self.update_score()
            tail = self.snake[-1]
            seg = Entity(model='cube', scale=0.85, color=color.rgb(50, 170, 70),
                         position=world_pos(*tail))
            self.segments.append(seg)
            self.spawn_food()
        else:
            self.snake.pop()

        for seg, (gx, gz) in zip(self.segments, self.snake):
            seg.position = world_pos(gx, gz)

    def update(self):
        if self.game_over:
            return

        if held_keys['up arrow'] or held_keys['w']:
            self.set_direction((0, -1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.set_direction((0, 1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.set_direction((-1, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.set_direction((1, 0))

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + math.sin(time.real_time * 4) * 0.1

        self.timer += time.dt
        interval = max(0.06, 0.18 - self.score * 0.005)
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


def input(key):
    if key == 'r':
        game.reset()


game = SnakeGame()
app.run()
