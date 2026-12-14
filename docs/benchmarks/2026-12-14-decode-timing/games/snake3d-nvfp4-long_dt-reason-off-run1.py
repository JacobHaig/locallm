from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.from_hex('#2d5a27'), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, receive_shadows=True
)

wall_mat = color.from_hex('#8B4513')
wall_h = 0.6
for i in range(GRID_SIZE):
    pos = i - HALF + 0.5
    Entity(model='cube', scale=(CELL_SIZE, wall_h, 0.3), position=(pos, wall_h / 2, -HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, wall_h, 0.3), position=(pos, wall_h / 2, HALF), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_h, CELL_SIZE), position=(-HALF, wall_h / 2, pos), color=wall_mat, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.3, wall_h, CELL_SIZE), position=(HALF, wall_h / 2, pos), color=wall_mat, shader=lit_with_shadows_shader)

for x in range(-HALF, HALF):
    for z in range(-HALF, HALF):
        if (x + z) % 2 == 0:
            Entity(model='plane', scale=(CELL_SIZE, CELL_SIZE), position=(x + 0.5, 0.01, z + 0.5),
                   color=color.from_hex('#3a7a32'), rotation=(90, 0, 0))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        cx, cz = 0, 0
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_interval = 0.18
        self.move_timer = 0.0
        self.snake_entities = []
        self.speed_level = 1

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

        head_color = color.from_hex('#00cc00')
        body_color = color.from_hex('#009900')
        for i, (x, z) in enumerate(self.snake):
            c = head_color if i == 0 else body_color
            e = Entity(
                model='cube', scale=(0.85, 0.85, 0.85),
                position=(x + 0.5, 0.425, z + 0.5),
                color=c, shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for z in range(-HALF, HALF):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube', scale=(0.7, 0.7, 0.7),
            position=(pos[0] + 0.5, 0.5, pos[1] + 0.5),
            color=color.red, shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def get_interval(self):
        speedup = min(self.score * 0.005, 0.1)
        return max(0.06, self.base_interval - speedup)

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 120
            self.food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))

        self.move_timer += dt
        interval = self.get_interval()

        if self.move_timer >= interval:
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        if nx < -HALF or nx >= HALF or nz < -HALF or nz >= HALF:
            self.die()
            return

        new_snake = [(nx, nz)] + self.snake[:]
        if (nx, nz) not in new_snake[1:]:
            pass
        else:
            self.die()
            return

        ate = (nx, nz) == self.food_pos

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed_level = 1 + self.score // 5
            speed_text.text = f'Speed: {self.speed_level}'
            self.spawn_food()
        else:
            new_snake = new_snake[:-1]

        self.snake = new_snake

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube', scale=(0.85, 0.85, 0.85),
                position=(0, -10, 0),
                color=color.from_hex('#009900'), shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        head_color = color.from_hex('#00cc00')
        body_color = color.from_hex('#009900')
        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = (x + 0.5, 0.425, z + 0.5)
            e.color = head_color if i == 0 else body_color
            e.scale = (0.9, 0.9, 0.9) if i == 0 else (0.8, 0.8, 0.8)

    def die(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#cc0000')

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update():
    game.update(time.dt)

app.run()
