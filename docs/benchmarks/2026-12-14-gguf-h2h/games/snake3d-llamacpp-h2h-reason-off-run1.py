from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(position=(10, 20, -10), color=color.rgb(255, 255, 240), shadows=True)
AmbientLight(color=color.rgb(80, 80, 100))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0),
    texture='white_cube',
    color=color.rgb(34, 85, 34),
    collider='box'
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    line_h = Entity(
        model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos), color=color.rgb(50, 120, 50)
    )
    line_v = Entity(
        model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0), color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 60, 30)
wall_height = 0.8
wall_thickness = 0.4
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.2, color=color.rgb(200, 200, 200), origin=(-0.5, 0.5))

snake_body_entities = []
food_entity = None

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        global snake_body_entities, food_entity, game_over_text, score_text, speed_text

        for e in snake_body_entities:
            destroy(e)
        snake_body_entities = []
        if food_entity:
            destroy(food_entity)
            food_entity = None

        game_over_text.text = ''
        self.score = 0
        self.game_over = False
        self.paused = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0

        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.current_speed:.2f}'

        self.create_snake_visuals()
        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def create_snake_visuals(self):
        global snake_body_entities
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                e = Entity(
                    model='cube', scale=(0.9, 0.8, 0.9),
                    position=pos, color=color.rgb(0, 200, 50),
                    texture='white_cube'
                )
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(
                    model='cube', scale=(0.85, 0.7, 0.85),
                    position=pos, color=color.rgb(0, shade, 30),
                    texture='white_cube'
                )
            snake_body_entities.append(e)

    def spawn_food(self):
        global food_entity
        if food_entity:
            destroy(food_entity)

        occupied = set(self.snake)
        free_cells = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied
        ]
        if not free_cells:
            self.end_game("You Win!")
            return

        fx, fz = random.choice(free_cells)
        pos = self.grid_to_world(fx, fz)
        food_entity = Entity(
            model='cube', scale=(0.7, 0.7, 0.7),
            position=(pos[0], 0.55, pos[2]),
            color=color.rgb(255, 50, 50),
            texture='white_cube'
        )
        food_entity.rotation_y = 45

    def end_game(self, msg='Game Over!'):
        global game_over_text
        self.game_over = True
        game_over_text.text = f'{msg}\nScore: {self.score}\n\nPress R to restart'

    def update_snake_visuals(self):
        global snake_body_entities
        for i, e in enumerate(snake_body_entities):
            if i < len(self.snake):
                gx, gz = self.snake[i]
                pos = self.grid_to_world(gx, gz)
                e.position = Vec3(pos[0], e.position.y, pos[2])

    def add_segment_visual(self):
        global snake_body_entities
        gx, gz = self.snake[-1]
        pos = self.grid_to_world(gx, gz)
        idx = len(snake_body_entities)
        shade = max(80, 200 - idx * 5)
        e = Entity(
            model='cube', scale=(0.85, 0.7, 0.85),
            position=pos, color=color.rgb(0, shade, 30),
            texture='white_cube'
        )
        snake_body_entities.append(e)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game('Hit the wall!')
            return

        new_head = (new_x, new_z)

        if new_head in self.snake[1:]:
            self.end_game('Hit yourself!')
            return

        self.snake.insert(0, new_head)

        ate = False
        if food_entity:
            fx = int(round(food_entity.position.x / CELL_SIZE + GRID_SIZE / 2 - 0.5))
            fz = int(round(food_entity.position.z / CELL_SIZE + GRID_SIZE / 2 - 0.5))
            if (fx, fz) == new_head:
                ate = True

        if ate:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.current_speed:.2f}'
            self.add_segment_visual()
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

        if food_entity:
            food_entity.rotation_y += 2

    def update(self):
        if self.game_over:
            return

        time.dt_scaled = time.dt
        self.move_timer += time.dt

        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.step()


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update():
    game.update()


app.run()
