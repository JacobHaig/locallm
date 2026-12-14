from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.2
SPEED_MIN = 0.07
SPEED_DECREASE = 0.003

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0), color=color.rgb(255, 250, 240))
AmbientLight(color=color.rgb(80, 80, 120))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(40, 70, 40),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(55, 90, 55),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(55, 90, 55),
        parent=grid_lines
    )

wall_mat = color.rgb(100, 100, 120)
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2

for wall_data in [
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3), (0, wall_h / 2, half + 0.15)),
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3), (0, wall_h / 2, -half - 0.15)),
    ((0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4), (half + 0.15, wall_h / 2, 0)),
    ((0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4), (-half - 0.15, wall_h / 2, 0)),
]:
    Entity(
        model='cube',
        scale=wall_data[0],
        position=wall_data[1],
        color=wall_mat,
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.gray,
    font='Consolas'
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    origin=(0, 0),
    font='Consolas'
)

restart_text = Text(
    text='',
    position=(0, -0.08),
    scale=2,
    color=color.orange,
    origin=(0, 0),
    font='Consolas'
)

title_text = Text(
    text='3D SNAKE',
    position=(0, 0.45),
    scale=2.5,
    color=color.rgb(0, 220, 100),
    origin=(0, 0),
    font='Consolas'
)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.restart()

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0.0
        self.food_timer = 0.0

        game_over_text.text = ''
        restart_text.text = ''
        title_text.enabled = True

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score()

    def create_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                c = color.rgb(0, 200, 80)
                s = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
            else:
                t = min(i / max(len(self.snake), 1), 1.0)
                r = int(0 + t * 20)
                g = int(180 - t * 80)
                b = int(60 - t * 30)
                c = color.rgb(max(r, 0), max(g, 0), max(b, 0))
                s = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
            e = Entity(
                model='cube',
                position=(wx, CELL_SIZE * 0.35, wz),
                scale=s,
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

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
        pos = random.choice(free)
        wx, wz = grid_to_world(pos[0], pos[1])
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            position=(wx, CELL_SIZE * 0.5, wz),
            scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        restart_text.text = 'Press R to restart'
        title_text.enabled = False

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.3f}'

    def set_direction(self, new_dir):
        dx, dz = new_dir
        cx, cz = self.direction
        if (dx + cx, dz + cz) != (0, 0):
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[-1]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.die()
            return

        if new_head in self.snake:
            self.die()
            return

        self.snake.append(new_head)

        ate = False
        if new_head == self.food_pos:
            self.score += 10
            ate = True
            self.speed = max(SPEED_MIN, self.speed - SPEED_DECREASE)
            self.update_score()

        if not ate:
            old = self.snake.pop(0)

        self.refresh_snake_visuals()

        if ate:
            self.spawn_food()

    def refresh_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        self.create_snake_visuals()

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        restart_text.text = 'Press R to restart'
        title_text.enabled = False
        for e in self.snake_entities:
            e.color = color.rgb(200, 50, 50)

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.step()

        if self.food_entity:
            self.food_entity.rotation.y += 120 * dt
            self.food_entity.y = CELL_SIZE * 0.5 + 0.15 * abs(sin(time.real_time * 3))


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    title_text.enabled = False

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update():
    game.update(time.dt)


app.run()
