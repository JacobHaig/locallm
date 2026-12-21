from ursina import *
import random

GRID = 20

def cell_to_world(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

class SnakeGame(App):
    def __init__(self):
        super().__init__(fullscreen=False)
        window.title = '3D Snake'
        window.exit_button.visible = False
        window.color = color.rgb(20, 20, 30)
        camera.position = (0, 17, -18)
        camera.rotation_x = 45
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
        self.over_text = Text(text='', position=(0, 0.05), scale=2.2, color=color.red)
        self.reset()

    def build_board(self):
        # ground
        Entity('cube', position=(0, -0.5, 0), scale=(GRID, 1, GRID),
               color=color.rgb(45, 90, 45), texture=None)
        # grid lines
        for i in range(GRID + 1):
            p = i - GRID / 2
            Entity('cube', position=(p, 0.01, 0), scale=(0.04, 0.02, GRID),
                   color=color.rgb(70, 120, 70), texture=None)
            Entity('cube', position=(0, 0.01, p), scale=(GRID, 0.02, 0.04),
                   color=color.rgb(70, 120, 70), texture=None)
        # walls
        wall_col = color.rgb(120, 80, 50)
        Entity('cube', position=(0, 0.4, -GRID / 2 - 0.25), scale=(GRID + 1, 0.8, 0.5),
               color=wall_col, texture=None)
        Entity('cube', position=(0, 0.4, GRID / 2 + 0.25), scale=(GRID + 1, 0.8, 0.5),
               color=wall_col, texture=None)
        Entity('cube', position=(-GRID / 2 - 0.25, 0.4, 0), scale=(0.5, 0.8, GRID + 1),
               color=wall_col, texture=None)
        Entity('cube', position=(GRID / 2 + 0.25, 0.4, 0), scale=(0.5, 0.8, GRID + 1),
               color=wall_col, texture=None)

    def reset(self):
        for m in getattr(self, 'models', []):
            destroy(m)
        if hasattr(self, 'food'):
            destroy(self.food)

        self.models = []
        self.cells = [(GRID // 2, GRID // 2 - i) for i in range(3)]  # head first
        for i, cell in enumerate(self.cells):
            col = color.lime if i == 0 else color.green
            m = Entity(model='cube', position=cell_to_world(cell), scale=0.9,
                       color=col, texture=None)
            self.models.append(m)

        self.dir = (0, 1)          # moving toward +z (away from camera)
        self.queued_dir = None
        self.score = 0
        self.dead = False
        self.interval = 0.2
        self.timer = 0.0
        self.score_text.text = 'Score: 0'
        self.over_text.text = ''
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.game_over()  # board full, you win basically
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=cell_to_world(self.food_cell),
                           scale=0.7, color=color.red, texture=None)

    def game_over(self):
        self.dead = True
        self.over_text.text = 'GAME OVER\nPress R to restart'
        for m in self.models:
            m.color = color.orange_red

    def update(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.25
        if self.dead:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.tick()

    def tick(self):
        # apply queued turn (no reversing)
        if self.queued_dir:
            d = self.queued_dir
            self.queued_dir = None
            if d != self.dir and (d[0] != -self.dir[0] or d[1] != -self.dir[1]):
                self.dir = d

        head = self.cells[0]
        new = (head[0] + self.dir[0], head[1] + self.dir[1])

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.game_over()
            return
        # self collision (tail moves away unless eating)
        will_eat = (new == self.food_cell)
        check = self.cells if will_eat else self.cells[:-1]
        if new in check:
            self.game_over()
            return

        # move
        self.cells.insert(0, new)
        head_model = Entity(model='cube', position=cell_to_world(new), scale=0.9,
                            color=color.lime, texture=None)
        self.models.insert(0, head_model)
        self.models[1].color = color.green

        if will_eat:
            # grow: add a segment at the old tail position
            tail = self.cells[-1]
            m = Entity(model='cube', position=cell_to_world(tail), scale=0.9,
                       color=color.green, texture=None)
            self.models.append(m)
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(0.06, self.interval - 0.006)  # speed up
            self.spawn_food()
        else:
            destroy(self.models.pop())
            self.cells.pop()

    def queue_direction(self, d):
        if not self.dead:
            self.queued_dir = d

    def on_key_press(self, key, modifiers):
        k = key.lower().replace(' ', '')
        if k in ('uparrow', 'w', 'z'):
            self.queue_direction((0, 1))
        elif k in ('downarrow', 's'):
            self.queue_direction((0, -1))
        elif k in ('leftarrow', 'a', 'q'):
            self.queue_direction((-1, 0))
        elif k in ('rightarrow', 'd'):
            self.queue_direction((1, 0))
        elif k == 'r':
            self.reset()

if __name__ == '__main__':
    app = SnakeGame()
    app.run()
