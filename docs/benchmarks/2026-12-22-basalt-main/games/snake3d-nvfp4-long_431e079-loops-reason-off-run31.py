from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 2, 0.1, GRID_SIZE * CELL_SIZE + 2),
       position=(0, -0.05, 0), color=color.Color(40, 40, 60),
       shader=lit_with_shadows_shader)

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.Color(60, 60, 80), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=color.Color(60, 60, 80), parent=grid_lines)

wall_mat = color.Color(80, 80, 120)
wall_h = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5),
       position=(0, wall_h / 2, half + 0.25), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5),
       position=(0, wall_h / 2, -half - 0.25), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1),
       position=(half + 0.25, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1),
       position=(-half - 0.25, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.White,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.Red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.Gray, origin=(-0.5, 0.5))

snake_material = lit_with_shadows_shader
head_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.grow_pending = 0

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake = [(start_x, start_z)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.Color(50, 200, 50),
                         shader=snake_material)
            self.snake_entities.append(seg)

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        fx, fz = random.choice(free)
        wx, wz = self.grid_to_world(fx, fz)
        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(wx, CELL_SIZE * 0.35, wz),
                                  color=color.Red,
                                  shader=food_material)
        self.food_pos = (fx, fz)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.Color(150, 50, 50)

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[-1]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.append((new_x, new_z))
        wx, wz = self.grid_to_world(new_x, new_z)

        new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                         position=(wx, CELL_SIZE * 0.35, wz),
                         color=color.Color(50, 200, 50),
                         shader=snake_material)
        self.snake_entities.append(new_seg)

        if self.snake_entities[0]:
            self.snake_entities[0].color = color.Color(30, 160, 30)
        if len(self.snake_entities) > 1:
            self.snake_entities[-1].color = color.Color(80, 230, 80)

        ate = False
        if (new_x, new_z) == self.food_pos:
            ate = True
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            self.spawn_food()

        if not ate:
            old = self.snake_entities.pop(0)
            destroy(old)

    def set_direction(self, d):
        if self.game_over:
            return
        opposite = (-d[0], -d[1])
        if d != opposite:
            self.next_direction = d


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


def update():
    game.update(time.dt)


app.run()
