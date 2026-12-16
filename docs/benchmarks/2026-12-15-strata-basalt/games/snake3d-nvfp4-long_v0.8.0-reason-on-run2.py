import random
from ursina import *

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.borderless = False

camera.position = (0, 20, -17)
camera.rotation = (-58, 0, 0)

# Board
Entity(model='cube', scale=(GRID, 0.4, GRID), y=-0.2,
       color=color.rgb(25, 80, 35), texture='white_cube')

# Walls
wall_color = color.rgb(90, 70, 50)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.5, z=-GRID / 2 - 0.25, color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.5, z=GRID / 2 + 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.5, x=-GRID / 2 - 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.5, x=GRID / 2 + 0.25, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.gold)
game_over_text = Text(text='', position=(0, 0.05), origin=(0.5, 0.5),
                      scale=3, color=color.red)


def cell_to_world(cx, cz):
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.entities = []
        self.food = None
        self.food_entity = None
        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.game_over = False
        self.reset()

    def clear(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        self.snake = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def reset(self):
        self.clear()
        start = GRID // 2
        for i in range(3):
            self.add_segment((start - i, start))
        self.direction = Vec3(1, 0, 0)
        self.pending = Vec3(1, 0, 0)
        self.score = 0
        self.delay = 0.22
        self.timer = 0.0
        self.game_over = False
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        self.spawn_food()

    def add_segment(self, cell):
        e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                   position=cell_to_world(*cell),
                   color=color.rgb(60, 220, 80),
                   texture='white_cube', collider=None)
        self.entities.append(e)
        self.snake.append(cell)

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game('You win! Press R to restart')
            return
        self.food = random.choice(free)
        self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                  position=cell_to_world(*self.food),
                                  y=0.6, color=color.red,
                                  texture='white_cube', collider=None)

    def end_game(self, msg):
        self.game_over = True
        game_over_text.text = msg + '\nPress R to restart'

    def steer(self, d):
        if d + self.direction == Vec3(0, 0, 0):
            return  # no 180-degree turns
        self.pending = d

    def tick(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.z)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game('Game Over! You hit a wall.')
            return

        ate = (nx, nz) == self.food

        if not ate:
            # tail moves away, so exclude last cell from collision check
            body = self.snake[:-1]
            if (nx, nz) in body:
                self.end_game('Game Over! You hit yourself.')
                return
            tail = self.snake.pop()
            destroyed = self.entities.pop()
            destroy(destroyed)
            del tail

        self.add_segment((nx, nz))

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.delay = max(0.07, 0.22 - self.score * 0.006)
            self.spawn_food()

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        if held_keys['up arrow'] or held_keys['w']:
            self.steer(Vec3(0, 0, 1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.steer(Vec3(0, 0, -1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.steer(Vec3(-1, 0, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.steer(Vec3(1, 0, 0))

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.tick()

        # gentle food spin
        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.6 + 0.1 * abs(sin(time.time * 4))


game = Game()
app.run()
