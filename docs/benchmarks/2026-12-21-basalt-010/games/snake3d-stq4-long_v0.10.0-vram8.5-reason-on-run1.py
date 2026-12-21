from ursina import *
import random

GRID = 20


def world_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.snake_ents = []
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.timer = 0.0
        self.delay = 0.22
        self.score = 0
        self.game_over = False
        self.food = Entity(model='cube', color=color.red, scale=0.8,
                           texture='white_cube')
        self.reset()

    def reset(self):
        for e in self.snake_ents:
            destroy(e)
        self.snake_ents = []
        mid = GRID // 2
        self.snake = [(mid, mid - 1), (mid, mid - 2), (mid, mid - 3)]
        for cell in self.snake:
            e = Entity(model='cube', scale=0.95, color=color.green,
                       texture='white_cube')
            e.position = world_pos(cell)
            self.snake_ents.append(e)
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.timer = 0.0
        self.delay = 0.22
        self.score = 0
        self.game_over = False
        message_text.text = ''
        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food.position = world_pos(random.choice(free))
        self.food.enabled = True

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def end_game(self, msg):
        self.game_over = True
        message_text.text = msg + '\nPress R to restart'
        for e in self.snake_ents:
            e.color = color.orange

    def step(self):
        self.direction = self.pending
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.end_game('GAME OVER: hit the wall!')
            return

        eats = (nx, ny) == self.snake[0] and False
        eats = False
        if self.food.enabled and world_pos(self.snake[0]) != self.food.position:
            pass
        # check food at new head position
        fc = (int(self.food.position.x + GRID / 2 - 0.5),
              int(self.food.position.z + GRID / 2 - 0.5))
        eats = (nx, ny) == fc

        body = self.snake if eats else self.snake[:-1]
        if (nx, ny) in body:
            self.end_game('GAME OVER: hit yourself!')
            return

        self.snake.insert(0, (nx, ny))
        if eats:
            self.score += 1
            self.update_score()
            self.delay = max(0.07, 0.22 - self.score * 0.005)
            self.snake_ents.append(
                Entity(model='cube', scale=0.95, color=color.green,
                       texture='white_cube'))
            self.spawn_food()
        else:
            self.snake.pop()

        # move head entity to look different
        self.snake_ents[0].color = color.light_green
        if len(self.snake_ents) > 1:
            self.snake_ents[-1].color = color.dark_green
        for i, cell in enumerate(self.snake):
            self.snake_ents[i].position = world_pos(cell)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        if held_keys['escape']:
            application.quit()

        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = (1, 0)
        if d and not (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
            self.pending = d

        # animate food
        self.food.y = 0.5 + sin(time.time() * 5) * 0.15
        self.food.rotation_y += time.dt * 120

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0
            self.step()


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
editor_camera.enabled = False

# board
board = Entity(model='plane', scale=(GRID, 1, GRID), rotation_x=90,
               color=color.color(120, 40, 0.5), texture='white_cube')

# walls
wall_color = color.gray
t = 0.5
h = 0.75
for pos, scl in [((0, h / 2, GRID / 2 + t / 2), (GRID + 2 * t, h, t)),
                 ((0, h / 2, -GRID / 2 - t / 2), (GRID + 2 * t, h, t)),
                 ((GRID / 2 + t / 2, h / 2, 0), (t, h, GRID + 2 * t)),
                 ((-GRID / 2 - t / 2, h / 2, 0), (t, h, GRID + 2 * t))]:
    Entity(model='cube', position=pos, scale=scl, color=wall_color,
           texture='white_cube')

# camera looking down at an angle
camera.position = (0, 17, -13)
camera.rotation_x = 52

# UI
score_text = Text('', position=(-0.87, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
hint_text = Text('Arrows / WASD to steer', position=(-0.87, -0.45),
                 origin=(-0.5, -0.5), scale=1.2, color=color.light_gray)
message_text = Text('', position=(0, 0), origin=(0, 0), scale=2.5,
                    color=color.red, parent=camera.ui)

game = Game()

app.run()
