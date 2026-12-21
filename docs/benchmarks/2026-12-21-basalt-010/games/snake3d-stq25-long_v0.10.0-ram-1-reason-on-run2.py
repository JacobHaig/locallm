from ursina import *
import random

GRID = 20


class SnakeGame:
    def __init__(self):
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.msg = Text(text='', position=(0, 0.35), scale=2.5,
                        color=color.orange, origin=(0, 0))
        self.reset()

    # ---------- helpers ----------
    @staticmethod
    def world(t):
        return Vec3(t[0] - GRID / 2 + 0.5, 0.5, t[1] - GRID / 2 + 0.5)

    def reset(self):
        for e in self.body_entities:
            destroy(e)
        self.body_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.dead = False
        self.timer = 0.0
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.msg.text = ''

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.pending_dir = (1, 0)

        for i, p in enumerate(self.snake):
            c = Entity(model='cube', position=self.world(p), scale=0.95,
                       color=color.lime if i == 0 else color.green)
            self.body_entities.append(c)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.msg.text = 'YOU WIN! - press R to restart'
            self.dead = True
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube',
                           position=self.world(self.food_pos) + Vec3(0, 0.3, 0),
                           scale=0.6, color=color.red)

    # ---------- input ----------
    def steer(self):
        cand = None
        if held_keys['up arrow'] or held_keys['w']:
            cand = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            cand = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            cand = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            cand = (1, 0)
        if cand is None:
            return
        rev = lambda t: (-t[0], -t[1])
        if cand != rev(self.direction) and cand != rev(self.pending_dir):
            self.pending_dir = cand

    # ---------- main loop ----------
    def update(self):
        if self.dead:
            if held_keys['r']:
                self.reset()
            return

        self.steer()

        self.timer += time.dt
        delay = max(0.08, 0.25 - self.score * 0.006)
        if self.timer >= delay:
            self.timer = 0.0
            self.tick()

        if self.food:
            self.food.rotation_y += time.dt * 120

    def tick(self):
        self.direction = self.pending_dir
        hx, hz = self.snake[0]
        dx, dz = self.direction
        head = (hx + dx, hz + dz)

        # wall collision
        if head[0] < 0 or head[0] >= GRID or head[1] < 0 or head[1] >= GRID:
            self.game_over()
            return

        eating = head == self.food_pos
        body_to_check = self.snake if eating else self.snake[:-1]
        if head in body_to_check:
            self.game_over()
            return

        self.snake.insert(0, head)
        c = Entity(model='cube', position=self.world(head), scale=0.95,
                   color=color.lime if not eating else color.green)
        self.body_entities.insert(0, c)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.body_entities.pop())

    def game_over(self):
        self.dead = True
        self.msg.text = 'GAME OVER - press R to restart'


app = Ursina()
window.title = '3D Snake'
window.size = (1280, 720)

camera.position = (0, 24, -20)
camera.rotation_x = 50

# ground
Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
       color=Color(70, 70, 80))

# border walls
wall_color = color.gray
Entity(model='cube', position=(0, 0.5, -GRID / 2 - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(0, 0.5, GRID / 2 + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_color)
Entity(model='cube', position=(-GRID / 2 - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_color)

game = SnakeGame()


def update():
    game.update()


app.run()
