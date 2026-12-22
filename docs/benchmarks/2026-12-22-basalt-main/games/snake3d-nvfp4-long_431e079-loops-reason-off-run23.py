from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
DirectionalLight(y=10, z=-10, shadows=False)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_parent = Entity()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a33'),
        parent=grid_line_parent
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a33'),
        parent=grid_line_parent
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.move_timer = 0
        self.current_speed = BASE_SPEED

        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_y))

        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.snake_entities = []
        head = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(head)
        for i in range(1, len(self.snake)):
            body = Entity(
                model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                color=color.from_hex('#009933'),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(body)

        self.update_visuals()
        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        speed_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def update_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            if i < len(self.snake_entities):
                wx, wz = self.grid_to_world(gx, gy)
                self.snake_entities[i].position = (wx, CELL_SIZE * 0.35, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            self.food_pos = random.choice(free_cells)
            wx, wz = self.grid_to_world(*self.food_pos)
            if not hasattr(self, 'food_entity'):
                self.food_entity = Entity(
                    model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                    color=color.red,
                    shader=lit_with_shadows_shader
                )
            self.food_entity.position = (wx, CELL_SIZE * 0.35, wz)
            self.food_entity.enabled = True
        else:
            self.food_entity.enabled = False

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/self.current_speed:.1f} steps/s'

            new_body = Entity(
                model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                color=color.from_hex('#009933'),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(new_body)
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#660000')

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        for e in game.snake_entities:
            destroy(e)
        game.snake_entities = []
        game.restart()

def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.current_speed:
        game.move_timer = 0
        game.step()

app.run()
