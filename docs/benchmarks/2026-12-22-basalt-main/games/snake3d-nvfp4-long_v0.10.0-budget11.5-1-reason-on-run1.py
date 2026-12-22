from ursina import *
import random

GRID = 20          # board size in cells
START_LEN = 4
START_SPEED = 0.28   # seconds per step
MIN_SPEED = 0.08
SPEED_STEP = 0.012   # how much faster per food eaten


def cell_to_world(gx, gz):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)


class SnakeGame(UrsinaWindow):
    def __init__(self):
        super().__init__(title='3D Snake', fullscreen=False)
        camera.position = (0, 22, -18)
        camera.rotation = (50, 0, 0)
        self.build_board()
        self.build_ui()
        self.reset_game()

    def build_board(self):
        floor = Entity(
            model='plane',
            scale=(GRID, 1, GRID),
            texture='grid',
            texture_scale=(GRID, GRID),
            color=color.from_hex('#2e5d34'),
            y=0,
        )
        wall_color = color.from_hex('#8d6e4a')
        h = 1.2
        t = 0.4
        Entity(model='cube', scale=(GRID + 2 * t, h, t), y=h / 2, z= GRID / 2 + t / 2, color=wall_color)
        Entity(model='cube', scale=(GRID + 2 * t, h, t), y=h / 2, z=-GRID / 2 - t / 2, color=wall_color)
        Entity(model='cube', scale=(t, h, GRID), y=h / 2, x= GRID / 2 + t / 2, color=wall_color)
        Entity(model='cube', scale=(t, h, GRID), y=h / 2, x=-GRID / 2 - t / 2, color=wall_color)

    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.42),
                               scale=2.2, color=color.white)
        self.msg_text = Text(text='', position=(0, 0.5), origin=(0, 0),
                             scale=3, color=color.orange)

    def reset_game(self):
        # clear old snake / food
        for e in self.snake if hasattr(self, 'snake') else []:
            destroy(e)
        if hasattr(self, 'food'):
            destroy(self.food)

        self.snake = []
        start_x = GRID // 2
        start_z = GRID // 2
        for i in range(START_LEN):
            gx, gz = start_x - i, start_z
            seg = Entity(model='cube', scale=0.9, position=cell_to_world(gx, gz),
                         color=color.lime)
            self.snake.append((gx, gz, seg))

        self.direction = (0, 1)       # (dx, dz) on grid, moving +z
        self.pending_dir = self.direction
        self.grow = 0
        self.score = 0
        self.interval = START_SPEED
        self.timer = 0.0
        self.game_over = False
        self.msg_text.text = ''
        self.update_score()
        self.spawn_food()

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        occupied = {(gx, gz) for gx, gz, _ in self.snake}
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.win_game()
            return
        gx, gz = random.choice(free)
        if not hasattr(self, 'food'):
            self.food = Entity(model='cube', scale=0.8,
                               color=color.red)
        self.food_cell = (gx, gz)
        self.food.position = cell_to_world(gx, gz)
        self.food.y = 0.45

    def handle_input(self):
        dx, dz = self.pending_dir
        new = None
        if held_keys['up arrow'] or held_keys['w']:
            new = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            new = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            new = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            new = (1, 0)

        if new is not None:
            # forbid 180-degree turns
            if (new[0] != -dx or new[1] != -dz):
                self.pending_dir = new

    def step(self):
        self.direction = self.pending_dir
        hx, hz, _ = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game('CRASHED INTO A WALL!')
            return

        # self collision (tail cell will move away, so ignore it if not growing)
        body_cells = [(gx, gz) for gx, gz, _ in self.snake]
        if self.grow == 0:
            body_cells = body_cells[:-1]
        if (nx, nz) in body_cells:
            self.end_game('ATE YOURSELF!')
            return

        # move: new head
        head = Entity(model='cube', scale=0.9, position=cell_to_world(nx, nz),
                      color=color.lime)
        self.snake.insert(0, (nx, nz, head))

        ate = (nx, nz) == self.food_cell
        if ate:
            self.score += 1
            self.grow += 1
            self.interval = max(MIN_SPEED, self.interval - SPEED_STEP)
            self.update_score()
            self.spawn_food()

        if self.grow > 0:
            self.grow -= 1
        else:
            _, _, tail = self.snake.pop()
            destroy(tail)

        # gentle animation: bob the food
    def end_game(self, reason):
        self.game_over = True
        self.msg_text.text = f'GAME OVER - {reason}\nPress R to restart'

    def win_game(self):
        self.game_over = True
        self.msg_text.text = 'YOU WIN! Board is full.\nPress R to restart'

    def update(self):
        if held_keys['r']:
            self.reset_game()
            return

        if self.game_over:
            return

        # rotate food a little for style
        if hasattr(self, 'food'):
            self.food.rotation_y += 90 * time.dt

        self.handle_input()
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


if __name__ == '__main__':
    game = SnakeGame()
    game.run()
