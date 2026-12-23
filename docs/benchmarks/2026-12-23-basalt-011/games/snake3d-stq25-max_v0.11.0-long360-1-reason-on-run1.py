from ursina import *
import random

GRID = 20          # 20x20 board
CELL = 1.0         # world units per cell


def grid_to_world(x, z):
    return Vec3((x - (GRID - 1) / 2) * CELL, 0, (z - (GRID - 1) / 2) * CELL)


class SnakeGame:
    def __init__(self):
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white, camera=camera.ui)
        self.game_over_text = Text(text='GAME OVER\nPress R to restart',
                                   origin=(0, 0), scale=2.2,
                                   color=color.red, camera=camera.ui)
        self.game_over_text.enabled = False
        self.body_entities = []
        self.food_entity = None
        self.reset()

    # ---------- board ----------
    def build_board(self):
        Entity(model='plane', scale=GRID, position=(0, -0.5, 0),
               color=color.dark_gray)
        # grid lines
        for i in range(GRID + 1):
            p = (i - GRID / 2) * CELL
            Entity(model='cube', scale=(0.04, 0.02, GRID),
                   position=(p, -0.48, 0), color=color.gray)
            Entity(model='cube', scale=(GRID, 0.02, 0.04),
                   position=(0, -0.48, p), color=color.gray)
        # border walls
        wall_color = color.gray
        Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.2),
               position=(0, -0.2, -GRID / 2 - 0.1), color=wall_color)
        Entity(model='cube', scale=(GRID + 0.4, 0.6, 0.2),
               position=(0, -0.2, GRID / 2 + 0.1), color=wall_color)
        Entity(model='cube', scale=(0.2, 0.6, GRID + 0.4),
               position=(-GRID / 2 - 0.1, -0.2, 0), color=wall_color)
        Entity(model='cube', scale=(0.2, 0.6, GRID + 0.4),
               position=(GRID / 2 + 0.1, -0.2, 0), color=wall_color)

    # ---------- game state ----------
    def reset(self):
        for e in self.body_entities:
            destroy(e)
        self.body_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.direction = Vec3(1, 0, 0)
        self.pending = None
        self.score = 0
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False
        self.score_text.text = 'Score: 0'

        for i, (x, z) in enumerate(self.snake):
            e = self.make_segment(i)
            e.position = grid_to_world(x, z)
            self.body_entities.append(e)

        self.spawn_food()

    def make_segment(self, index):
        if index == 0:
            return Entity(model='cube', scale=0.9, color=color.green)
        shade = 0.35 + 0.15 * (0.5 + 0.5 * ((-1) ** index))
        return Entity(model='cube', scale=0.85,
                      color=color.Color(20, int(180 * shade), 40))

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:  # board full - player wins, treat as reset
            self.reset()
            return
        pos = random.choice(free)
        self.food = pos
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=0.8,
                                  color=color.red,
                                  position=grid_to_world(*pos) + Vec3(0, 0.1, 0))

    # ---------- input ----------
    def handle_key(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return
        dirs = {
            'w': Vec3(0, 0, 1), 'up arrow': Vec3(0, 0, 1),
            's': Vec3(0, 0, -1), 'down arrow': Vec3(0, 0, -1),
            'a': Vec3(-1, 0, 0), 'left arrow': Vec3(-1, 0, 0),
            'd': Vec3(1, 0, 0), 'right arrow': Vec3(1, 0, 0),
        }
        if key in dirs:
            new_dir = dirs[key]
            # block reversing straight into the neck
            if new_dir != -self.direction:
                self.pending = new_dir

    # ---------- main loop ----------
    def update(self):
        if self.food_entity:
            self.food_entity.rotation_y += 120 * time.dt
            self.food_entity.y = 0.35 + 0.15 * sin(time.time() * 4)

        if self.game_over:
            return

        self.timer += time.dt
        delay = max(0.06, 0.24 - self.score * 0.005)  # speed increases
        if self.timer >= delay:
            self.timer = 0
            self.step()

    def step(self):
        if self.pending is not None:
            self.direction = self.pending
            self.pending = None

        hx, hz = self.snake[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over = True
            self.game_over_text.enabled = True
            return

        eating = (nx, nz) == self.food
        # self collision (tail cell frees up unless we're growing)
        body_to_check = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body_to_check:
            self.game_over = True
            self.game_over_text.enabled = True
            return

        self.snake.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            new_seg = self.make_segment(len(self.snake))
            self.body_entities.append(new_seg)
            self.spawn_food()
        else:
            self.snake.pop()

        for e, (x, z) in zip(self.body_entities, self.snake):
            e.position = grid_to_world(x, z)


def main():
    app = Ursina()
    window.title = '3D Snake'

    camera.position = (0, 19, -16)
    camera.rotation = (50, 0, 0)

    game = SnakeGame()

    def input(key):
        game.handle_key(key)

    def update():
        game.update()

    app.run()


if __name__ == '__main__':
    main()
