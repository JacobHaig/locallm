from ursina import *
import random

GRID = 20
CELL = 1.0  # world size per grid cell


def world_pos(cell):
    x, z = cell
    return Vec3((x - (GRID - 1) / 2) * CELL, 0.5, (z - (GRID - 1) / 2) * CELL)


class SnakeGame:
    def __init__(self):
        self.build_board()
        self.text = Text(text='', position=(0, 0.85), scale=1.4,
                         color=color.white, origin=(0, 0), background=True)
        self.reset_game()

    def build_board(self):
        # floor
        Entity(model='cube', scale=(GRID, 1, GRID), position=(0, -0.5, 0),
               color=color.from_hex('#2e5d34'), texture='white_cube')
        # checker-ish border
        w = GRID / 2 + 0.5
        wall_color = color.from_hex('#8b5a2b')
        Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.2, -w), color=wall_color)
        Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.2, w), color=wall_color)
        Entity(model='cube', scale=(1, 1.4, GRID), position=(-w, 0.2, 0), color=wall_color)
        Entity(model='cube', scale=(1, 1.4, GRID), position=(w, 0.2, 0), color=wall_color)

        camera.position = (0, 24, -20)
        camera.rotation = (52, 0, 0)

    def reset_game(self):
        for seg in self.snake if hasattr(self, 'snake') else []:
            destroy(seg)
        if hasattr(self, 'food') and self.food:
            destroy(self.food)

        self.score = 0
        self.direction = Vec3(1, 0, 0)
        self.pending_dir = self.direction
        self.delay = 0.25
        self.timer = 0.0
        self.game_over = False
        self.started = False

        cx, cz = GRID // 2, GRID // 2
        self.path = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.snake = []
        for i, cell in enumerate(self.path):
            col = color.lime if i == 0 else color.green
            e = Entity(model='cube', scale=0.95, position=world_pos(cell), color=col)
            self.snake.append(e)

        self.spawn_food()
        self.update_text()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.path]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food = Entity(model='cube', scale=0.8, position=world_pos(cell),
                           color=color.red)
        animate(self.food, 'rotation_y', 360, duration=2, repeat=-1)
        animate(self.food, 'y', 0.8, duration=0.5, direction=['up', 'down'], repeat=-1)

    def update_text(self):
        if self.game_over:
            self.text.text = f'SCORE: {self.score}   GAME OVER - press R to restart'
        else:
            self.text.text = f'SCORE: {self.score}'

    def end_game(self):
        self.game_over = True
        self.update_text()

    def set_direction(self, d):
        if d == -self.direction and not self.game_over:
            return
        self.pending_dir = d

    def on_key(self, key):
        if key in ('up', 'w'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('down', 's'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('left', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right', 'd'):
            self.set_direction(Vec3(1, 0, 0))
        if key == 'r':
            self.reset_game()
        if key == 'space':
            self.started = True

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.path[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)
        new_head = (nx, nz)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game()
            return

        eating = (new_head == self.food_cell)
        body_to_check = self.path if eating else self.path[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        # move forward
        self.path.insert(0, new_head)
        head = Entity(model='cube', scale=0.95, position=world_pos(new_head), color=color.lime)
        self.snake.insert(0, head)

        if eating:
            self.score += 1
            self.delay = max(0.06, 0.25 - self.score * 0.007)
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.update_text()
        else:
            self.path.pop()
            tail = self.snake.pop()
            destroy(tail)

    def update(self):
        if self.game_over:
            return
        if not self.started:
            self.text.text = 'SCORE: 0   press any arrow / WASD to start'
            return
        self.started = True
        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    sky.color = color.from_hex('#101820')
    AmbientLight(color=color.gray, intensity=0.5)
    DirectionalLight(y=20, shadows=True)

    game = SnakeGame()

    def input(key):
        game.on_key(key)

    app.run()


if __name__ == '__main__':
    main()
