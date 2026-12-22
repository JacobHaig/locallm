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

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Direction = Vec3
UP = Vec3(0, 1, 0)

snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader
wall_material = lit_with_shadows_shader
ground_material = lit_with_shadows_shader

class SnakeGame:
    def __init__(self):
        self.entities = []
        self.score_text = None
        self.game_over_text = None
        self.instructions_text = None
        self.init()

    def init(self):
        self.create_board()
        self.reset_game()

    def create_board(self):
        ground = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=color.from_hex('#2d5a27'),
            texture='white_cube',
            scale_y=0.1,
            shader=ground_material
        )
        self.entities.append(ground)

        grid_line_color = color.from_hex('#1a3a18')
        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE / 2) * CELL_SIZE
            h_line = Entity(
                model='cube',
                position=(0, 0.01, pos),
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                color=grid_line_color
            )
            v_line = Entity(
                model='cube',
                position=(pos, 0.01, 0),
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                color=grid_line_color
            )
            self.entities.append(h_line)
            self.entities.append(v_line)

        wall_color = color.from_hex('#8B4513')
        wall_height = 0.8
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        walls = [
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
        ]

        for pos, scale in walls:
            wall = Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=wall_color,
                shader=wall_material
            )
            self.entities.append(wall)

        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            font='Consolas'
        )
        self.entities.append(self.score_text)

        self.game_over_text = Text(
            text='',
            position=(0, 0.1),
            anchor='center',
            scale=3,
            color=color.red,
            font='Consolas'
        )
        self.entities.append(self.game_over_text)

        self.instructions_text = Text(
            text='Arrow Keys / WASD to move | R to restart',
            position=(0, -0.45),
            anchor='center',
            scale=1.2,
            color=color.rgba(255, 255, 255, 180),
            font='Consolas'
        )
        self.entities.append(self.instructions_text)

    def reset_game(self):
        for entity in self.entities:
            if entity not in [self.score_text, self.game_over_text, self.instructions_text]:
                if entity in scene.entities:
                    destroy(entity)

        self.entities = []
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.growing = False

        self.score_text.text = 'Score: 0'
        self.game_over_text.text = ''

        self.create_board_visuals()

        center_x = GRID_SIZE // 2
        center_z = GRID_SIZE // 2
        self.snake_positions = [
            (center_x, center_z),
            (center_x - 1, center_z),
            (center_x - 2, center_z),
        ]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake_positions):
            world_x, world_z = self.grid_to_world(x, z)
            if i == 0:
                snake_seg = Entity(
                    model='cube',
                    position=(world_x, CELL_SIZE / 2, world_z),
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    color=color.from_hex('#00cc44'),
                    shader=snake_material
                )
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                c = color.from_hex('#00cc44')
                snake_seg = Entity(
                    model='cube',
                    position=(world_x, CELL_SIZE / 2, world_z),
                    scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                    color=color.lerp(color.black, c, shade),
                    shader=snake_material
                )
            self.snake_entities.append(snake_seg)

        self.spawn_food()

    def create_board_visuals(self):
        ground = Entity(
            model='cube',
            position=(0, -0.05, 0),
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            color=color.from_hex('#2d5a27'),
            shader=ground_material
        )
        self.entities.append(ground)

        grid_line_color = color.from_hex('#1a3a18')
        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE / 2) * CELL_SIZE
            h_line = Entity(
                model='cube',
                position=(0, 0.01, pos),
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                color=grid_line_color
            )
            v_line = Entity(
                model='cube',
                position=(pos, 0.01, 0),
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                color=grid_line_color
            )
            self.entities.append(h_line)
            self.entities.append(v_line)

        wall_color = color.from_hex('#8B4513')
        wall_height = 0.8
        wall_thickness = 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        walls = [
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
        ]

        for pos, scale in walls:
            wall = Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=wall_color,
                shader=wall_material
            )
            self.entities.append(wall)

    def grid_to_world(self, gx, gz):
        world_x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        world_z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return world_x, world_z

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

        self.food_position = random.choice(free_cells)
        world_x, world_z = self.grid_to_world(*self.food_position)

        if hasattr(self, 'food_entity') and self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=(world_x, CELL_SIZE / 2, world_z),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=food_material
        )
        self.food_entity.rotation_y = 45

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer = 0
            self.move_snake()

        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = CELL_SIZE / 2 + 0.1 * abs(sin(time.time() * 3))

    def move_snake(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake_positions[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)

        if new_head in self.snake_positions:
            self.end_game()
            return

        self.snake_positions.insert(0, new_head)

        if new_head == self.food_position:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake_positions.pop()

        self.update_snake_visuals()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake_positions):
            idx = len(self.snake_entities)
            snake_seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.from_hex('#00cc44'),
                shader=snake_material
            )
            self.snake_entities.append(snake_seg)

        for i, (gx, gz) in enumerate(self.snake_positions):
            world_x, world_z = self.grid_to_world(gx, gz)
            seg = self.snake_entities[i]
            seg.x = world_x
            seg.y = CELL_SIZE / 2
            seg.z = world_z

            if i == 0:
                seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                seg.color = color.from_hex('#00ff55')
            else:
                seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
                shade = max(0.3, 1.0 - i * 0.02)
                base = color.from_hex('#00cc44')
                seg.color = color.lerp(color.black, base, shade)

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        self.game_over_text.color = color.red

        for seg in self.snake_entities:
            if seg:
                seg.color = color.from_hex('#660000')

    def restart(self):
        for entity in self.entities:
            if entity not in [self.score_text, self.game_over_text, self.instructions_text]:
                if entity in scene.entities:
                    destroy(entity)

        for seg in self.snake_entities:
            if seg and seg in scene.entities:
                destroy(seg)

        if hasattr(self, 'food_entity') and self.food_entity and self.food_entity in scene.entities:
            destroy(self.food_entity)

        self.entities = []
        self.snake_entities = []
        self.food_entity = None
        self.reset_game()

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.restart()
            return

        if key == 'r':
            self.restart()
            return

        if key in ('up arrow', 'w'):
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif key in ('down arrow', 's'):
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif key in ('left arrow', 'a'):
            if self.direction != (-1, 0):
                self.next_direction = (-1, 0)
        elif key in ('right arrow', 'd'):
            if self.direction != (1, 0):
                self.next_direction = (1, 0)


game = SnakeGame()


def update():
    game.update()


def input(key):
    game.input(key)


app.run()
