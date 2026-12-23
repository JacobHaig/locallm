from ursina import *
import random
import math

GRID = 20


def cell_pos(x, z):
    """Convert grid cell (x, z) to world position."""
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = None
        self.food = None
        self.build_board()
        self.restart()

    def build_board(self):
        Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray)
        for i in range(1, GRID):
            Entity(model='quad', scale=(GRID, 0.03), rotation=(90, 0, 0),
                   position=(0, 0.02, i - GRID / 2), color=color.gray.scale(0.4))
            Entity(model='quad', scale=(0.03, GRID), rotation=(90, 0, 0),
                   position=(i - GRID / 2, 0.02, 0), color=color.gray.scale(0.4))
        for pos, scale in [((0, 0.5, -GRID / 2 - 0.25), (GRID + 1, 1, 0.5)),
                           ((0, 0.5,  GRID / 2 + 0.25), (GRID + 1, 1, 0.5)),
                           ((-GRID / 2 - 0.25, 0.5, 0), (0.5, 1, GRID + 1)),
                           (( GRID / 2 + 0.25, 0.5, 0), (0.5, 1, GRID + 1))]:
            Entity(model='cube', position=pos, scale=scale, color=color.maroon)
        self.score_text = Text(parent=camera, text='', position=(-0.85, 0.45), scale=1.5)
        self.message = Text(parent=camera, text='', origin=(0.5, 0.5), position=(0.5, 0.5),
                            scale=2, color=color.yellow)

    def restart(self):
        if self.snake:
            for e in self.snake:
                destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = []
        self.cells = []
        start = GRID // 2
        for i in range(3):
            c = (start - i, start)
            self.cells.append(c)
            seg = Entity(model='cube', position=cell_pos(*c), scale=0.9,
                         color=color.green if i == 0 else color.green.scale(0.7))
            self.snake.append(seg)
        self.direction = Vec3(1, 0, 0)
        self.want_dir = self.direction
        self.dead = False
        self.score = 0
        self.move_interval = 0.25
        self.move_timer = 0
        self.message.text = ''
        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        if self.food:
            destroy(self.food)
            self.food = None
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.cells]
        if not free:
            self.game_over(won=True)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=cell_pos(*self.food_cell),
                           scale=0.8, color=color.red)

    def game_over(self, won=False):
        self.dead = True
        self.message.text = ('YOU WIN!  ' if won else 'GAME OVER  ') + '-  press R to restart'

    def update(self):
        if held_keys['r'] and self.dead:
            self.restart()
            return
        if self.dead:
            return

        # animate food
        if self.food:
            self.food.scale = 0.8 + 0.15 * math.sin(time.time() * 6)
            self.food.rotation_y += time.dt * 90

        # steering
        new_dir = None
        if held_keys['up arrow'] or held_keys['w']:
            new_dir = Vec3(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            new_dir = Vec3(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            new_dir = Vec3(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            new_dir = Vec3(1, 0)
        if new_dir and new_dir + self.direction != Vec3(0, 0, 0):
            self.want_dir = new_dir

        # step-by-step movement, speed increases with score
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.want_dir
        hx, hz = self.cells[0]
        nx, nz = hx + self.direction.x, hz + self.direction.z

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        eating = (nx, nz) == self.food_cell
        # when not eating the tail cell moves away, so it is safe
        body = self.cells if eating else self.cells[:-1]
        if (nx, nz) in body:
            self.game_over()
            return

        if eating:
            self.score += 1
            self.move_interval = max(0.08, self.move_interval - 0.008)
            self.cells.insert(0, (nx, nz))
            self.snake.insert(0, Entity(model='cube', position=cell_pos(nx, nz),
                                        scale=0.9, color=color.green))
            self.snake[1].color = color.green.scale(0.7)
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.snake.pop())
            self.cells.insert(0, (nx, nz))
            self.snake[0].position = cell_pos(nx, nz)


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False
    camera.position = (0, 26, -20)
    camera.look_at(Vec3(0, 0, 0))
    Game()
    app.run()


main()
