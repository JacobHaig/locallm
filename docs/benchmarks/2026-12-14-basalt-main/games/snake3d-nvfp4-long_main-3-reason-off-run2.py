from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
DARK_FLOOR_COLOR = color.rgb(28, 85, 28)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
AmbientLight(intensity=0.4)

floor_parent = Entity(parent=scene)
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        c = FLOOR_COLOR if (x + z) % 2 == 0 else DARK_FLOOR_COLOR
        Entity(
            model='cube',
            scale=(CELL_SIZE, 0.05, CELL_SIZE),
            position=(x * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2,
                      -0.05,
                      z * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2),
            color=c,
            parent=floor_parent,
            shader=lit_with_shadows_shader
        )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]
for pos, sc in wall_positions:
    Entity(model='cube', position=pos, scale=sc, color=WALL_COLOR,
           shader=lit_with_shadows_shader, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
restart_text = Text(text='', position=(0, 0.4), scale=2, color=color.white, origin=(0, 0),
                    font='VeraMono.ttf')

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake_entities = []
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.base_speed = 0.15
        self.move_timer = 0
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.speed_level = 1

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid, mid - 1), (mid, mid - 2)]

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score_display()
        game_over_text.text = ''
        restart_text.text = ''
        invoke(self.game_loop, delay=0.01)

    def create_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            c = color.lime if i == 0 else color.green
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, z),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def grid_to_world(self, x, z):
        wx = x * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
        wz = z * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(*pos),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def update_score_display(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

    def get_speed(self):
        return max(0.05, self.base_speed - (self.speed_level - 1) * 0.008)

    def game_loop(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.get_speed():
            self.move_timer = 0
            self.step()
        invoke(self.game_loop, delay=0.01)

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if not ate:
            self.snake.pop()
        else:
            self.score += 10
            if self.score % 50 == 0:
                self.speed_level += 1
            self.update_score_display()
            self.spawn_food()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.green,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = self.grid_to_world(x, z)
            e.color = color.lime if i == 0 else color.green

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

app.run()
