from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2

Direction = Vec3
DIRS = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}
OPPOSITE = {DIRS['up']: DIRS['down'], DIRS['down']: DIRS['up'],
            DIRS['left']: DIRS['right'], DIRS['right']: DIRS['left']}

# --- Scene ---
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(position=(5, 20, -5), rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)
Sky(color=color.rgb(40, 40, 60))

# --- Board ---
floor = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               position=(0, -0.01, 0), color=color.rgb(34, 85, 34),
               texture_scale=(GRID, GRID))

# Grid lines
for i in range(GRID + 1):
    pos = -HALF + i * CELL
    Entity(model='plane', scale=(0.02, 1, GRID * CELL), position=(pos, 0.005, 0),
           color=color.rgb(50, 110, 50))
    Entity(model='plane', scale=(GRID * CELL, 1, 0.02), position=(0, 0.005, pos),
           color=color.rgb(50, 110, 50))

# Walls
wall_h = 0.5
wall_color = color.rgb(80, 80, 80)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, HALF + 0.1), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, -HALF - 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(HALF + 0.1, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(-HALF - 0.1, wall_h / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3,
                      color=color.rgb(255, 50, 50), font='Consolas', enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.rgb(200, 200, 200),
                  font='Consolas')

# --- Game State ---
class Game:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.base_speed = 0.18
        self.speed = self.base_speed
        self.timer = 0
        self._clear_snake()
        self._clear_food()

        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = DIRS['right']
        self.next_direction = self.direction
        self.grow_pending = 0

        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(model='cube', scale=(0.9, 0.7, 0.9),
                       position=self._grid_to_world(x, z, 0.35),
                       color=c)
            self.snake_entities.append(e)

        self.food = None
        self.food_entity = None
        self._spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

    def _clear_snake(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
            self.snake_entities = []

    def _clear_food(self):
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def _grid_to_world(self, gx, gz, y=0.35):
        return Vec3((gx - GRID / 2 + 0.5) * CELL, y, (gz - GRID / 2 + 0.5) * CELL)

    def _spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self._win()
            return
        self.food = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                                   position=self._grid_to_world(self.food[0], self.food[1], 0.35),
                                   color=color.rgb(255, 50, 50))

    def _win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        if d != OPPOSITE.get(self.direction):
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        dx, dz = int(self.direction.x), int(self.direction.z)
        nx, nz = head[0] + dx, head[1] + dz

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self._die()
            return

        new_head = (nx, nz)

        # Self collision (check against body that will exist after move)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self._die()
            return

        # Move snake
        self.snake.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Food check
        if new_head == self.food:
            self.score += 10
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            # Speed up
            self.speed = max(0.06, self.base_speed - self.score * 0.003)
            speed_text.text = f'Speed: {1.0 / self.speed:.1f} steps/s'
            self._spawn_food()

        # Rebuild visuals
        self._update_visuals()

    def _update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(0.9, 0.7, 0.9), color=color.rgb(0, 120, 0))
            self.snake_entities.append(e)
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

        for i, e in enumerate(self.snake_entities):
            e.position = self._grid_to_world(self.snake[i][0], self.snake[i][1], 0.35)
            t = i / max(len(self.snake) - 1, 1)
            if i == 0:
                e.color = color.rgb(50, 255, 50)
                e.scale = (0.95, 0.75, 0.95)
            else:
                e.color = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 100, 0), t)
                e.scale = (0.9, 0.7, 0.9)

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = 0.35 + 0.1 * abs(sin(time.time * 3))

    def _die(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True
        # Flash head red
        if self.snake_entities:
            self.snake_entities[0].color = color.red


game = Game()


def update():
    game.step_timer = getattr(game, 'step_timer', 0) + time.dt
    if game.step_timer >= game.speed:
        game.step_timer = 0
        game.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(DIRS['up'])
    elif key in ('down arrow', 's'):
        game.set_direction(DIRS['down'])
    elif key in ('left arrow', 'a'):
        game.set_direction(DIRS['left'])
    elif key in ('right arrow', 'd'):
        game.set_direction(DIRS['right'])
    elif key == 'r':
        game.restart()


app.run()
