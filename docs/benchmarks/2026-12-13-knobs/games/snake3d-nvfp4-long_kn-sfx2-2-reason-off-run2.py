from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(0, 0),
                  scale=1.5, color=color.orange)
game_over_text = Text(text='', position=(0, 0), origin='center',
                      scale=3, color=color.red, enabled=False)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.clear()
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.move_timer = 0.0

        mid = GRID_SIZE // 2
        self.snake_cells = [(mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                col = color.rgb(0, 200, 0)
                sc = 0.9
            else:
                col = color.rgb(0, 160, 0)
                sc = 0.85
            e = Entity(
                model='cube',
                scale=(sc, sc, sc),
                position=(wx, sc / 2, wz),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.food = None
        self.spawn_food()
        self.update_score()
        game_over_text.enabled = False

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food:
            destroy(self.food)
            self.food = None

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.end_game()
            return
        gx, gz = random.choice(free)
        wx, wz = grid_to_world(gx, gz)
        self.food = Entity(
            model='cube',
            scale=(0.8, 0.8, 0.8),
            position=(wx, 0.4, wz),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_gx = gx
        self.food_gz = gz

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.2f}'

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        if not self.game_over:
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake_cells[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake_cells:
            self.end_game()
            return

        ate = (new_x == self.food_gx and new_z == self.food_gz)

        self.snake_cells.insert(0, (new_x, new_z))

        if ate:
            self.score += 1
            self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
            self.update_score()
            wx, wz = grid_to_world(new_x, new_z)
            grow_entity = Entity(
                model='cube',
                scale=(0.85, 0.85, 0.85),
                position=(wx, 0.425, wz),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(grow_entity)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake_cells.pop()
            destroy(self.snake_entities.pop())

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = grid_to_world(gx, gz)
            e = self.snake_entities[i]
            e.x = wx
            e.z = wz
            if i == 0:
                e.color = color.rgb(0, 200, 0)
            else:
                e.color = color.rgb(0, 160, 0)


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.restart()


def update(dt):
    if game.game_over:
        return
    game.move_timer += dt
    if game.move_timer >= game.speed:
        game.move_timer = 0.0
        game.step()


app.run()
