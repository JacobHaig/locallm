from ursina import *
import random

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07


class Snake3D(App):
    def __init__(self):
        super().__init__()
        self.snake_entities = []
        self.food = None
        self.dead = False
        self._build_world()
        self.reset_game()

    def _build_world(self):
        window.title = '3D Snake'
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # floor
        Entity(model='cube', scale=(GRID, 0.2, GRID),
               position=(0, -0.1, 0), color=Color(45, 75, 45))

        # subtle grid lines
        for i in range(1, GRID):
            v = i - GRID / 2
            Entity(model='cube', scale=(0.03, 0.01, GRID), position=(v, 0.01, 0), color=Color(70, 110, 70))
            Entity(model='cube', scale=(GRID, 0.01, 0.03), position=(0, 0.01, v), color=Color(70, 110, 70))

        # walls
        t = 0.6
        wall_color = Color(90, 95, 130)
        Entity(model='cube', scale=(t, 1, GRID + 2 * t), position=(-(GRID / 2 + t / 2), 0.5, 0), color=wall_color)
        Entity(model='cube', scale=(t, 1, GRID + 2 * t), position=((GRID / 2 + t / 2), 0.5, 0), color=wall_color)
        Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5, -(GRID / 2 + t / 2)), color=wall_color)
        Entity(model='cube', scale=(GRID + 2 * t, 1, t), position=(0, 0.5, (GRID / 2 + t / 2)), color=wall_color)

        # UI
        self.score_text = Text('', position=(-0.85, 0.45), scale=1.6, color=color.white)
        self.overlay = Text('', origin=(0, 0), anchor_center=True,
                            scale=2.5, color=color.red, enabled=False)

        # camera looking down at an angle
        camera.position = (0, 26, -22)
        camera.look_at(Vec3(0, 0, 0))

    def cell_pos(self, cell):
        x, z = cell
        return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

        self.snake = [(GRID // 2, GRID // 2),
                      (GRID // 2 - 1, GRID // 2),
                      (GRID // 2 - 2, GRID // 2)]
        self.direction = (1, 0)
        self.score = 0
        self.move_interval = START_INTERVAL
        self.move_timer = 0
        self.dead = False

        for i, cell in enumerate(self.snake):
            c = color.lime if i == 0 else Color(60, 160, 60)
            e = Entity(model='cube', scale=0.9, position=self.cell_pos(cell), color=c)
            self.snake_entities.append(e)

        self.spawn_food()
        self.overlay.enabled = False
        self.update_ui()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=self.cell_pos(self.food_cell), color=color.red)

    def try_turn(self, new_dir):
        dx, dz = new_dir
        if (dx, dz) == (-self.direction[0], -self.direction[1]):
            return  # ignore reversing into itself
        self.direction = (dx, dz)

    def update_ui(self):
        self.score_text.text = f'Score: {self.score}'

    def game_over(self):
        self.dead = True
        self.overlay.text = 'GAME OVER  -  press R to restart'
        self.overlay.enabled = True

    def step(self):
        # steering
        if held_keys['up arrow'] or held_keys['w']:
            self.try_turn((0, -1))
        if held_keys['down arrow'] or held_keys['s']:
            self.try_turn((0, 1))
        if held_keys['left arrow'] or held_keys['a']:
            self.try_turn((-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            self.try_turn((1, 0))

        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        eats = (nx, nz) == self.food_cell
        body = self.snake if eats else self.snake[:-1]

        # self collision
        if (nx, nz) in body:
            self.game_over()
            return

        # move forward
        head = Entity(model='cube', scale=0.9,
                      position=self.cell_pos((nx, nz)), color=color.lime)
        self.snake_entities.append(head)
        self.snake.insert(0, (nx, nz))

        if eats:
            self.score += 1
            self.move_interval = max(MIN_INTERVAL, START_INTERVAL - self.score * 0.006)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.snake_entities.pop())

        self.update_ui()

    def update(self):
        if held_keys['r']:
            self.reset_game()
            return
        if self.dead:
            return

        if self.food is not None:
            self.food.rotation_y += time.dt * 120

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()


if __name__ == '__main__':
    game = Snake3D()
    game.run()
