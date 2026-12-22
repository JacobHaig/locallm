from ursina import *
import random

GRID = 20
OFF = GRID / 2 - 0.5
DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


class SnakeGame(App):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake'
        window.color = color.rgb(20, 24, 34)

        # camera looking down at an angle
        camera.position = (0, 22, -16)
        camera.rotation = (55, 0, 0)

        # board
        Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.05, 0),
               texture='white_cube', texture_scale=(GRID, GRID), color=color.gray.dark)

        # walls around the border
        h = GRID + 2
        Entity(model='cube', scale=(h, 0.5, 1), position=(0, 0.25, -OFF - 1), color=color.gray)
        Entity(model='cube', scale=(h, 0.5, 1), position=(0, 0.25, OFF + 1), color=color.gray)
        Entity(model='cube', scale=(1, 0.5, h), position=(-OFF - 1, 0.25, 0), color=color.gray)
        Entity(model='cube', scale=(1, 0.5, h), position=(OFF + 1, 0.25, 0), color=color.gray)

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.4, color=color.white)
        self.gameover_text = Text(text='', origin=(0, 0), scale=2.2, color=color.red)

        self.start()

    # ---------- setup / reset ----------

    def cell_pos(self, cell):
        return (cell[0] - OFF, 0.5, cell[1] - OFF)

    def start(self):
        self.snake_cells = [(10, 9), (10, 10), (10, 11)]  # head first
        self.snake_entities = []
        for i, cell in enumerate(self.snake_cells):
            c = color.green.lighter if i == 0 else color.green
            self.snake_entities.append(Entity(model='cube',
                                              position=self.cell_pos(cell), color=c))
        self.direction = 'up'
        self.pending = None
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.food_cell = None
        self.food = None
        self.spawn_food()
        self.gameover_text.text = ''
        self.update_score()

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.start()

    # ---------- helpers ----------

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake_cells]
        if not free:
            self.game_over = True
            self.gameover_text.text = 'YOU WIN!\nPress R to restart'
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=self.cell_pos(self.food_cell),
                           scale=0.85, color=color.red)

    def queue_turn(self, d):
        base = self.pending if self.pending else self.direction
        if OPPOSITE[d] != base:
            self.pending = d

    # ---------- game logic ----------

    def step(self):
        if self.pending:
            self.direction = self.pending
            self.pending = None

        dx, dz = DIRS[self.direction]
        hx, hz = self.snake_cells[0]
        nx, nz = hx + dx, hz + dz

        # wall or self collision
        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake_cells:
            self.end_game()
            return

        # old head becomes body color
        self.snake_entities[0].color = color.green

        # add new head
        self.snake_entities.append(
            Entity(model='cube', position=self.cell_pos((nx, nz)), color=color.green.lighter))
        self.snake_cells.insert(0, (nx, nz))

        if (nx, nz) == self.food_cell:
            self.score += 1
            destroy(self.food)
            self.spawn_food()
            self.update_score()
        else:
            # grow only on food, otherwise drop the tail
            tail = self.snake_entities.pop(0)
            destroy(tail)
            self.snake_cells.pop()

    def end_game(self):
        self.game_over = True
        self.gameover_text.text = 'GAME OVER\nPress R to restart'

    # ---------- input / loop ----------

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.restart()
            return

        if held_keys['up arrow'] or held_keys['w']:
            self.queue_turn('up')
        if held_keys['down arrow'] or held_keys['s']:
            self.queue_turn('down')
        if held_keys['left arrow'] or held_keys['a']:
            self.queue_turn('left')
        if held_keys['right arrow'] or held_keys['d']:
            self.queue_turn('right')

        # gradual speed increase based on score
        self.timer += time.dt
        interval = max(0.07, 0.18 - self.score * 0.004)
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


if __name__ == '__main__':
    app = Ursina()
    game = SnakeGame()
    app.run()
