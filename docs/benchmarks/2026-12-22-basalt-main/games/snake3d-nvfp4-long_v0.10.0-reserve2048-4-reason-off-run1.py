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
BG_COLOR = color.rgb(20, 20, 40)

window.color = BG_COLOR
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction = Vec3
UP = Vec3(0, 1, 0)

class Game:
    def __init__(self):
        self.snake = []
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.food = None
        self.score = 0
        self.game_over = False
        self.base_speed = 0.15
        self.move_timer = 0
        self.speed = self.base_speed
        self.snake_objects = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.build_board()
        self.reset()

    def build_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )

        # Grid lines
        for i in range(GRID_SIZE + 1):
            offset = (i - GRID_SIZE / 2) * CELL_SIZE
            Entity(
                model='cube',
                scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                position=(offset, 0.01, 0),
                color=color.rgb(50, 120, 50),
                unlit=True
            )
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                position=(0, 0.01, offset),
                color=color.rgb(50, 120, 50),
                unlit=True
            )

        # Walls
        wall_height = 0.6
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        wall_positions = [
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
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

        # Score text
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=1.5,
            color=color.white,
            font='Consolas',
            origin=(-0.5, 0.5)
        )

        # Game over text
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.1),
            scale=3,
            color=color.red,
            origin=(0, 0),
            font='Consolas',
            visible=False
        )

        # Restart text
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.05),
            scale=1.5,
            color=color.yellow,
            origin=(0, 0),
            font='Consolas',
            visible=False
        )

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.4, wz)

    def reset(self):
        # Clear existing snake objects
        for obj in self.snake_objects:
            destroy(obj)
        self.snake_objects.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.speed = self.base_speed
        self.move_timer = 0

        # Start snake in center
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        # Create snake visuals
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            c = SNAKE_COLOR if i == 0 else color.rgb(
                max(0, 100 - i * 3),
                max(100, 220 - i * 5),
                max(0, 50 - i * 2)
            )
            scale_y = 0.7 if i == 0 else 0.6
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, scale_y, CELL_SIZE * 0.9),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_objects.append(e)

        self.spawn_food()
        self.update_score()
        self.game_over_text.visible = False
        self.restart_text.visible = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.end_game()
            return
        self.food = random.choice(free)
        pos = self.grid_to_world(*self.food)

        if self.food_entity:
            self.food_entity.position = pos
        else:
            self.food_entity = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                color=FOOD_COLOR,
                shader=lit_with_shadows_shader,
                rotation=(0, 45, 0)
            )

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.visible = True
        self.restart_text.visible = True

    def set_direction(self, new_dir):
        # Prevent reversing
        if (new_dir.x == -self.direction.x and new_dir.z == -self.direction.z):
            return
        self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_z = head_z + int(self.direction.z)

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_z))

        # Check food
        ate = False
        if (new_x, new_z) == self.food:
            self.score += 10
            ate = True
            self.update_score()
            # Speed up
            self.speed = max(0.05, self.base_speed - self.score * 0.002)

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_snake_visuals()

        if ate:
            self.spawn_food()

    def update_snake_visuals(self):
        # Remove excess objects if needed
        while len(self.snake_objects) < len(self.snake):
            i = len(self.snake_objects)
            pos = self.grid_to_world(*self.snake[i])
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, 0.6, CELL_SIZE * 0.9),
                color=color.rgb(max(0, 100 - i * 3), max(100, 220 - i * 5), max(0, 50 - i * 2)),
                shader=lit_with_shadows_shader
            )
            self.snake_objects.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            self.snake_objects[i].position = pos
            if i == 0:
                self.snake_objects[i].color = SNAKE_COLOR
                self.snake_objects[i].scale_y = 0.7
            else:
                self.snake_objects[i].color = color.rgb(
                    max(0, 100 - i * 3),
                    max(100, 220 - i * 5),
                    max(0, 50 - i * 2)
                )
                self.snake_objects[i].scale_y = 0.6

    def update(self, time):
        if self.game_over:
            return

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += time * 90
            self.food_entity.y = 0.4 + 0.15 * abs(sin(time.time() * 3))

        self.move_timer += time
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Vec3(0, 0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction(Vec3(0, 0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Vec3(1, 0, 0))
    elif key == 'r':
        game.reset()


game = Game()
app.run()
