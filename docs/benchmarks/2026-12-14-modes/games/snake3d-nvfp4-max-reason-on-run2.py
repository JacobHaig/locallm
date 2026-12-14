from ursina import *
import random
from collections import deque

GRID = 20
CELL_OFFSET = (GRID - 1) / 2


def cell_to_pos(cx, cy):
    return Vec3(cx - CELL_OFFSET, 0.5, cy - CELL_OFFSET)


app = Ursina()
window.title = '3D Snake'
window.size = (1024, 768)

Sky(color=rgb(110, 180, 255))
camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, rotation=(55, -30, 0), shadows=True)
DirectionalLight(y=20, rotation=(55, 30, 0), shadows=False)

# Board floor with subtle grid lines
grid_tex = load_texture('white_cube')
floor = Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5,
               color=rgb(46, 139, 46), texture=grid_tex,
               texture_scale=(GRID, GRID))

# Walls around the board
wall_color = rgb(90, 60, 30)
t = 0.5
w_len = GRID + 2 * t
w_off = GRID / 2 + t / 2
Entity(model='cube', scale=(w_len, 1.4, t), position=(0, 0.2, -w_off), color=wall_color)
Entity(model='cube', scale=(w_len, 1.4, t), position=(0, 0.2, w_off), color=wall_color)
Entity(model='cube', scale=(t, 1.4, w_len), position=(-w_off, 0.2, 0), color=wall_color)
Entity(model='cube', scale=(t, 1.4, w_len), position=(w_off, 0.2, 0), color=wall_color)

# Food
food = Entity(model='cube', scale=0.8, color=color.yellow)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
gameover_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0),
                     origin=(0, 0), scale=3.5, color=rgb(255, 60, 60),
                     visible=False, alignment='center')
Text(text='WASD / Arrow keys to move', position=(-0.85, -0.45), origin=(-0.5, 0.5),
     scale=1.4, color=color.white)


class SnakeGame:
    def __init__(self):
        self.entities = []
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.cells = deque()
        start = GRID // 2
        # 3-cell snake near the center, heading +x
        for i in range(3):
            cx = start - i
            self.cells.append((cx, start))
            col = rgb(0, 230, 80) if i == 0 else rgb(0, 170, 60)
            self.entities.append(Entity(model='cube', scale=0.9, color=col,
                                        position=cell_to_pos(cx, start)))
        self.direction = (1, 0)
        self.pending = None
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.move_interval = 0.22
        score_text.text = 'Score: 0'
        gameover_text.visible = False
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.end_game('YOU WIN!\nPress R to restart')
            return
        cx, cy = random.choice(free)
        food.position = cell_to_pos(cx, cy)
        self.food_cell = (cx, cy)

    def end_game(self, message='GAME OVER\nPress R to restart'):
        self.game_over = True
        gameover_text.text = message
        gameover_text.visible = True

    def read_input(self):
        d = None
        if held_keys['w'] or held_keys['up arrow']:
            d = (0, 1)
        elif held_keys['s'] or held_keys['down arrow']:
            d = (0, -1)
        elif held_keys['a'] or held_keys['left arrow']:
            d = (-1, 0)
        elif held_keys['d'] or held_keys['right arrow']:
            d = (1, 0)
        if d and (d[0] != -self.direction[0] or d[1] != -self.direction[1]):
            self.pending = d

    def step(self):
        if self.pending:
            self.direction = self.pending
            self.pending = None
        dx, dy = self.direction
        hx, hy = self.cells[0]
        nx, ny = hx + dx, hy + dy

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        eating = (nx, ny) == self.food_cell
        body_to_check = self.cells if eating else list(self.cells)[:-1]
        # self collision
        if (nx, ny) in body_to_check:
            self.end_game()
            return

        self.cells.appendleft((nx, ny))
        if eating:
            self.entities.append(Entity(model='cube', scale=0.9,
                                        color=rgb(0, 230, 80),
                                        position=cell_to_pos(nx, ny)))
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_interval = max(0.07, 0.22 - self.score * 0.006)
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.entities.pop())

        for e, (cx, cy) in zip(self.entities, self.cells):
            e.position = cell_to_pos(cx, cy)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return
        self.read_input()
        self.timer += time.dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()


game = SnakeGame()


def update():
    game.update()
    food.y = 0.45 + sin(time.time() * 4) * 0.12
    food.rotation_y += 90 * time.dt
    if held_keys['escape']:
        application.quit()


app.run()
