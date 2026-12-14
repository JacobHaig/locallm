from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = SPEED_START
        self.snake_entities = []
        self.start()

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.3, z)

    def start(self):
        self.snake = []
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = SPEED_START

        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=pos, color=color.from_hex('#00cc44'),
                           shader=lit_with_shadows_shader)
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                c = color.from_hex('#00cc44') * shade
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                           position=pos, color=c, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        pos = self.grid_to_world(*self.food)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=pos, color=color.red, shader=lit_with_shadows_shader)
        self.food_entity.y = 0.35

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.red

    def update(self, time):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time * 180
            self.food_entity.y = 0.35 + 0.1 * sin(time * 5)

        self.move_timer += time
        if self.move_timer < self.current_speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction.x, head[2] + self.direction.z)

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake_entities)}'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        for i in range(len(self.snake_entities), len(self.snake)):
            gx, gz = self.snake[i]
            pos = self.grid_to_world(gx, gz)
            shade = max(0.3, 1.0 - i * 0.03)
            c = color.from_hex('#00cc44') * shade
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                       position=pos, color=c, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            self.snake_entities[i].position = pos
            if i == 0:
                self.snake_entities[i].color = color.from_hex('#00ff55')
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                self.snake_entities[i].color = color.from_hex('#00cc44') * shade


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.start()
        return

    if key in ('up arrow', 'w'):
        if game.direction != Direction.down:
            game.next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if game.direction != Direction.up:
            game.next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if game.direction != Direction.right:
            game.next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if game.direction != Direction.left:
            game.next_direction = Direction.right


def update():
    game.update(time.dt)


app.run()
