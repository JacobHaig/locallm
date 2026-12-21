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

class SnakeSegment(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            color=SNAKE_COLOR,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )

class Food(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            color=FOOD_COLOR,
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )
        self.time_elapsed = 0

    def update(self):
        self.time_elapsed += time.dt
        self.rotation_y += 90 * time.dt
        self.y = self.original_y + 0.15 * sin(self.time_elapsed * 3)

class Game:
    def __init__(self):
        self.high_score = 0
        self.init()

    def init(self):
        self.entities_to_destroy = []
        self.snake = []
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_speed = 0.2
        self.speed = self.base_speed
        self.food = None

        self.create_board()
        self.create_snake()
        self.spawn_food()
        self.create_ui()

    def create_board(self):
        half = GRID_SIZE // 2

        floor = Entity(
            model='cube',
            color=FLOOR_COLOR,
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            shader=lit_with_shadows_shader
        )

        # Grid lines
        for i in range(GRID_SIZE + 1):
            pos = (i - half) * CELL_SIZE
            Entity(
                model='cube',
                color=color.rgb(50, 130, 50),
                scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
                position=(pos, 0, 0)
            )
            Entity(
                model='cube',
                color=color.rgb(50, 130, 50),
                scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
                position=(0, 0, pos)
            )

        # Walls
        wall_height = 0.6
        wall_thickness = 0.3
        for side in ['north', 'south', 'east', 'west']:
            if side == 'north':
                pos = (0, wall_height / 2, half * CELL_SIZE + wall_thickness / 2)
                scale = (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)
            elif side == 'south':
                pos = (0, wall_height / 2, -half * CELL_SIZE - wall_thickness / 2)
                scale = (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)
            elif side == 'east':
                pos = (half * CELL_SIZE + wall_thickness / 2, wall_height / 2, 0)
                scale = (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)
            else:
                pos = (-half * CELL_SIZE - wall_thickness / 2, wall_height / 2, 0)
                scale = (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)

            Entity(
                model='cube',
                color=WALL_COLOR,
                scale=scale,
                position=pos,
                shader=lit_with_shadows_shader
            )

    def grid_to_world(self, gx, gz):
        half = GRID_SIZE // 2
        return Vec3((gx - half + 0.5) * CELL_SIZE, CELL_SIZE * 0.45, (gz - half + 0.5) * CELL_SIZE)

    def world_to_grid(self, pos):
        half = GRID_SIZE // 2
        gx = int(pos.x / CELL_SIZE + half)
        gz = int(pos.z / CELL_SIZE + half)
        return gx, gz

    def create_snake(self):
        half = GRID_SIZE // 2
        start_x = half
        start_z = half
        for i in range(3):
            gx = start_x - i
            world_pos = self.grid_to_world(gx, start_z)
            seg = SnakeSegment(world_pos)
            self.snake.append(seg)
            self.entities_to_destroy.append(seg)

    def spawn_food(self):
        half = GRID_SIZE // 2
        occupied = set()
        for seg in self.snake:
            gx, gz = self.world_to_grid(seg.position)
            occupied.add((gx, gz))

        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if free_cells:
            gx, gz = random.choice(free_cells)
            world_pos = self.grid_to_world(gx, gz)
            self.food = Food(world_pos)
            self.food.original_y = world_pos.y
            self.entities_to_destroy.append(self.food)

    def create_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )
        self.high_score_text = Text(
            text='High Score: 0',
            position=(0.35, 0.45),
            scale=1.5,
            color=color.gold
        )
        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.2,
            color=color.orange
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0),
            scale=3,
            color=color.red,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.1),
            scale=2,
            color=color.white,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.move_snake()

    def move_snake(self):
        self.direction = self.next_direction

        head = self.snake[-1]
        new_pos = head.position + self.direction * CELL_SIZE

        # Check wall collision
        half = GRID_SIZE // 2
        gx, gz = self.world_to_grid(new_pos)
        if gx < 0 or gx >= GRID_SIZE or gz < 0 or gz >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision
        for seg in self.snake:
            if (seg.position - new_pos).length() < 0.1:
                self.end_game()
                return

        # Check food collision
        ate = False
        if self.food and (self.food.position - new_pos).length() < CELL_SIZE * 0.8:
            ate = True

        # Add new segment at head position
        new_seg = SnakeSegment(new_pos)
        self.entities_to_destroy.append(new_seg)
        self.snake.append(new_seg)

        # Remove tail (unless eating)
        if not ate:
            old_seg = self.snake.pop(0)
            destroy(old_seg)
            if old_seg in self.entities_to_destroy:
                self.entities_to_destroy.remove(old_seg)
        else:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            if self.score > self.high_score:
                self.high_score = self.score
                self.high_score_text.text = f'High Score: {self.high_score}'

            # Increase speed
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            self.speed_text.text = f'Speed: {1/self.speed:.1f} moves/sec'

            # Remove old food and spawn new
            if self.food:
                destroy(self.food)
                if self.food in self.entities_to_destroy:
                    self.entities_to_destroy.remove(self.food)
            self.spawn_food()

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to Restart'

        # Flash the snake red
        for seg in self.snake:
            seg.color = color.red

    def restart(self):
        for e in self.entities_to_destroy:
            if e:
                destroy(e)
        self.entities_to_destroy.clear()
        self.init()

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.restart()
            return

        if key in ('up arrow', 'w'):
            if self.direction != Vec3(0, 0, -1):
                self.next_direction = Vec3(0, 0, 1)
        elif key in ('down arrow', 's'):
            if self.direction != Vec3(0, 0, 1):
                self.next_direction = Vec3(0, 0, -1)
        elif key in ('left arrow', 'a'):
            if self.direction != Vec3(-1, 0, 0):
                self.next_direction = Vec3(1, 0, 0)
        elif key in ('right arrow', 'd'):
            if self.direction != Vec3(1, 0, 0):
                self.next_direction = Vec3(-1, 0, 0)


game = Game()

def update():
    game.update()

def input(key):
    game.input(key)

app.run()
