from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        position=(pos, 0, 0),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

head_material = lit_with_shadows_shader
body_material = lit_with_shadows_shader


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        global game_over_text, score_text, speed_text
        game_over_text.enabled = False

        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake.append((start_x, start_y))
        self.snake.append((start_x - 1, start_y))
        self.snake.append((start_x - 2, start_y))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow = False
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0.0

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i == 0:
                e = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    position=(wx, CELL_SIZE * 0.45, wz),
                    color=color.from_hex('#00cc44'),
                    shader=head_material
                )
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                c = color.rgb(0, int(180 * shade), int(60 * shade))
                e = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                    position=(wx, CELL_SIZE * 0.42, wz),
                    color=c,
                    shader=body_material
                )
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.2f}s'

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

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
        self.food_pos = random.choice(free_cells)
        wx, wz = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0.0

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_y))

        # Check food
        ate = False
        if (new_x, new_y) == self.food_pos:
            self.score += 10
            ate = True
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, self.speed - SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.speed:.2f}s'

        if not ate:
            removed = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities.pop())

        # Rebuild visuals
        self.update_visuals()

        if ate:
            self.spawn_food()

    def update_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i < len(self.snake_entities):
                e = self.snake_entities[i]
                e.position = (wx, e.position.y, wz)
            else:
                if i == 0:
                    e = Entity(
                        model='cube',
                        scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                        position=(wx, CELL_SIZE * 0.45, wz),
                        color=color.from_hex('#00cc44'),
                        shader=head_material
                    )
                else:
                    shade = max(0.3, 1.0 - i * 0.02)
                    c = color.rgb(0, int(180 * shade), int(60 * shade))
                    e = Entity(
                        model='cube',
                        scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                        position=(wx, CELL_SIZE * 0.42, wz),
                        color=c,
                        shader=body_material
                    )
                self.snake_entities.append(e)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update(dt):
    game.update(dt)


app.run()
