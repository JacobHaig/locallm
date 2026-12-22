from ursina import *
import random

GRID = 20


def wpos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.snake_entities = []
        self.food = None
        self.reset()

    # ---------- board ----------
    def build_board(self):
        Entity(model='plane', scale=(GRID, GRID),
               color=color.rgb(24, 94, 48), double_sided=True)

        line_col = color.rgb(18, 70, 36)
        for i in range(GRID + 1):
            p = -GRID / 2 + i
            Entity(model='cube', scale=(0.03, 0.02, GRID), color=line_col,
                   position=(p, 0.02, 0))
            Entity(model='cube', scale=(GRID, 0.02, 0.03), color=line_col,
                   position=(0, 0.02, p))

        wall_col = color.rgb(90, 90, 90)
        walls = [((0, 0.5, GRID / 2 + 0.5), (GRID + 2, 1, 1)),
                 ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
                 ((GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID + 2)),
                 ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID + 2))]
        for pos, sc in walls:
            Entity(model='cube', position=pos, scale=sc, color=wall_col)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.44),
                               scale=2, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0.05),
                                   scale=2.5, color=color.red, visible=False)

    # ---------- game state ----------
    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.score = 0
        self.speed = 0.22
        self.timer = 0.0
        self.game_over = False
        self.direction = (0, 1)

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]

        for i, (x, z) in enumerate(self.snake):
            col = color.lime if i == 0 else color.rgb(20, 160, 60)
            e = Entity(model='cube', scale=0.9, color=col, position=wpos(x, z))
            self.snake_entities.append(e)

        self.score_text.text = 'Score: 0'
        self.game_over_text.visible = False
        self.spawn_food()

    def free_cells(self):
        occupied = set(self.snake)
        return [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            return
        x, z = random.choice(cells)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.8,
                               color=color.rgb(230, 50, 50), position=wpos(x, z))
        else:
            self.food.position = wpos(x, z)
        self.food_cell = (x, z)

    # ---------- input ----------
    def get_dir(self):
        if held_keys['w'] or held_keys['up arrow']:
            return (0, 1)
        if held_keys['s'] or held_keys['down arrow']:
            return (0, -1)
        if held_keys['a'] or held_keys['left arrow']:
            return (-1, 0)
        if held_keys['d'] or held_keys['right arrow']:
            return (1, 0)
        return None

    # ---------- logic ----------
    def game_over_trigger(self):
        self.game_over = True
        self.game_over_text.text = (f'GAME OVER\nScore: {self.score}\n'
                                    f'Press R to restart')
        self.game_over_text.visible = True

    def step(self):
        nd = self.get_dir()
        if nd is not None:
            if not (nd[0] == -self.direction[0] and nd[1] == -self.direction[1]):
                self.direction = nd

        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over_trigger()
            return

        eating = ((nx, nz) == self.food_cell)
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            self.game_over_trigger()
            return

        # move
        self.snake.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed = max(0.07, self.speed * 0.96)
            col = color.lime
            e = Entity(model='cube', scale=0.9, color=col, position=wpos(nx, nz))
            self.snake_entities.append(e)
            self.spawn_food()
        else:
            self.snake.pop()

        # update visuals
        for i, e in enumerate(self.snake_entities):
            e.position = wpos(*self.snake[i])
        self.snake_entities[0].color = color.lime
        if len(self.snake_entities) > 1:
            self.snake_entities[1].color = color.rgb(60, 200, 90)

    # ---------- update ----------
    def update(self):
        if self.food is not None:
            self.food.scale = 0.75 + 0.1 * abs(sin(time.time() * 5))

        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.timer += time.dt
        if self.timer >= self.speed:
            self.timer = 0.0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    background_color = color.rgb(12, 12, 30)

    camera.position = (0, 22, -18)
    camera.look_at(Vec3(0, 0, 0))

    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
