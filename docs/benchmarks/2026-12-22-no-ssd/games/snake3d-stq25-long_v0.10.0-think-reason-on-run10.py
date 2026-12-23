from ursina import *
import random

GRID = 20

class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.6, color=color.white)
        self.over_text = Text(text='', position=(0, 0.35), scale=2, color=color.red)
        self.over_text.enabled = False
        self.timer = 0
        self.restart_game()

    def build_board(self):
        # ground plane covering cells -GRID/2 .. +GRID/2
        Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.dark_gray,
               position=(0, 0, 0))
        # decorative border walls around the board
        edge = GRID / 2
        Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), position=(0, 0.5, -edge - 0.25), color=color.gray)
        Entity(model='cube', scale=(GRID + 0.5, 1, 0.5), position=(0, 0.5, edge + 0.25), color=color.gray)
        Entity(model='cube', scale=(0.5, 1, GRID + 0.5), position=(-edge - 0.25, 0.5, 0), color=color.gray)
        Entity(model='cube', scale=(0.5, 1, GRID + 0.5), position=(edge + 0.25, 0.5, 0), color=color.gray)

    def to_world(self, cell):
        return (cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

    def add_segment(self, cell, is_head=False):
        seg = Entity(model='cube', scale=1, position=self.to_world(cell),
                     color=color.light_green if is_head else color.green)
        self.segments.append(seg)

    def restart_game(self):
        for seg in getattr(self, 'segments', []):
            destroy(seg)
        if getattr(self, 'food', None):
            destroy(self.food)
        self.segments = []
        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = (0, -1)
        self.score = 0
        self.interval = 0.22
        self.timer = 0
        self.dead = False
        self.over_text.enabled = False
        self.score_text.text = 'Score: 0'
        for cell in self.snake:
            self.add_segment(cell, is_head=(cell == self.snake[0]))
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.game_over('You win! Press R to restart')
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=self.to_world(self.food_pos))

    def game_over(self, message):
        self.dead = True
        self.over_text.text = message + '\nPress R to restart'
        self.over_text.enabled = True

    def step(self):
        hx, hy = self.snake[0]
        dx, dy = self.direction
        new = (hx + dx, hy + dy)
        eating = (new == self.food_pos)

        if not eating:
            self.snake.pop()
            destroy(self.segments.pop())

        hit_wall = not (0 <= new[0] < GRID and 0 <= new[1] < GRID)
        if hit_wall or new in self.snake:
            self.game_over('Game Over!')
            return

        self.snake.insert(0, new)
        self.add_segment(new, is_head=True)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            # speed increases gradually with score
            self.interval = max(0.07, 0.22 - self.score * 0.008)
            self.spawn_food()

    def steering(self):
        desired = None
        if held_keys['up arrow'] or held_keys['w']:
            desired = (0, -1)
        elif held_keys['down arrow'] or held_keys['s']:
            desired = (0, 1)
        elif held_keys['left arrow'] or held_keys['a']:
            desired = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            desired = (1, 0)

        if desired:
            opposite = (-self.direction[0], -self.direction[1])
            if desired != opposite:
                self.direction = desired

    def update(self):
        if self.dead:
            if held_keys['r']:
                self.restart_game()
            return

        self.steering()

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.rotation_x += time.dt * 60

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0
            self.step()


app = Ursina()
window.title = '3D Snake'
camera.position = (0, 22, 26)
camera.rotation_x = 40
Sky()
AmbientLight(color=color.color(60, 30, 0.4))
DirectionalLight(direction=vec3(-0.3, -1, -0.3))

SnakeGame()

app.run()
