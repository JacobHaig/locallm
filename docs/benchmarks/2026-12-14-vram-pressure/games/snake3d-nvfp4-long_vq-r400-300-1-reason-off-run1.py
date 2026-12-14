from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        y=0.01,
        x=pos,
        color=color.hex('#3a7a33'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        y=0.01,
        z=pos,
        color=color.hex('#3a7a33'),
        parent=grid_lines
    )

wall_color = color.hex('#8B4513')
wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0),
                      font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='VeraMono.ttf')

directions = {
    'up': (0, 1),
    'down': (0, -1),
    'left': (-1, 0),
    'right': (1, 0),
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0
        self.food = None
        self.food_entity = None

        for ent in self.snake_entities:
            destroy(ent)
        self.snake_entities = []

        for i, (x, y) in enumerate(self.snake):
            seg = self.create_segment(x, y, i == 0)
            self.snake_entities.append(seg)

        score_text.text = 'Score: 0'
        game_over_text.text = ''
        speed_text.text = ''
        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def create_segment(self, gx, gy, is_head=False):
        wx, wz = self.grid_to_world(gx, gy)
        if is_head:
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.35, wz),
                color=color.hex('#00cc44'),
                shader=lit_with_shadows_shader
            )
        else:
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                position=(wx, CELL_SIZE * 0.3, wz),
                color=color.hex('#009933'),
                shader=lit_with_shadows_shader
            )
        return seg

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if not free_cells:
            self.win()
            return
        self.food = random.choice(free_cells)
        wx, wz = self.grid_to_world(*self.food)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.hex('#ff3333'),
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 0

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'

    def change_direction(self, new_dir):
        opposites = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
        if new_dir != opposites.get(self.direction):
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 180
            self.food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.2

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dy = directions[self.direction]
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        # Check wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (exclude tail which will move)
        new_head = (new_x, new_y)
        if new_head in self.snake[:-1]:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()
            ate = True
        else:
            removed = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities[-1])
                self.snake_entities.pop()

        # Rebuild visuals
        self.rebuild_snake()

    def rebuild_snake(self):
        for i, (x, y) in enumerate(self.snake):
            wx, wz = self.grid_to_world(x, y)
            if i < len(self.snake_entities):
                seg = self.snake_entities[i]
                seg.position = (wx, seg.y, wz)
            else:
                seg = self.create_segment(x, y, i == 0)
                self.snake_entities.append(seg)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'


game = SnakeGame()


def input(key):
    if key in key_map:
        game.change_direction(key_map[key])
    if key == 'r':
        game.reset()


def update():
    game.update(time.dt)


app.run()
