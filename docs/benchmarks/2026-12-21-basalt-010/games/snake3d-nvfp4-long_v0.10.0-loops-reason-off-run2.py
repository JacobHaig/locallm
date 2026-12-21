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
DirectionalLight(y=10, shadows=True)
EditorCamera()

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(100, 30, 60),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.dark_gray,
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, offset),
        color=color.dark_gray,
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 100)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.3),
        position=(offset - CELL_SIZE / 2 + CELL_SIZE / 2, wall_height / 2, 0),
        position=(-half - 0.15, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.3),
        position=(half + 0.15, wall_height / 2, 0),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 0.3, wall_height, 0.3),
        position=(0, wall_height / 2, -half - 0.15),
        color=wall_color,
        shader=lit_with_shadows_shader
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 0.3, wall_height, 0.3),
        position=(0, wall_height / 2, half + 0.15),
        color=wall_color,
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    origin=(-0.5, 0.5)
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    scale=2,
    color=color.red,
    origin=(0, 0),
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=1.2,
    color=color.orange,
    origin=(0, 0),
    enabled=False
)

speed_text = Text(
    text='',
    position=(0.85, 0.45),
    scale=1.0,
    color=color.light_gray,
    origin=(0.5, 0.5),
    anchor_v='top'
)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0

        mid = GRID_SIZE // 2
        self.snake_cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = self.grid_to_world(gx, gz)
            c = color.lerp(color.green, color.dark_green, i / max(len(self.snake_cells) - 1, 1))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c if i > 0 else color.green,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied
        ]
        if not free:
            self.win()
            return
        pos = random.choice(free)
        wx, wz = self.grid_to_world(*pos)
        self.food_pos = pos
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.5, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.2f}'

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        head_x, head_z = self.snake_cells[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake_cells:
            self.end_game()
            return

        self.snake_cells.insert(0, (new_x, new_z))

        ate = (new_x, new_z) == self.food_pos

        if ate:
            self.score += 1
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.update_score()
            self.spawn_food()
            wx, wz = self.grid_to_world(new_x, new_z)
            new_seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=color.dark_green,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(new_seg)
        else:
            self.snake_cells.pop()

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = self.grid_to_world(gx, gz)
            e = self.snake_entities[i]
            e.animate_position((wx, CELL_SIZE * 0.45, wz), duration=self.speed * 0.8, curve=curve.linear)

        if self.food_entity:
            self.food_entity.rotation_y += 90
            self.food_entity.y = CELL_SIZE * 0.5 + 0.1 * sin(time.real_time * 3)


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
        game.reset()


def update():
    game.update(time.dt)


app.run()
