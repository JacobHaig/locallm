from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

def create_world():
    entities = []
    floor = Entity(
        model='cube',
        color=color.rgb(34, 85, 34),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        y=-0.05,
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )
    entities.append(floor)

    half = GRID_SIZE * CELL_SIZE / 2
    wall_color = color.rgb(60, 60, 60)
    wall_h = 0.6
    wall_t = 0.3

    walls = [
        ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, sc in walls:
        w = Entity(model='cube', color=wall_color, position=pos, scale=sc,
                   shader=lit_with_shadows_shader, collider='box')
        entities.append(w)

    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if (i + j) % 2 == 0:
                wx = (i - GRID_SIZE / 2 + 0.5) * CELL_SIZE
                wz = (j - GRID_SIZE / 2 + 0.5) * CELL_SIZE
                tile = Entity(
                    model='cube',
                    color=color.rgb(40, 100, 40),
                    scale=(CELL_SIZE * 0.95, 0.02, CELL_SIZE * 0.95),
                    position=(wx, 0.01, wz),
                    shader=lit_with_shadows_shader
                )
                entities.append(tile)

    return entities


def grid_to_world(gx, gy):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


class SnakeGame:
    def __init__(self):
        self.world_entities = create_world()
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            font='Consolas'
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.1),
            anchor='center',
            scale=3,
            color=color.red,
            font='Consolas'
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.05),
            anchor='center',
            scale=2,
            color=color.orange,
            font='Consolas'
        )
        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.yellow,
            font='Consolas'
        )
        self.reset()

    def reset(self):
        if hasattr(self, 'snake_segments'):
            for seg in self.snake_segments:
                destroy(seg)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_segments = []
        self.snake_bodies = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake_grid = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = Direction(1, 0, 0)
        self.next_direction = Direction(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0

        head_color = color.rgb(0, 200, 0)
        body_color = color.rgb(0, 160, 0)

        for i, (gx, gy) in enumerate(self.snake_grid):
            pos = grid_to_world(gx, gy)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=pos,
                color=head_color if i == 0 else body_color,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_segments.append(seg)

        self.spawn_food()
        self.update_score()
        self.game_over_text.text = ''
        self.restart_text.text = ''

    def spawn_food(self):
        occupied = set(self.snake_grid)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if not free_cells:
            self.win()
            return
        self.food_pos = random.choice(free_cells)
        pos = grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=pos,
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader,
            y=0.5
        )
        self.food_entity.rotation_y = 45

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.restart_text.text = 'Press R to restart'

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {self.speed:.1f}'

    def change_direction(self, new_dir):
        if not self.game_over:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        if self.next_direction != Direction(-self.direction.x, 0, -self.direction.z):
            self.direction = self.next_direction

        head = self.snake_grid[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.die()
            return

        if new_head in self.snake_grid:
            self.die()
            return

        self.snake_grid.insert(0, new_head)
        new_pos = grid_to_world(*new_head)
        new_seg = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=new_pos,
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.snake_segments.insert(0, new_seg)

        if new_head == self.food_pos:
            self.score += 10
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.update_score()
            self.spawn_food()
        else:
            self.snake_grid.pop()
            old_seg = self.snake_segments.pop()
            destroy(old_seg)

        for i, seg in enumerate(self.snake_segments):
            seg.color = color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0)

    def die(self):
        self.game_over = True
        for seg in self.snake_segments:
            seg.color = color.rgb(180, 30, 30)
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction(Direction(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction(Direction(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction(Direction(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction(Direction(1, 0, 0))
    elif key == 'r':
        game.reset()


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
