from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, 0, 0),
    color=color.dark_gray,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.gray,
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=color.gray,
        parent=grid_lines
    )

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', position=(0, wall_height / 2, half), scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(0, wall_height / 2, -half), scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_height, 0.2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(half, wall_height / 2, 0), scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', position=(-half, wall_height / 2, 0), scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.2), color=wall_color, shader=lit_with_shadows_shader)

camera.position = (0, 22, -14)
camera.rotation = (55, 0, 0)
camera.fov = 60

Direction = Vec3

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

        self.score = 0
        self.game_over = False
        self.speed = INITIAL_SPEED
        self.move_timer = 0.0

        center = GRID_SIZE // 2
        self.snake_cells = [(center, center), (center, center + 1), (center, center + 2)]
        self.direction = Direction(0, 0, 1)
        self.next_direction = Direction(0, 0, 1)

        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = self.grid_to_world(gx, gz)
            c = color.lime if i == 0 else color.green
            e = Entity(
                model='cube',
                position=(wx, 0.5, wz),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = f'Score: 0'
        game_over_text.enabled = False
        speed_text.text = f'Speed: {self.speed:.1f}'

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def world_to_grid(self, wx, wz):
        gx = int(wx / CELL_SIZE + GRID_SIZE / 2)
        gz = int(wz / CELL_SIZE + GRID_SIZE / 2)
        return gx, gz

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        gx, gz = random.choice(free)
        wx, wz = self.grid_to_world(gx, gz)
        self.food_entity = Entity(
            model='cube',
            position=(wx, 0.5, wz),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (gx, gz)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, new_dir):
        opposite = self.direction * -1
        if new_dir != opposite and new_dir != self.direction:
            self.next_direction = new_dir

    def update_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake_cells):
            wx, wz = self.grid_to_world(gx, gz)
            self.snake_entities[i].position = (wx, 0.5, wz)
            if i == 0:
                self.snake_entities[i].color = color.lime
            else:
                t = i / max(len(self.snake_cells) - 1, 1)
                r = int(0 + t * 0)
                g = int(200 - t * 100)
                b = int(0 + t * 0)
                self.snake_entities[i].color = color.rgb(r, g, b)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_gx, head_gz = self.snake_cells[0]
        new_gx = head_gx + int(self.direction.x)
        new_gz = head_gz + int(self.direction.z)

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            self.die()
            return

        if (new_gx, new_gz) in self.snake_cells:
            self.die()
            return

        self.snake_cells.insert(0, (new_gx, new_gz))

        if (new_gx, new_gz) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            speed_text.text = f'Speed: {self.speed:.1f}'
            wx, wz = self.grid_to_world(new_gx, new_gz)
            grow_entity = Entity(
                model='cube',
                position=(wx, 0.5, wz),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.green,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(grow_entity)
            self.spawn_food()
        else:
            self.snake_cells.pop()

        self.update_snake_visuals()

    def die(self):
        self.game_over = True
        for e in self.snake_entities:
            e.color = color.red
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True


game = SnakeGame()

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

speed_text = Text(
    text='Speed: 5.0',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.orange,
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    origin=(0, 0),
    scale=3,
    color=color.red,
    font='Consolas',
    enabled=False
)

controls_text = Text(
    text='Arrow keys / WASD to move',
    position=(0, -0.45),
    origin=(0, 0),
    scale=1.2,
    color=color.gray,
    font='Consolas'
)


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(Direction(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Direction(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction(1, 0, 0))


def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    interval = 1.0 / game.speed
    while game.move_timer >= interval:
        game.move_timer -= interval
        game.step()
        if game.game_over:
            break


app.run()
