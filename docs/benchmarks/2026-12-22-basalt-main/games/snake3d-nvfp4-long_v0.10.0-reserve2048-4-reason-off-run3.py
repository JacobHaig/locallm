from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(40, 120, 40)
GAME_OVER_COLOR = color.rgb(30, 30, 30)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

directions = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

opposite = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


class SnakeGame:
    def __init__(self):
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.move_interval = 1.0 / self.speed
        self.pending_direction = 'right'
        self.current_direction = 'right'
        self.snake = []
        self.snake_entities = []
        self.food_entity = None
        self.food_pos = None
        self.init_board()
        self.init_snake()
        self.spawn_food()
        self.init_ui()

    def init_board(self):
        self.floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )

        # Checkerboard pattern
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x + z) % 2 == 0:
                    wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
                    wz = (z - GRID_SIZE // 2 + 0.5) * CELL_SIZE
                    Entity(
                        model='cube',
                        scale=(CELL_SIZE * 0.98, 0.02, CELL_SIZE * 0.98),
                        position=(wx, 0.01, wz),
                        color=color.rgb(50, 140, 50),
                        shader=lit_with_shadows_shader
                    )

        # Walls
        wall_height = 0.5
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        wall_positions = [
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ]

        for pos, scl in wall_positions:
            Entity(
                model='cube',
                position=pos,
                scale=scl,
                color=WALL_COLOR,
                shader=lit_with_shadows_shader,
                collider='box'
            )

    def init_snake(self):
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            gx = start_x - i
            gz = start_z
            self.snake.append((gx, gz))
            wx, wz = self.grid_to_world(gx, gz)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=SNAKE_COLOR,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

    def init_ui(self):
        self.score_text = Text(
            text=f'Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            font='VeraMono',
        )
        self.speed_text = Text(
            text=f'Speed: {self.speed:.1f}',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.white,
            font='VeraMono',
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=3,
            color=color.red,
            origin=(0, 0),
            font='VeraMono',
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.1),
            scale=2,
            color=color.yellow,
            origin=(0, 0),
            font='VeraMono',
        )

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.win()
            return
        self.food_pos = random.choice(free_cells)
        wx, wz = self.grid_to_world(*self.food_pos)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader,
        )
        self.food_entity.y = CELL_SIZE * 0.5
        self.food_anim_start = time.time()

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.restart_text.text = 'Press R to restart'

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)
        self.snake = []
        self.snake_entities = []
        self.food_entity = None
        self.food_pos = None
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_interval = 1.0 / self.speed
        self.move_timer = 0
        self.pending_direction = 'right'
        self.current_direction = 'right'
        self.game_over_text.text = ''
        self.restart_text.text = ''
        self.init_snake()
        self.spawn_food()
        self.update_ui()

    def update_ui(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {self.speed:.1f}'

    def input(self, key):
        if key == 'r':
            if self.game_over:
                self.restart()
            return
        if self.game_over:
            return
        if key in key_map:
            new_dir = key_map[key]
            if new_dir != opposite[self.current_direction]:
                self.pending_direction = new_dir

    def update(self):
        if self.game_over:
            return

        dt = time.dt
        self.move_timer += dt

        # Animate food bobbing
        if self.food_entity:
            self.food_entity.y = CELL_SIZE * 0.5 + 0.15 * abs(
                math.sin(time.real_time() * 3))
            self.food_entity.rotation_y += 90 * dt

        if self.move_timer >= self.move_interval:
            self.move_timer -= self.move_interval
            self.step()

    def step(self):
        self.current_direction = self.pending_direction
        dir_vec = directions[self.current_direction]

        head_x, head_z = self.snake[-1]
        new_x = head_x + int(dir_vec.x)
        new_z = head_z + int(dir_vec.z)

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.die()
            return

        new_pos = (new_x, new_z)

        # Self collision (check against all except the tail which will move)
        # We check against all body segments except the last one (tail) since it moves
        check_body = self.snake[:-1] if new_pos != self.snake[0] else self.snake[:-1]
        if new_pos in check_body:
            self.die()
            return

        # Move snake
        self.snake.append(new_pos)

        # Check food
        ate = (new_pos == self.food_pos)

        if not ate:
            # Remove tail
            old_pos = self.snake.pop(0)

        # Rebuild visuals
        self.rebuild_snake_visuals()

        if ate:
            self.score += 10
            self.speed = min(MAX_SPEED, self.speed + SPEED_INCREMENT)
            self.move_interval = 1.0 / self.speed
            self.update_ui()
            self.spawn_food()

    def rebuild_snake_visuals(self):
        # Remove old entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        length = len(self.snake)
        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            if i == length - 1:
                # Head
                c = color.lerp(color.green, color.rgb(0, 200, 0), 0.5)
                scl = CELL_SIZE * 0.92
            else:
                # Body - gradient
                t = i / max(length - 1, 1)
                c = color.lerp(color.rgb(0, 100, 0), color.rgb(0, 180, 50), t)
                scl = CELL_SIZE * 0.85

            e = Entity(
                model='cube',
                scale=(scl, scl, scl),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader,
            )
            self.snake_entities.append(e)

    def die(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 50, 50)


# Scene setup
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

DirectionalLight(
    position=(10, 20, -10),
    rotation=(50, -30, 0),
    shadows=True,
)

AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

game = SnakeGame()

app.run()
