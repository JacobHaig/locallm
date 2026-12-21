from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 200, 0)
snake_body_color = color.rgb(0, 180, 50)
food_color = color.rgb(255, 50, 50)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    texture_scale=(GRID_SIZE, GRID_SIZE),
    texture='white_cube'
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=floor,
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
        y=0.01,
        x=pos,
        color=color.rgb(50, 140, 50)
    )
    Entity(
        parent=floor,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
        y=0.01,
        z=pos,
        color=color.rgb(50, 140, 50)
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=wall_color),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=wall_color),
]

camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)

Direction = Vec3

UP = Direction(0, 0, 1)
DOWN = Direction(0, 0, -1)
LEFT = Direction(-1, 0, 0)
RIGHT = Direction(1, 0, 0)

OPPOSITES = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None
        if self.score_text:
            destroy(self.score_text)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)

        self.game_over = False
        self.paused = False
        self.score = 0
        self.speed = SPEED_START
        self.move_timer = 0.0

        cx = GRID_SIZE // 2
        cz = GRID_SIZE // 2
        self.snake_cells = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = RIGHT
        self.next_direction = RIGHT

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = self.grid_to_world(gx, gz)
            c = snake_head_color if i == 0 else snake_body_color
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score_display()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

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
        self.food_cell = random.choice(free)
        wx, wz = self.grid_to_world(*self.food_cell)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=food_color
        )

    def update_score_display(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.05),
            anchor='center',
            scale=4,
            color=color.red
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            anchor='center',
            scale=2,
            color=color.white
        )

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_gx, head_gz = self.snake_cells[0]
        dx, dz = int(self.direction.x), int(self.direction.z)
        new_gx = head_gx + dx
        new_gz = head_gz + dz

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            self.end_game()
            return

        new_cell = (new_gx, new_gz)

        if new_cell in self.snake_cells:
            self.end_game()
            return

        self.snake_cells.insert(0, new_cell)

        ate = (new_cell == self.food_cell)
        if not ate:
            self.snake_cells.pop()

        while len(self.snake_entities) < len(self.snake_cells):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=snake_body_color
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            gx, gz = self.snake_cells[i]
            wx, wz = self.grid_to_world(gx, gz)
            e.position = (wx, CELL_SIZE * 0.45, wz)
            if i == 0:
                e.color = snake_head_color
            else:
                e.color = snake_body_color

        if ate:
            self.score += 1
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.spawn_food()
            self.update_score_display()


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if OPPOSITES.get(game.direction) != UP:
            game.next_direction = UP
    elif key in ('down arrow', 's'):
        if OPPOSITES.get(game.direction) != DOWN:
            game.next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if OPPOSITES.get(game.direction) != LEFT:
            game.next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if OPPOSITES.get(game.direction) != RIGHT:
            game.next_direction = RIGHT


def update(dt):
    if game.game_over:
        return

    game.move_timer += dt
    if game.move_timer >= game.speed:
        game.move_timer -= game.speed
        game.step()

    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += 90 * dt
        game.food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))


app.run()
