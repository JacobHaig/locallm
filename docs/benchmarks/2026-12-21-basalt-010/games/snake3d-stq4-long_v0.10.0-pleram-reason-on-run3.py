from ursina import *
import random

GRID = 20
HALF = (GRID - 1) / 2


def wpos(gx, gz, y=0.5):
    return Vec3(gx - HALF, y, gz - HALF)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

scene.clear_color = color.rgb(15, 15, 25)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(rotation=(50, -30, 0))

# floor
Entity(model='cube', scale=(GRID + 1, 0.4, GRID + 1), y=-0.2,
       color=color.rgb(35, 75, 35))

# walls
wall = color.rgb(90, 90, 105)
edge = HALF + 0.75
Entity(model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.3, edge), color=wall)
Entity(model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.3, -edge), color=wall)
Entity(model='cube', scale=(0.5, 1, GRID + 2), position=(edge, 0.3, 0), color=wall)
Entity(model='cube', scale=(0.5, 1, GRID + 2), position=(-edge, 0.3, 0), color=wall)


class Game(Entity):
    def __init__(self):
        super().__init__(update=self.update)
        self.segments = []
        self.food = None
        self.food_pos = None
        self.over_text = None
        self.score_text = None
        self.reset()

    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments = []
        if self.food:
            destroy(self.food)
        if self.score_text:
            destroy(self.score_text)
        if self.over_text:
            destroy(self.over_text)

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.delay = 0.22
        self.move_timer = 0.0

        for i, cell in enumerate(self.snake):
            col = color.lime if i == 0 else color.green
            self.segments.append(Entity(model='cube', scale=0.92, color=col,
                                        position=wpos(*cell)))

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.42),
                               scale=2, color=color.white)
        Text(text='WASD / Arrow keys to move', position=(-0.85, -0.45),
             scale=1.5, color=color.gray)

        self.over_text = Text(text='', position=(0, 0), scale=1.8,
                              color=color.red)
        self.over_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=wpos(*self.food_pos))

    def end_game(self, msg):
        self.game_over = True
        for s in self.segments:
            s.color = color.rgb(200, 60, 60)
        self.over_text.text = f'{msg}  -  Final Score: {self.score}  -  Press R to restart'
        self.over_text.enabled = True

    def step(self):
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID or (nx, nz) in self.snake:
            self.end_game('GAME OVER')
            return

        self.snake.insert(0, (nx, nz))

        if (nx, nz) == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.delay = max(0.07, self.delay - 0.008)
            if self.food:
                destroy(self.food)
            self.food = None
            self.food_pos = None
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.segments) < len(self.snake):
            tail = self.snake[-1]
            self.segments.append(Entity(model='cube', scale=0.92,
                                        color=color.green,
                                        position=wpos(*tail)))
        while len(self.segments) > len(self.snake):
            destroy(self.segments.pop())

        for i, seg in enumerate(self.segments):
            seg.position = wpos(*self.snake[i])

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + math.sin(time.time() * 5) * 0.15

        if self.game_over:
            return

        nd = None
        if held_keys['w'] or held_keys['up arrow']:
            nd = (0, 1)
        elif held_keys['s'] or held_keys['down arrow']:
            nd = (0, -1)
        elif held_keys['a'] or held_keys['left arrow']:
            nd = (-1, 0)
        elif held_keys['d'] or held_keys['right arrow']:
            nd = (1, 0)

        if nd and nd[0] * self.direction[0] + nd[1] * self.direction[1] != -1:
            self.direction = nd

        self.move_timer += time.dt
        if self.move_timer >= self.delay:
            self.move_timer = 0.0
            self.step()


def input(key):
    if key == 'r':
        game.reset()


game = Game()

app.run()
