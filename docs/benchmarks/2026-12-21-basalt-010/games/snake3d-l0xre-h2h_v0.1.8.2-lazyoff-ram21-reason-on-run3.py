from ursina import *
import random

GRID = 20
START_INTERVAL = 0.22
MIN_INTERVAL = 0.07
SPEED_STEP = 0.004

app = Ursina(title='3D Snake', borderless=False, fullscreen=False)
window.color = color.rgb(25, 25, 35)

camera.position = (0, 17, -15)
camera.rotation = (48, 0, 0)

ground = Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
                color=color.rgb(60, 90, 60), double_sided=True)

# grid lines for readability
line_color = color.rgb(75, 110, 75)
for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='plane', scale=(GRID, 1, 0.03), position=(0, 0.01, p), color=line_color)
    Entity(model='plane', scale=(0.03, 1, GRID), position=(p, 0.01, 0), color=line_color)

# walls
wall_mat = color.rgb(120, 120, 140)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6,  GRID / 2 + 0.25), color=wall_mat, collider=None)
Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, -GRID / 2 - 0.25), color=wall_mat, collider=None)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=( GRID / 2 + 0.25, 0.6, 0), color=wall_mat, collider=None)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-GRID / 2 - 0.25, 0.6, 0), color=wall_mat, collider=None)


def cell_pos(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.6, color=color.white)
        self.hint_text = Text(text='Arrows / WASD to steer   |   R to restart',
                              position=(-0.85, -0.45), scale=1.1, color=color.rgba(255, 255, 255, 180))
        self.over_text = Text(text='', position=(0, 0), scale=2.4, color=color.red,
                              origin=(0, 0), enabled=False)
        self.food = Entity(model='cube', scale=0.8, color=color.red, texture='white_cube')
        self.segment_entities = []
        self.reset()

    def reset(self):
        # clear old segments
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []

        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.interval = START_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.over_text.enabled = False

        for (x, z) in self.snake:
            seg = Entity(model='cube', scale=0.9, texture='white_cube',
                         position=cell_pos(x, z),
                         color=color.lerp(color.green, color.dark_green,
                                          self.segment_entities.__len__() / 10.0))
            self.segment_entities.append(seg)
        self.segment_entities[0].color = color.light_green

        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_pos(*self.food_pos)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self, msg='GAME OVER'):
        self.game_over = True
        self.over_text.text = f'{msg}\nScore: {self.score}\n\nPress R to restart'
        self.over_text.enabled = True
        for e in self.segment_entities:
            e.color = color.rgb(200, 60, 60)

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]
        new_head = (nx, nz)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        eating = (new_head == self.food_pos)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game()
            return

        self.snake.insert(0, new_head)
        if eating:
            seg = Entity(model='cube', scale=0.9, texture='white_cube',
                         position=cell_pos(*self.snake[-1]), color=color.green)
            self.segment_entities.append(seg)
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEED_STEP)
            self.update_score()
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segment_entities.pop())

        # move visuals
        for i, e in enumerate(self.segment_entities):
            e.position = cell_pos(*self.snake[i])
        self.segment_entities[0].color = color.light_green
        for i in range(1, len(self.segment_entities)):
            t = i / max(1, len(self.segment_entities) - 1)
            self.segment_entities[i].color = color.lerp(color.green, color.dark_green, t)

    def update(self):
        if not self.game_over:
            self.timer += time.dt
            if self.timer >= self.interval:
                self.timer = 0.0
                self.step()
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + sin(time.time() * 4) * 0.12


game = Game()

DIR_KEYS = {
    'up arrow': (0, 1), 'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def on_key_press(key, mod):
    if key == 'r':
        game.reset()
        return
    if key in DIR_KEYS and not game.game_over:
        d = DIR_KEYS[key]
        # disallow direct reversal
        if (d[0] + game.direction[0], d[1] + game.direction[1]) != (0, 0):
            game.next_direction = d


app.run()
