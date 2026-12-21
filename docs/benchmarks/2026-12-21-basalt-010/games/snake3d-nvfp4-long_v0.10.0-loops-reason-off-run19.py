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
Direction = Vec3

def create_wall(position, scale, color=color.gray):
    wall = Entity(model='cube', position=position, scale=scale, color=color,
                  shader=lit_with_shadows_shader, collider='box')
    return wall

floor = Entity(model='cube', position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
               scale=(GRID_SIZE, 1, GRID_SIZE), color=color.rgb(34, 120, 34),
               shader=lit_with_shadows_shader, collider='box')

for i in range(GRID_SIZE):
    for j in range(GRID_SIZE):
        if (i + j) % 2 == 0:
            Entity(model='cube', position=(i, 0.01, j), scale=(0.95, 0.02, 0.95),
                   color=color.rgb(40, 140, 40), shader=lit_with_shadows_shader)

wall_color = color.rgb(80, 80, 80)
wall_height = 1.0
wall_thickness = 0.5

create_wall((-wall_thickness / 2, wall_height / 2, GRID_SIZE / 2 - 0.5),
            (wall_thickness, wall_height, GRID_SIZE + wall_thickness))
create_wall((GRID_SIZE - 0.5 + wall_thickness / 2, wall_height / 2, GRID_SIZE / 2 - 0.5),
            (wall_thickness, wall_height, GRID_SIZE + wall_thickness))
create_wall((GRID_SIZE / 2 - 0.5, wall_height / 2, -wall_thickness / 2),
            (GRID_SIZE + wall_thickness, wall_height, wall_thickness))
create_wall((GRID_SIZE / 2 - 0.5, wall_height / 2, GRID_SIZE - 0.5 + wall_thickness / 2),
            (GRID_SIZE + wall_thickness, wall_height, wall_thickness))

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append(Entity(model='cube', position=(start_x, 0.5, start_z),
                                  scale=(0.9, 0.9, 0.9), color=color.lime,
                                  shader=lit_with_shadows_shader))
        self.snake.append(Entity(model='cube', position=(start_x, 0.5, start_z - 1),
                                  scale=(0.85, 0.85, 0.85), color=color.rgb(50, 200, 50),
                                  shader=lit_with_shadows_shader))
        self.snake.append(Entity(model='cube', position=(start_x, 0.5, start_z - 2),
                                  scale=(0.8, 0.8, 0.8), color=color.rgb(30, 160, 30),
                                  shader=lit_with_shadows_shader))
        self.direction = Direction.up
        self.next_direction = Direction.up
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED
        self.food = None
        self.spawn_food()
        score_text.text = f'Score: 0'
        game_over_text.text = ''
        self.update_snake_colors()

    def update_snake_colors(self):
        for i, segment in enumerate(self.snake):
            ratio = i / max(len(self.snake) - 1, 1)
            r = int(50 + 100 * (1 - ratio))
            g = int(220 - 100 * ratio)
            b = int(50 - 30 * ratio)
            segment.color = color.rgb(max(r, 30), max(g, 100), max(b, 0))
            scale = 0.9 - 0.2 * ratio
            segment.scale = (scale, scale, scale)

    def spawn_food(self):
        occupied = set((int(s.x), int(s.z)) for s in self.snake)
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                      if (x, z) not in occupied]
        if free_cells:
            pos = random.choice(free_cells)
            if self.food:
                destroy(self.food)
            self.food = Entity(model='cube', position=(pos[0], 0.5, pos[1]),
                               scale=(0.7, 0.7, 0.7), color=color.red,
                               shader=lit_with_shadows_shader)
            self.food.rotation_y = 45

    def change_direction(self, new_dir):
        if (new_dir + self.direction) != Direction(0, 0, 0):
            self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        dt = time.dt
        self.move_timer += dt

        if self.food:
            self.food.rotation_y += 90 * dt
            self.food.y = 0.5 + 0.1 * sin(time.time() * 3)

        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.direction = self.next_direction
            self.move_snake()

    def move_snake(self):
        head = self.snake[0]
        new_pos = Vec3(head.x + self.direction.x, 0.5, head.z + self.direction.z)

        new_x, new_z = int(new_pos.x), int(new_pos.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        for segment in self.snake:
            if int(segment.x) == new_x and int(segment.z) == new_z:
                self.end_game()
                return

        ate_food = False
        if self.food and abs(new_pos.x - self.food.x) < 0.5 and abs(new_pos.z - self.food.z) < 0.5:
            ate_food = True

        new_segment = Entity(model='cube', position=(new_pos.x, 0.5, new_pos.z),
                             scale=(0.85, 0.85, 0.85), color=color.lime,
                             shader=lit_with_shadows_shader)

        self.snake.insert(0, new_segment)

        if not ate_food:
            tail = self.snake.pop()
            destroy(tail)
        else:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.spawn_food()

        self.update_snake_colors()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        for segment in self.snake:
            segment.color = color.rgb(200, 50, 50)


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.change_direction(Direction.up)
    elif key in ('down arrow', 's'):
        game.change_direction(Direction.down)
    elif key in ('left arrow', 'a'):
        game.change_direction(Direction.left)
    elif key in ('right arrow', 'd'):
        game.change_direction(Direction.right)


score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), anchor_v='center')

game = SnakeGame()


def update():
    game.update()


app.run()
