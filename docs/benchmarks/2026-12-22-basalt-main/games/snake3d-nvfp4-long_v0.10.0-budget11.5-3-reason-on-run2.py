from ursina import *
import random

GRID = 20
BASE_DELAY = 0.22
MIN_DELAY = 0.07
SPEEDUP = 0.008


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(text='', position=(-0.85, 0.42), scale=2,
                               parent=camera, color=color.white)
        self.message = Text(text='', position=(0, 0), scale=4,
                            parent=camera, origin=(0, 0), color=color.red)
        self.reset()

    def cell_pos(self, cell):
        return Vec3(cell[0], 0.5, cell[1])

    def build_board(self):
        Entity(model='cube', scale=(GRID, 1, GRID), position=(9.5, -0.5, 9.5),
               color=rgb(70, 130, 70), collider=None)
        for i in range(GRID + 1):
            Entity(model='cube', scale=(0.06, 0.02, GRID), position=(i - 0.5, 0.02, 9.5),
                   color=color.dark_gray, collider=None)
            Entity(model='cube', scale=(GRID, 0.02, 0.06), position=(9.5, 0.02, i - 0.5),
                   color=color.dark_gray, collider=None)
        wc = rgb(120, 120, 120)
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(9.5, 0, -1), color=wc, collider=None)
        Entity(model='cube', scale=(GRID + 2, 1, 1), position=(9.5, 0, GRID), color=wc, collider=None)
        Entity(model='cube', scale=(1, 1, GRID), position=(-1, 0, 9.5), color=wc, collider=None)
        Entity(model='cube', scale=(1, 1, GRID), position=(GRID, 0, 9.5), color=wc, collider=None)

    def reset(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food', None):
            destroy(self.food)
        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = Vec2(0, -1)
        self.pending = self.direction
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.delay = BASE_DELAY
        self.snake_entities = []
        self.food = None
        self.food_cell = None
        self.message.text = ''
        self.redraw_snake()
        self.spawn_food()
        self.update_score()

    def redraw_snake(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, seg in enumerate(self.snake):
            c = color.lime if i == 0 else color.green
            self.snake_entities.append(
                Entity(model='cube', position=self.cell_pos(seg), scale=0.9,
                       color=c, collider=None))

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.message.text = 'YOU WIN! Press R'
            self.game_over = True
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=self.cell_pos(self.food_cell),
                           scale=0.7, color=color.red, collider=None)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def input(self, key):
        dirs = {
            'up': Vec2(0, -1), 'w': Vec2(0, -1),
            'down': Vec2(0, 1), 's': Vec2(0, 1),
            'left': Vec2(-1, 0), 'a': Vec2(-1, 0),
            'right': Vec2(1, 0), 'd': Vec2(1, 0),
        }
        if key in dirs:
            new_dir = dirs[key]
            if new_dir + self.direction != Vec2(0, 0):
                self.pending = new_dir
        if key == 'r':
            self.reset()

    def update(self):
        if self.game_over:
            return
        if self.food:
            self.food.y = 0.5 + 0.15 * abs(sin(time.real_time * 4))
            self.food.rotation_y += time.dt * 90
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game()

        eating = (nx, nz) == self.food_cell
        body_to_check = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body_to_check:
            return self.end_game()

        self.snake.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.update_score()
            self.delay = max(MIN_DELAY, self.delay - SPEEDUP)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        self.redraw_snake()

    def end_game(self):
        self.game_over = True
        self.message.text = 'GAME OVER - Press R to restart'


def main():
    app = Ursina()
    window.title = '3D Snake'
    Entity(model='plane', scale=200, position=(9.5, -0.51, 9.5),
           color=rgb(40, 80, 40), collider=None)
    camera.position = (9.5, 22, 31)
    camera.look_at(Vec3(9.5, 0, 9.5))
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
