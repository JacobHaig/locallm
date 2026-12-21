from ursina import *
import random
import time

GRID = 20
OFF = GRID // 2


def cell_pos(gx, gz):
    """Convert grid cell (gx, gz) to world position."""
    return Vec3(gx - OFF + 0.5, 0.5, gz - OFF + 0.5)


class Game:
    def __init__(self):
        self.app = Ursina(title='3D Snake')
        window.color = color.rgb(25, 30, 40)

        camera.position = (0, 24, -20)
        camera.look_at(Vec3(0, 0, 0))

        # board floor
        Entity(model='cube', texture='white_cube', scale=(GRID, 1, GRID),
               position=(0, -0.5, 0), color=color.rgb(40, 90, 40))

        # low walls around the board
        wall_color = color.rgb(90, 90, 110)
        Entity(model='cube', texture='white_cube', scale=(GRID + 1, 0.6, 0.5),
               position=(0, 0, -OFF - 0.25), color=wall_color)
        Entity(model='cube', texture='white_cube', scale=(GRID + 1, 0.6, 0.5),
               position=(0, 0, OFF + 0.25), color=wall_color)
        Entity(model='cube', texture='white_cube', scale=(0.5, 0.6, GRID + 1),
               position=(-OFF - 0.25, 0, 0), color=wall_color)
        Entity(model='cube', texture='white_cube', scale=(0.5, 0.6, GRID + 1),
               position=(OFF + 0.25, 0, 0), color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.6, color=color.white)
        self.over_text = Text(text='', position=(0, 0), origin=(0, 0),
                              scale=2, color=color.orange, visible=False)

        self.segs = []
        self.food = None
        self.food_pos = None
        self.reset()

    def reset(self):
        for e in self.segs:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segs = []
        self.food = None
        self.food_pos = None

        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.direction = Vec2(1, 0)
        self.pending = Vec2(1, 0)
        self.score = 0
        self.game_over = False
        self.over_text.visible = False
        self.score_text.text = 'Score: 0'

        for i, (gx, gz) in enumerate(self.snake):
            col = color.green if i == 0 else color.rgb(0, 140, 60)
            self.segs.append(Entity(model='cube', scale=0.9,
                                    position=cell_pos(gx, gz), color=col))

        self.spawn_food()
        self.last_move = time.time()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game('You WIN')
            return
        gx, gz = random.choice(free)
        self.food_pos = (gx, gz)
        self.food = Entity(model='cube', scale=0.9,
                           position=cell_pos(gx, gz), color=color.red)

    def end_game(self, msg='Game Over'):
        self.game_over = True
        self.over_text.text = f'{msg}!\nScore: {self.score}\nPress R to restart'
        self.over_text.visible = True

    def update(self):
        if self.food:
            self.food.rotation.y += time.dt * 90

        if self.game_over:
            return

        # speed increases gradually with score
        interval = max(0.07, 0.25 - self.score * 0.006)
        if time.time() - self.last_move >= interval:
            self.last_move = time.time()
            self.step()

    def step(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction.x, hz + self.direction.y

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game()
            return

        eats = (nx, nz) == self.food_pos
        body = self.snake if eats else self.snake[:-1]

        # self collision
        if (nx, nz) in body:
            self.end_game()
            return

        self.snake.insert(0, (nx, nz))
        if eats:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.segs.append(Entity(model='cube', scale=0.9,
                                    color=color.rgb(0, 140, 60)))
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segs.pop())

        for seg, (gx, gz) in zip(self.segs, self.snake):
            seg.position = cell_pos(gx, gz)

    def handle_key(self, key):
        dirs = {
            'up arrow': Vec2(0, 1), 'w': Vec2(0, 1),
            'down arrow': Vec2(0, -1), 's': Vec2(0, -1),
            'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
            'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
        }
        if key == 'r':
            self.reset()
            return
        if key in dirs and not self.game_over:
            nd = dirs[key]
            if nd != -self.direction:  # no instant reversal
                self.pending = nd


game = None


def input(key):
    if game:
        game.handle_key(key)


if __name__ == '__main__':
    game = Game()
    app.run()
