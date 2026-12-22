from ursina import *
import random

GRID = 20
HALF = GRID / 2.0


def to_world(x, z):
    return Vec3(x - HALF + 0.5, 0.45, z - HALF + 0.5)


class SnakeGame(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.build_board()
        self.start_game()

    # ---------- board ----------
    def build_board(self):
        camera.position = (0, 20, 17)
        camera.look_at(Vec3(0, 0, 0))

        Entity('cube', color=color.rgb(20, 40, 20), scale=(GRID + 4, 1, GRID + 4), y=-0.5)

        for i in range(GRID):
            for j in range(GRID):
                shade = 90 if (i + j) % 2 == 0 else 70
                Entity('cube', parent=self,
                       position=(i - HALF + 0.5, 0.01, j - HALF + 0.5),
                       scale=(1, 0.02, 1),
                       color=color.rgb(30, shade, 30))

        wall_color = color.rgb(120, 90, 60)
        Entity('cube', color=wall_color, position=(0, 0.5,  HALF + 0.5), scale=(GRID + 2, 1.4, 1))
        Entity('cube', color=wall_color, position=(0, 0.5, -HALF - 0.5), scale=(GRID + 2, 1.4, 1))
        Entity('cube', color=wall_color, position=( HALF + 0.5, 0.5, 0), scale=(1, 1.4, GRID + 2))
        Entity('cube', color=wall_color, position=(-HALF - 0.5, 0.5, 0), scale=(1, 1.4, GRID + 2))

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.6,
                               color=color.white, parent=camera.ui)
        self.game_over_text = Text(text='', position=(0, 0), scale=2.2, origin=(0, 0),
                                   color=color.red, parent=camera.ui, enabled=False)

    # ---------- game state ----------
    def start_game(self):
        self.body_entities = []
        self.positions = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.interval = 0.22
        self.timer = 0.0
        self.game_over = False

        for idx, p in enumerate(self.positions):
            e = Entity('cube', position=to_world(*p), scale=(0.9, 0.9, 0.9),
                       color=color.lime if idx == 0 else color.green)
            self.body_entities.append(e)

        self.food = Entity('cube', scale=(0.9, 0.9, 0.9), color=color.red)
        self.spawn_food()
        self.update_hud()
        self.game_over_text.enabled = False

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.positions]
        self.food_pos = random.choice(free)
        self.food.position = to_world(*self.food_pos)

    def update_hud(self):
        self.score_text.text = f'Score: {self.score}'

    # ---------- input ----------
    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.restart()
            return

        dirs = {
            'w': (0, -1), 'arrow up': (0, -1),
            's': (0, 1),  'arrow down': (0, 1),
            'a': (-1, 0), 'arrow left': (-1, 0),
            'd': (1, 0),  'arrow right': (1, 0),
        }
        if key in dirs:
            nd = dirs[key]
            if nd != (-self.direction[0], -self.direction[1]):
                self.pending_dir = nd

    def restart(self):
        for e in self.body_entities:
            destroy(e)
        self.start_game()

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        self.game_over_text.enabled = True

    # ---------- main loop ----------
    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.restart()
            return

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.positions[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]
        eating = (nx, nz) == self.food_pos

        body_to_check = self.positions if eating else self.positions[:-1]
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in body_to_check:
            self.end_game()
            return

        old = list(self.positions)

        self.positions.insert(0, (nx, nz))
        if eating:
            self.positions.append(old[-1])  # tail stays, snake grows
            new_e = Entity('cube', position=to_world(*old[-1]), scale=(0.9, 0.9, 0.9),
                           color=color.green)
            self.body_entities.append(new_e)

        for i in range(1, len(old)):
            self.body_entities[i].position = to_world(*old[i - 1])
        self.body_entities[0].position = to_world(nx, nz)

        if not eating:
            self.positions.pop()
            destroy(self.body_entities.pop())

        if eating:
            self.score += 1
            self.interval = max(0.06, 0.22 - self.score * 0.006)
            self.spawn_food()
            self.update_hud()


def main():
    app = SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
