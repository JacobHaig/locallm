from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2


class Snake3D(App):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake'
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        camera.position = (0, 22, -16)
        camera.rotation_x = 55

        self.build_board()
        self.ui_score = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.ui_over = Text(text='', origin=(-0.5, 0.5), position=(0, 0.3), scale=2, color=color.red)
        self.food = Entity(model='cube', scale=0.7, color=color.red)
        self.reset_game()

    def build_board(self):
        Entity(model='cube', scale=(GRID + 2, 1, GRID + 2),
               position=(0, -0.5, 0), color=color.dark_gray)
        for i in range(GRID + 1):
            x = i - HALF - 0.5
            Entity(model='cube', scale=(0.03, 0.02, GRID + 1),
                   position=(x, 0.01, 0), color=color.gray)
            z = i - HALF - 0.5
            Entity(model='cube', scale=(GRID + 1, 0.02, 0.03),
                   position=(0, 0.01, z), color=color.gray)
        # border walls
        Entity(model='cube', scale=(1, 0.6, GRID + 2),
               position=(-(HALF + 1), 0.3, 0), color=color.maroon)
        Entity(model='cube', scale=(1, 0.6, GRID + 2),
               position=(HALF + 1, 0.3, 0), color=color.maroon)
        Entity(model='cube', scale=(GRID + 2, 0.6, 1),
               position=(0, 0.3, -(HALF + 1)), color=color.maroon)
        Entity(model='cube', scale=(GRID + 2, 0.6, 1),
               position=(0, 0.3, HALF + 1), color=color.maroon)

    def world(self, i, j):
        return Vec3(i - HALF, 0.5, j - HALF)

    def reset_game(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        self.snake = [(10, 10), (9, 10), (8, 10)]
        for idx, (i, j) in enumerate(self.snake):
            col = color.lime if idx == 0 else color.green
            ent = Entity(model='cube', scale=0.9, position=self.world(i, j), color=col)
            self.segments.append(ent)
        self.direction = (0, 1)
        self.new_direction = (0, 1)
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.ui_over.text = ''
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.snake]
        i, j = random.choice(free)
        self.food.position = self.world(i, j)
        self.food_cell = (i, j)

    def move_interval(self):
        return max(0.06, 0.20 - self.score * 0.004)

    def update_score(self):
        self.ui_score.text = f'Score: {self.score}'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return
        want = None
        if key in ('up arrow', 'w'):
            want = (0, 1)
        elif key in ('down arrow', 's'):
            want = (0, -1)
        elif key in ('left arrow', 'a'):
            want = (-1, 0)
        elif key in ('right arrow', 'd'):
            want = (1, 0)
        if want is not None:
            dx, dz = self.direction
            if (want[0], want[1]) != (-dx, -dz):
                self.new_direction = want

    def update(self):
        if self.game_over:
            return
        self.food.rotation_y += time.dt * 90
        self.timer += time.dt
        if self.timer >= self.move_interval():
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.new_direction
        dx, dz = self.direction
        head = self.snake[0]
        nh = (head[0] + dx, head[1] + dz)

        # wall collision
        if not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID):
            self.end_game()
            return

        eating = (nh == self.food_cell)
        # self collision (tail cell frees up if not eating)
        body_check = self.snake if eating else self.snake[:-1]
        if nh in body_check:
            self.end_game()
            return

        self.snake.insert(0, nh)
        if eating:
            self.score += 1
            self.update_score()
            idx = 0
            ent = Entity(model='cube', scale=0.9, position=self.world(*nh), color=color.lime)
            self.segments.insert(idx, ent)
            self.spawn_food()
        else:
            self.snake.pop()
            tail = self.segments.pop()
            destroy(tail)

        # recolor head
        for idx, ent in enumerate(self.segments):
            ent.color = color.lime if idx == 0 else color.green
            ent.position = self.world(*self.snake[idx])

    def end_game(self):
        self.game_over = True
        self.ui_over.text = f'Game Over!  Score: {self.score}\nPress R to restart'


app = Snake3D()
app.run()
