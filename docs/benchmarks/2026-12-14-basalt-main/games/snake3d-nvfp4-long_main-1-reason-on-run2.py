from ursina import *
import random

GRID = 20
START_INTERVAL = 0.25
MIN_INTERVAL = 0.07
SPEED_STEP = 0.012


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.new_game()

    # ---------- board ----------
    def build_board(self):
        Entity(model='plane', scale=GRID, y=0,
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(35, 95, 45), collider=None)

        wall_color = color.rgb(90, 90, 100)
        half = GRID / 2.0
        walls = [
            ((0, 0.5, -half - 0.25), (GRID + 1, 1, 0.5)),
            ((0, 0.5, half + 0.25), (GRID + 1, 1, 0.5)),
            ((-half - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
            ((half + 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
        ]
        for pos, scl in walls:
            Entity(model='cube', position=pos, scale=scl,
                   color=wall_color, collider=None)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               origin=(-0.5, 0.5), scale=2, color=color.white)
        self.msg_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                             scale=3, color=color.red)

        camera.position = (0, 22, -16)
        camera.look_at(Vec3(0, 0, 0))

    # ---------- helpers ----------
    def cell_to_pos(self, cell):
        x, y = cell
        return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

    def make_segment(self, cell, color):
        return Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=self.cell_to_pos(cell), color=color,
                      collider=None)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_cell = random.choice(free)
        self.food_entity.position = self.cell_to_pos(self.food_cell)

    # ---------- game state ----------
    def new_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.interval = START_INTERVAL
        self.timer = 0.0
        self.game_over = False

        for i, cell in enumerate(self.snake):
            c = color.lime if i == 0 else color.green
            self.snake_entities.append(self.make_segment(cell, c))

        if not hasattr(self, 'food_entity') or self.food_entity is None:
            self.food_entity = self.make_segment((0, 0), color.red)
        self.spawn_food()

        self.score_text.text = 'Score: 0'
        self.msg_text.text = ''

    def end_game(self, text):
        self.game_over = True
        self.msg_text.text = text + '\nPress R to restart'

    # ---------- input ----------
    def handle_input(self):
        if held_keys['r']:
            self.new_game()
            return

        dirs = []
        if held_keys['w'] or held_keys['up arrow']:
            dirs.append((0, 1))
        if held_keys['s'] or held_keys['down arrow']:
            dirs.append((0, -1))
        if held_keys['a'] or held_keys['left arrow']:
            dirs.append((-1, 0))
        if held_keys['d'] or held_keys['right arrow']:
            dirs.append((1, 0))

        for d in dirs:
            if d != (-self.direction[0], -self.direction[1]):
                self.pending_dir = d
                break

    # ---------- logic ----------
    def step(self):
        self.direction = self.pending_dir
        dx, dy = self.direction
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.end_game('GAME OVER - hit the wall!')
            return

        eating = ((nx, ny) == self.food_cell)
        body = self.snake if eating else self.snake[:-1]
        if (nx, ny) in body:
            self.end_game('GAME OVER - hit yourself!')
            return

        self.snake.insert(0, (nx, ny))
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(MIN_INTERVAL, self.interval - SPEED_STEP)
            self.spawn_food()
        else:
            self.snake.pop()

        # keep entity count in sync and move segments
        while len(self.snake_entities) < len(self.snake):
            self.snake_entities.append(
                self.make_segment(self.snake[-1], color.green))
        for i, (ent, cell) in enumerate(zip(self.snake_entities, self.snake)):
            ent.position = self.cell_to_pos(cell)
            ent.color = color.lime if i == 0 else color.green

    def update(self):
        self.handle_input()
        if self.game_over:
            return
        self.timer += time.dt
        while self.timer >= self.interval and not self.game_over:
            self.timer -= self.interval
            self.step()


if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'
    Sky(color=color.rgb(20, 20, 40))
    Entity(model='plane', scale=200, y=-0.1, color=color.rgb(15, 50, 25),
           collider=None)
    game = SnakeGame()
    app.run()
