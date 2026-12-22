from ursina import *
import random

GRID = 20
BASE_INTERVAL = 0.25      # seconds per step at start
MIN_INTERVAL = 0.08       # fastest allowed step
SPEEDUP_PER_FOOD = 0.008  # how much faster each food makes the snake


def world_pos(cell):
    """Convert a 2D grid cell (x, y) into a world position (Vec3)."""
    return Vec3(cell.x - GRID / 2 + 0.5, 0.5, cell.y - GRID / 2 + 0.5)


class SnakeGame(App):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake - Ursina'
        camera.position = (0, 19, 17)
        camera.rotation = (47, 0, 0)

        self.build_board()

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.hint_text = Text(text='Arrow keys / WASD to steer   |   R to restart',
                              position=(-0.5, -0.45), scale=1.0, color=color.gray)
        self.game_over_text = Text(text='', position=(0, 0), scale=2.5,
                                   color=color.red, anchor_center=True)
        self.game_over_text.enabled = False

        self.reset_game()

    # ------------------------------------------------------------------ board
    def build_board(self):
        # checkered floor tiles
        for y in range(GRID):
            for x in range(GRID):
                c = color.green.darken(0.75) if (x + y) % 2 == 0 else color.green.darken(0.85)
                Entity(model='plane', scale=1, position=(x - GRID / 2 + 0.5, 0, y - GRID / 2 + 0.5),
                       color=c, texture='white_cube')
        # border walls
        wall_color = color.gray.darken(0.6)
        half = GRID / 2
        Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, -half - 0.25), color=wall_color)
        Entity(model='cube', scale=(GRID + 1, 1, 0.5), position=(0, 0.5, half + 0.25), color=wall_color)
        Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(-half - 0.25, 0.5, 0), color=wall_color)
        Entity(model='cube', scale=(0.5, 1, GRID + 1), position=(half + 0.25, 0.5, 0), color=wall_color)

    # -------------------------------------------------------------- game logic
    def reset_game(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food', None):
            destroy(self.food)

        self.snake_entities = []
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.pending = []

        # cells are Vec2 grid coordinates, head first
        self.cells = [Vec2(5, 10), Vec2(4, 10), Vec2(3, 10)]
        self.direction = Vec2(1, 0)

        for i, cell in enumerate(self.cells):
            col = color.green.lighten(0.0) if i == 0 else color.green.darken(0.15 * i)
            e = Entity(model='cube', scale=0.95, position=world_pos(cell), color=col)
            self.snake_entities.append(e)

        self.food_cell = None
        self.food = None
        self.spawn_food()
        self.update_score_text()
        self.game_over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.cells)
        free = [Vec2(x, y) for x in range(GRID) for y in range(GRID)
                if Vec2(x, y) not in occupied]
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, position=world_pos(self.food_cell),
                           color=color.red)

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    def game_over(self):
        self.game_over = True
        self.game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        self.game_over_text.enabled = True

    def win(self):
        self.game_over = True
        self.game_over_text.text = f'YOU WIN!\nScore: {self.score}\n\nPress R to restart'
        self.game_over_text.enabled = True

    def step(self):
        if self.pending:
            self.direction = self.pending.pop(0)

        head = self.cells[0]
        new_cell = head + self.direction

        # wall collision
        if new_cell.x < 0 or new_cell.x >= GRID or new_cell.y < 0 or new_cell.y >= GRID:
            self.game_over()
            return

        eating = (self.food_cell is not None and new_cell == self.food_cell)

        # self collision (tail cell is freed this step unless growing)
        body_to_check = self.cells if eating else self.cells[:-1]
        if new_cell in body_to_check:
            self.game_over()
            return

        # move
        head_entity = Entity(model='cube', scale=0.95, position=world_pos(new_cell),
                             color=color.green.lighten(0.1))
        self.snake_entities.insert(0, head_entity)
        self.cells.insert(0, new_cell)

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP_PER_FOOD)
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.update_score_text()
        else:
            tail_entity = self.snake_entities.pop()
            destroy(tail_entity)
            self.cells.pop()

        # darken older segments a bit for style
        for i, e in enumerate(self.snake_entities[1:], start=1):
            e.color = color.green.darken(min(0.6, 0.08 * i))

    # ----------------------------------------------------------------- update
    def update(self):
        if self.game_over:
            return

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.position.y = 0.5 + sin(time.time() * 4) * 0.12

    # ------------------------------------------------------------------ input
    def input(self, key):
        if key in ('r', 'R'):
            if self.game_over:
                self.reset_game()
            return

        if self.game_over:
            return

        d = None
        if key in ('up arrow', 'w', 'W'):
            d = Vec2(0, -1)
        elif key in ('down arrow', 's', 'S'):
            d = Vec2(0, 1)
        elif key in ('left arrow', 'a', 'A'):
            d = Vec2(-1, 0)
        elif key in ('right arrow', 'd', 'D'):
            d = Vec2(1, 0)

        if d is not None:
            last = self.pending[-1] if self.pending else self.direction
            if d != last and (d.x != -last.x or d.y != -last.y):
                self.pending.append(d)
                if len(self.pending) > 2:
                    self.pending.pop(0)


if __name__ == '__main__':
    SnakeGame().run()
