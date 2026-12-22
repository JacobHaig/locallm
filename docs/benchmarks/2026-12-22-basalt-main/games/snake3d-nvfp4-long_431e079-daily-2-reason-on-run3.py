from ursina import *
import random

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.08
SPEEDUP_PER_FOOD = 0.006


def cell_pos(col, row):
    return Vec3(col - (GRID - 1) / 2, 0.5, row - (GRID - 1) / 2)


class Game:
    def __init__(self):
        # floor
        Entity(model='cube', scale=(GRID + 2, 0.5, GRID + 2),
               y=-0.25, color=color.from_hex('#1b5e20'))
        # border walls
        wall_color = color.gray
        borders = [
            (0,  GRID / 2 + 0.5, GRID + 2, 1),
            (0, -GRID / 2 - 0.5, GRID + 2, 1),
            ( GRID / 2 + 0.5, 0, 1, GRID + 2),
            (-GRID / 2 - 0.5, 0, 1, GRID + 2),
        ]
        for x, z, sx, sz in borders:
            Entity(model='cube', position=(x, 0.25, z),
                   scale=(sx, 1, sz), color=wall_color)

        self.hud = Text(text='', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                        scale=1.6, color=color.white, parent=camera.ui)
        self.center_text = Text(text='', position=(0, 0.05), origin='center',
                                scale=2.5, color=color.red, parent=camera.ui)
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []

        self.snake = [(10, 10), (9, 10), (8, 10)]  # head first
        self.dir = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.center_text.text = ''

        for i, (c, r) in enumerate(self.snake):
            self.add_segment(c, r, head=(i == 0))

        self.food = None
        self.food_entity = None
        self.spawn_food()
        self.update_hud()

    def add_segment(self, col, row, head=False):
        e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                   position=cell_pos(col, row),
                   color=color.lime if head else color.green)
        self.entities.append(e)
        return e

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(c, r) for c in range(GRID) for r in range(GRID)
                if (c, r) not in occupied]
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  position=cell_pos(*self.food),
                                  color=color.red)

    def update_hud(self):
        self.hud.text = f'Score: {self.score}'

    def set_direction(self, d):
        # ignore direct reversal of the currently moving direction
        if d[0] == -self.dir[0] and d[1] == -self.dir[1]:
            return
        self.pending_dir = d

    def current_interval(self):
        return max(MIN_INTERVAL, START_INTERVAL - self.score * SPEEDUP_PER_FOOD)

    def game_over_screen(self):
        self.game_over = True
        self.center_text.text = 'GAME OVER\nPress R to restart'

    def win(self):
        self.game_over = True
        self.center_text.text = 'YOU WIN!\nPress R to restart'

    def step(self):
        # apply buffered direction
        self.dir = self.pending_dir

        head_col, head_row = self.snake[0]
        new = (head_col + self.dir[0], head_row + self.dir[1])

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.game_over_screen()
            return

        ate = (new == self.food)

        # self collision (tail cell frees up if not eating)
        occupied = self.snake if ate else self.snake[:-1]
        if new in occupied:
            self.game_over_screen()
            return

        # move
        new_head_entity = self.add_segment(new[0], new[1], head=True)
        # recolor old head
        if len(self.entities) >= 2:
            self.entities[-2].color = color.green
        self.snake.insert(0, new)

        if ate:
            self.score += 1
            self.update_hud()
            self.spawn_food()
        else:
            destroyed = self.entities.pop()
            destroy(destroyed)
            self.snake.pop()

    def update(self):
        if self.game_over:
            return
        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
        self.timer += time.dt
        if self.timer >= self.current_interval():
            self.timer = 0.0
            self.step()


def main():
    global game
    app = Ursina(title='3D Snake', borderless=False)
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    camera.position = (0, 24, -22)
    camera.look_at(Vec3(0, 0, 0))

    game = Game()

    app.run()


DIRS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def input(key):
    if key == 'r':
        game.reset()
        return
    if not game.game_over and key in DIRS:
        game.set_direction(DIRS[key])


if __name__ == '__main__':
    main()
