from ursina import *
import random

GRID = 20

def app():
    ursina = Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(25, 25, 35)

    # --- Camera looking down at an angle ---
    camera.position = (0, 24, -18)
    camera.rotation = (55, 0, 0)

    def cell_pos(col, row):
        return Vec3(col - GRID / 2 + 0.5, 0.5, row - GRID / 2 + 0.5)

    # --- Board ---
    floor = Entity(model='cube', scale=(GRID + 1, 0.5, GRID + 1), y=-0.25,
                   color=color.rgb(60, 100, 60), texture='white_cube',
                   texture_scale=(GRID + 1, GRID + 1))
    for i in range(-1, GRID + 1):
        Entity(model='cube', scale=(GRID + 2, 1, 1), y=0.2,
               position=(0, 0.2, i - GRID / 2), color=color.gray(0.35)) if i in (-1, GRID) else None
    Entity(model='cube', scale=(1, 1, GRID + 2), y=0.2, position=(-GRID / 2 - 0.5, 0.2, 0), color=color.gray(0.35))
    Entity(model='cube', scale=(1, 1, GRID + 2), y=0.2, position=(GRID / 2 + 0.5, 0.2, 0), color=color.gray(0.35))

    # subtle grid lines
    for i in range(1, GRID):
        Entity(model='cube', scale=(0.03, 0.02, GRID), position=(i - GRID / 2, 0.02, 0), color=color.rgb(80, 130, 80))
        Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.02, i - GRID / 2), color=color.rgb(80, 130, 80))

    score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
    msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2, color=color.red)

    class Game(Entity):
        def __init__(self):
            super().__init__()
            self.snake_cells = []
            self.snake_entities = []
            self.direction = Vec2(0, 1)
            self.next_direction = Vec2(0, 1)
            self.food = None
            self.timer = 0.0
            self.game_over = False
            self.score = 0
            self.reset()

        def reset(self):
            self.snake_cells = [(10, 10), (9, 10), (8, 10)]
            self.direction = Vec2(0, 1)
            self.next_direction = Vec2(0, 1)
            self.score = 0
            self.timer = 0.0
            self.game_over = False
            msg_text.text = ''
            score_text.text = 'Score: 0'
            for e in self.snake_entities:
                destroy(e)
            self.snake_entities = []
            for i, (c, r) in enumerate(self.snake_cells):
                self.add_segment(c, r, head=(i == 0))
            self.spawn_food()

        def add_segment(self, col, row, head=False):
            e = Entity(model='cube', scale=0.9, color=color.lime if head else color.green,
                       position=cell_pos(col, row))
            self.snake_entities.append(e)
            return e

        def spawn_food(self):
            free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in self.snake_cells]
            if not free:
                self.win()
                return
            c, r = random.choice(free)
            if self.food:
                self.food.position = cell_pos(c, r)
            else:
                self.food = Entity(model='cube', scale=0.9, color=color.red,
                                   position=cell_pos(c, r))
            self.food.y = 0.5 + abs(time.time() * 2 % 2 - 1) * 0.3

        def step(self):
            if self.game_over:
                return
            self.direction = self.next_direction
            hc, hr = self.snake_cells[0]
            nc, nr = hc + int(self.direction.x), hr + int(self.direction.y)

            # wall collision
            if nc < 0 or nc >= GRID or nr < 0 or nr >= GRID:
                self.die()
                return
            # self collision
            if (nc, nr) in self.snake_cells:
                self.die()
                return

            self.snake_cells.insert(0, (nc, nr))
            ate = (nc, nr) == (int(self.food.x + GRID / 2), int(self.food.z + GRID / 2))
            if ate:
                self.score += 1
                score_text.text = f'Score: {self.score}'
                head = self.add_segment(nc, nr, head=True)
                if self.snake_entities[0]:
                    self.snake_entities[0].color = color.green
                self.snake_entities.insert(0, head)
                head.color = color.lime
                self.spawn_food()
            else:
                old = self.snake_entities.pop()
                destroy(old)
                self.snake_entities[0].color = color.green
                self.add_segment(nc, nr, head=True)
                self.snake_entities[0].color = color.lime

            for e, (c, r) in zip(self.snake_entities, self.snake_cells):
                e.animate_position(cell_pos(c, r), duration=self.interval(),
                                   curve=curve.linear)

        def interval(self):
            return max(0.07, 0.2 - self.score * 0.005)

        def die(self):
            self.game_over = True
            msg_text.text = 'GAME OVER\nPress R to restart'
            msg_text.color = color.red

        def win(self):
            self.game_over = True
            msg_text.text = 'YOU WIN!\nPress R to restart'
            msg_text.color = color.lime

        def update(self):
            if self.game_over:
                return
            self.timer += time.dt
            if self.timer >= self.interval():
                self.timer = 0.0
                self.step()

    game = Game()

    def on_key_press(key):
        if key == 'r':
            game.reset()
            return
        dirs = {
            'w': Vec2(0, 1), 'up arrow': Vec2(0, 1),
            's': Vec2(0, -1), 'down arrow': Vec2(0, -1),
            'a': Vec2(-1, 0), 'left arrow': Vec2(-1, 0),
            'd': Vec2(1, 0), 'right arrow': Vec2(1, 0),
        }
        if key in dirs:
            nd = dirs[key]
            # prevent 180-degree reversal
            if nd + game.direction != Vec2(0, 0):
                game.next_direction = nd

    def update():
        pass

    app.run()

if __name__ == '__main__':
    app()
