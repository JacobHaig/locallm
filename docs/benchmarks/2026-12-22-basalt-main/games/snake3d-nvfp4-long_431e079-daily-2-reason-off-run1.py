from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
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

def create_material(color):
    mat = StandardMaterial()
    mat.color = color
    mat.shader = lit_with_shadows_shader
    return mat

snake_material = create_material(color=color.green())
food_material = create_material(color=color.red())
snake_head_material = create_material(color=color.lime())
wall_material = create_material(color=color.gray(0.3))
floor_material = create_material(color=color.gray(0.15))
grid_material = create_material(color=color.gray(0.25))

Direction.up = Vec3(0, 0, 1)
Direction.down = Vec3(0, 0, -1)
Direction.left = Vec3(-1, 0, 0)
Direction.right = Vec3(1, 0, 0)

class SnakeGame:
    def __init__(self):
        self.snake_objects = []
        self.food_object = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.init()

    def init(self):
        self.create_board()
        self.reset()

    def create_board(self):
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            material=floor_material,
            collider=None
        )

        for i in range(GRID_SIZE + 1):
            pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
            Entity(
                model='cube',
                scale=(0.02, 0.05, GRID_SIZE * CELL_SIZE),
                position=(pos, 0.01, 0),
                color=color.gray(0.3),
                collider=None
            )
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.05, 0.02),
                position=(0, 0.01, pos),
                color=color.gray(0.3),
                collider=None
            )

        wall_height = 0.5
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2, half + wall_thickness / 2),
            material=wall_material,
            collider=None
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
            position=(0, wall_height / 2, -half - wall_thickness / 2),
            material=wall_material,
            collider=None
        )
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
            position=(half + wall_thickness / 2, wall_height / 2, 0),
            material=wall_material,
            collider=None
        )
        Entity(
            model='cube',
            scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
            position=(-half - wall_thickness / 2, wall_height / 2, 0),
            material=wall_material,
            collider=None
        )

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.5, z)

    def reset(self):
        for obj in self.snake_objects:
            destroy(obj)
        self.snake_objects.clear()

        if self.food_object:
            destroy(self.food_object)
            self.food_object = None
        if self.score_text:
            destroy(self.score_text)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)

        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = Direction.up
        self.next_direction = Direction.up
        self.score = 0
        self.game_over = False
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.grow_pending = 0

        for i, (gx, gz) in enumerate(self.snake):
            mat = snake_head_material if i == 0 else snake_material
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, gz),
                material=mat,
                collider=None
            )
            self.snake_objects.append(e)

        self.spawn_food()
        self.update_score_display()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied
        ]
        if not free_cells:
            self.end_game()
            return
        self.food_pos = random.choice(free_cells)
        self.food_object = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=self.grid_to_world(*self.food_pos),
            material=food_material,
            collider=None
        )

    def update_score_display(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(0, 0.42, -0.42),
            scale=2,
            origin=(0, 0),
            color=color.white,
            lookAt=camera
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.55, 0),
            scale=4,
            origin=(0, 0),
            color=color.red,
            lookAt=camera
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, 0.45, 0),
            scale=2,
            origin=(0, 0),
            color=color.yellow,
            lookAt=camera
        )

    def change_direction(self, new_dir):
        opposite = {
            Direction.up: Direction.down,
            Direction.down: Direction.up,
            Direction.left: Direction.right,
            Direction.right: Direction.left
        }
        if new_dir != opposite.get(self.direction):
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction.x, head_z + self.direction.z)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 1
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            self.update_score_display()
            self.spawn_food()
        else:
            self.snake.pop()

        for i, (gx, gz) in enumerate(self.snake):
            if i < len(self.snake_objects):
                self.snake_objects[i].position = self.grid_to_world(gx, gz)
                self.snake_objects[i].model = 'cube'
                self.snake_objects[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                if i == 0:
                    self.snake_objects[i].material = snake_head_material
                else:
                    self.snake_objects[i].material = snake_material

        while len(self.snake_objects) < len(self.snake):
            gx, gz = self.snake[len(self.snake_objects)]
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, gz),
                material=snake_material,
                collider=None
            )
            self.snake_objects.append(e)

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction(Direction.up)
    elif key in ('down arrow', 's'):
        game.change_direction(Direction.down)
    elif key in ('left arrow', 'a'):
        game.change_direction(Direction.left)
    elif key in ('right arrow', 'd'):
        game.change_direction(Direction.right)

def update():
    game.move_timer += time.dt
    interval = 1.0 / game.speed
    while game.move_timer >= interval:
        game.move_timer -= interval
        game.step()

app.run()
