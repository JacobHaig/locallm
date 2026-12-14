from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

GRID = 20
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_STEP = 0.006


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = Vec2(1, 0)
        self.pending_dir = None
        self.food = None
        self.score = 0
        self.game_over = False
        self.move_interval = SPEED_START
        self.timer = 0.0
        self.build_board()
        self.reset()

    def cell_to_world(self, x, y):
        return Vec3(x - (GRID - 1) / 2, 0.5, y - (GRID - 1) / 2)

    def build_board(self):
        floor = Entity(
            model='plane', scale=GRID, color=color.hex(0x2e5d34),
            texture='white_cube', texture_scale=(GRID, GRID),
            shader=lit_with_shadows_shader, double_sided=True
        )
        # border walls
        half = GRID / 2 + 0.25
        for pos, scale in [((0, 0.5, half), (GRID + 1, 1, 0.5)),
                           ((0, 0.5, -half), (GRID + 1, 1, 0.5)),
                           ((half, 0.5, 0), (0.5, 1, GRID + 1)),
                           ((-half, 0.5, 0), (0.5, 1, GRID + 1))]:
            Entity(model='cube', position=pos, scale=scale,
                   color=color.hex(0x8b5a2b), shader=lit_with_shadows_shader)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.4, color=color.white)
        self.gameover_text = Text(text='', position=(0, 0.05), origin=(0, 0),
                                  scale=2, color=color.red, enabled=False)
        self.hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                              position=(-0.85, -0.45), scale=1,
                              color=color.color(0, 0, 0.9))

        Entity(model='cube', scale=0.9, color=color.red,
               shader=lit_with_shadows_shader, name='food_visual', enabled=False)
        self.food_visual = scene['food_visual']

        cam = EditorCamera(
            position=Vec3(0, 22, -18), rotation=Vec3(0, 0, 0),
            rotation_y=0
        )
        cam.look_at(Vec3(0, 0, 0))
        DirectionalLight(position=Vec3(10, 20, -10), shadows=True)

    def reset(self):
        for e in self.snake:
            destroy(e)
        self.snake = []
        cx, cy = GRID // 2, GRID // 2
        for i in range(3):
            self.add_segment((cx - i, cy), is_head=False)
        self.snake[0].color = color.green
        self.direction = Vec2(1, 0)
        self.pending_dir = None
        self.score = 0
        self.game_over = False
        self.move_interval = SPEED_START
        self.timer = 0.0
        self.score_text.text = 'Score: 0'
        self.gameover_text.enabled = False
        self.spawn_food()

    def add_segment(self, cell, is_head=False):
        e = Entity(model='cube', scale=0.95,
                   position=self.cell_to_world(*cell),
                   color=color.green if is_head else color.hex(0x1e8f3a),
                   shader=lit_with_shadows_shader)
        self.snake.append(e)
        return e

    def occupied(self):
        return set((int(round(e.position.x + (GRID - 1) / 2)),
                    int(round(e.position.z + (GRID - 1) / 2))) for e in self.snake)

    def spawn_food(self):
        taken = self.occupied()
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in taken]
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        self.food_visual.position = self.cell_to_world(*self.food)
        self.food_visual.enabled = True

    def set_direction(self, d):
        # ignore direct reversal
        if d.x == -self.direction.x and d.y == -self.direction.y:
            return
        self.pending_dir = d

    def win(self):
        self.game_over = True
        self.gameover_text.text = 'YOU WIN! Press R to restart'
        self.gameover_text.enabled = True

    def die(self):
        self.game_over = True
        self.gameover_text.text = 'GAME OVER - Press R to restart'
        self.gameover_text.enabled = True

    def step(self):
        if self.pending_dir is not None:
            self.direction = self.pending_dir
            self.pending_dir = None

        head = self.snake[0]
        hx = int(round(head.position.x + (GRID - 1) / 2))
        hy = int(round(head.position.z + (GRID - 1) / 2))
        nx, ny = hx + int(self.direction.x), hy + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.die()
            return

        body_cells = [(int(round(e.position.x + (GRID - 1) / 2)),
                       int(round(e.position.z + (GRID - 1) / 2)))
                      for e in self.snake]
        eats = (nx == self.food[0] and ny == self.food[1])
        check = body_cells if eats else body_cells[:-1]
        if (nx, ny) in check:
            self.die()
            return

        # move: insert new head, update others
        new_head = self.add_segment((nx, ny), is_head=True)
        for e in self.snake[1:]:
            e.color = color.hex(0x1e8f3a)
        head.color = color.hex(0x146b2a)

        if eats:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.move_interval = max(SPEED_MIN,
                                     self.move_interval - SPEED_STEP)
            self.spawn_food()
        else:
            tail = self.snake[-1]
            self.snake.pop()
            destroy(tail)


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    game = SnakeGame()

    def input(key):
        if game.game_over:
            if key == 'r':
                game.reset()
            return
        if key in ('up arrow', 'w'):
            game.set_direction(Vec2(0, 1))
        elif key in ('down arrow', 's'):
            game.set_direction(Vec2(0, -1))
        elif key in ('left arrow', 'a'):
            game.set_direction(Vec2(-1, 0))
        elif key in ('right arrow', 'd'):
            game.set_direction(Vec2(1, 0))

    def update():
        if game.game_over:
            return
        game.timer += time.dt
        while game.timer >= game.move_interval and not game.game_over:
            game.timer -= game.move_interval
            game.step()

    app.run()


if __name__ == '__main__':
    main()
