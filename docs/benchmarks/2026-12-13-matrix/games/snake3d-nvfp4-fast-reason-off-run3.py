from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

directions = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
}

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Editor.camera.color = color.rgb(40, 40, 60)
        camera.position = (0, 22, -18)
        camera.rotation = (50, 0, 0)
        camera.fov = 60

        self.floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )

        # Grid lines
        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE / 2) * CELL_SIZE
            Entity(
                model='cube',
                scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
                position=(pos, 0, 0),
                color=color.rgb(50, 120, 50)
            )
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
                position=(0, 0, pos),
                color=color.rgb(50, 120, 50)
            )

        # Walls
        wall_height = 0.8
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

        # Directional indicators on floor
        Entity(model='cube', scale=(0.3, 0.12, 0.3), position=(0, 0.01, half - 0.5), color=color.rgb(60, 140, 60))
        Entity(model='cube', scale=(0.3, 0.12, 0.3), position=(0, 0.01, -half + 0.5), color=color.rgb(60, 140, 60))

        # UI
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            background=True
        )

        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.gold,
            background=True
        )

        self.game_over_text = Text(
            text='',
            position=(0, 0.1),
            anchor='center',
            scale=3,
            color=color.red,
            background=True,
            enabled=False
        )

        self.restart_text = Text(
            text='',
            position=(0, -0.05),
            anchor='center',
            scale=2,
            color=color.white,
            background=True,
            enabled=False
        )

        self.title_text = Text(
            text='3D SNAKE',
            position=(0, 0.45),
            anchor='center',
            scale=2.5,
            color=color.lime,
            background=True
        )

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.4, z)

    def reset(self):
        # Clear existing snake and food
        if hasattr(self, 'snake_segments'):
            for seg in self.snake_segments:
                destroy(seg)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_segments = []
        self.snake_positions = []
        self.current_direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = INITIAL_SPEED

        # Create initial snake (3 segments)
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2

        for i in range(3):
            gx = start_x - i
            gz = start_z
            self.snake_positions.append((gx, gz))
            world_pos = self.grid_to_world(gx, gz)
            seg = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                color=SNAKE_COLOR if i == 0 else color.rgb(0, 180, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_segments.append(seg)

        # Head marker (eyes)
        self.head_marker = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.3, CELL_SIZE * 0.3, CELL_SIZE * 0.3),
            position=self.grid_to_world(start_x, start_z) + Vec3(0, 0.3, 0),
            color=color.white
        )

        self.spawn_food()
        self.update_ui()
        self.game_over_text.enabled = False
        self.restart_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake_positions)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            self.end_game()
            return

        self.food_pos = random.choice(free_cells)
        world_pos = self.grid_to_world(*self.food_pos)

        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=world_pos + Vec3(0, 0.2, 0),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader,
            rotation=(0, 45, 0)
        )

    def update_ui(self):
        self.score_text.text = f'Score: {self.score}'
        speed_level = int((INITIAL_SPEED - self.current_speed) / SPEED_INCREMENT) + 1
        self.speed_text.text = f'Speed: {speed_level}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.game_over_text.enabled = True
        self.restart_text.text = 'Press R to restart'
        self.restart_text.enabled = True

        # Flash snake red
        for seg in self.snake_segments:
            seg.color = color.rgb(200, 50, 50)

    def move_snake(self):
        self.current_direction = self.next_direction
        dir_vec = directions[self.current_direction]

        head_x, head_z = self.snake_positions[0]
        new_x = head_x + int(dir_vec.x)
        new_z = head_z + int(dir_vec.z)

        # Check wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision (exclude tail which will move)
        new_pos = (new_x, new_z)
        if new_pos in self.snake_positions[:-1]:
            self.end_game()
            return

        # Check food
        ate_food = (new_pos == self.food_pos)

        # Insert new head
        self.snake_positions.insert(0, new_pos)

        # Create new head segment
        world_pos = self.grid_to_world(new_x, new_z)
        new_seg = Entity(
            model='cube',
            position=world_pos,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            color=SNAKE_COLOR,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.snake_segments.insert(0, new_seg)

        if ate_food:
            self.score += 10
            self.current_speed = max(MIN_SPEED, self.current_speed - SPEED_INCREMENT)
            self.spawn_food()
            self.update_ui()
        else:
            # Remove tail
            self.snake_positions.pop()
            old_seg = self.snake_segments.pop()
            destroy(old_seg)

        # Update segment colors
        for i, seg in enumerate(self.snake_segments):
            if i == 0:
                seg.color = SNAKE_COLOR
            else:
                shade = max(100, 180 - i * 5)
                seg.color = color.rgb(0, shade, 0)

        # Update head marker position
        self.head_marker.position = world_pos + Vec3(0, 0.3, 0)

    def input(self, key):
        if key == 'r':
            if self.game_over:
                self.reset()
            return

        if self.game_over:
            return

        if key in key_map:
            new_dir = key_map[key]
            if new_dir != opposite[self.current_direction]:
                self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        # Rotate food
        if hasattr(self, 'food_entity'):
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = 0.6 + sin(time.time * 3) * 0.15

        self.move_timer += time.dt
        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.move_snake()

game = SnakeGame()
app.run()
