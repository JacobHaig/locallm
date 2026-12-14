from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_SIZE = GRID_SIZE * CELL_SIZE

Entity.default_shader = lit_with_shadows_shader

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

Opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}


class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.setup_ui()
        self.reset()

    def setup_scene(self):
        Window.borderless = False
        scene.background = color.rgb(30, 30, 50)

        self.camera = EditorCamera(
            position=(0, 22, -18),
            rotation=(50, 0, 0),
            fov=50,
            enabled=False
        )
        scene.main_camera = self.camera

        DirectionalLight(
            position=(5, 20, -5),
            rotation=(50, -30, 0),
            shadows=True
        )
        AmbientLight(color=color.rgb(80, 80, 120), intensity=0.5)

        floor = Entity(
            model='cube',
            scale=(BOARD_SIZE, 0.1, BOARD_SIZE),
            position=(0, -0.05, 0),
            color=color.rgb(34, 85, 34),
            shader=lit_with_shadows_shader
        )

        for i in range(GRID_SIZE + 1):
            pos = -BOARD_SIZE / 2 + i * CELL_SIZE
            Entity(
                model='cube',
                scale=(BOARD_SIZE, 0.02, 0.02),
                position=(0, 0.01, pos),
                color=color.rgb(50, 120, 50)
            )
            Entity(
                model='cube',
                scale=(0.02, 0.02, BOARD_SIZE),
                position=(pos, 0.01, 0),
                color=color.rgb(50, 120, 50)
            )

        wall_color = color.rgb(100, 70, 40)
        wall_h = 0.5
        Entity(
            model='cube',
            scale=(BOARD_SIZE + 0.4, wall_h, 0.2),
            position=(0, wall_h / 2, BOARD_SIZE / 2 + 0.1),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(BOARD_SIZE + 0.4, wall_h, 0.2),
            position=(0, wall_h / 2, -BOARD_SIZE / 2 - 0.1),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(0.2, wall_h, BOARD_SIZE + 0.4),
            position=(BOARD_SIZE / 2 + 0.1, wall_h / 2, 0),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(0.2, wall_h, BOARD_SIZE + 0.4),
            position=(-BOARD_SIZE / 2 - 0.1, wall_h / 2, 0),
            color=wall_color
        )

    def setup_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=1.5,
            color=color.white,
            font='Consolas'
        )
        self.speed_text = Text(
            text='Speed: 1',
            position=(-0.85, 0.38),
            scale=1.2,
            color=color.rgb(200, 200, 200),
            font='Consolas'
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=2.5,
            color=color.red,
            origin=(0, 0),
            font='Consolas'
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.08),
            scale=1.5,
            color=color.yellow,
            origin=(0, 0),
            font='Consolas'
        )

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.game_over = False
        self.score = 0
        self.speed_level = 1
        self.move_interval = 0.25
        self.move_timer = 0.0

        center = GRID_SIZE // 2
        self.snake = [
            (center, center),
            (center - 1, center),
            (center - 2, center),
        ]
        self.direction = 'right'
        self.next_direction = 'right'

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            if i == 0:
                seg = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                    position=(wx, CELL_SIZE * 0.35, wz),
                    color=color.rgb(0, 200, 50),
                    shader=lit_with_shadows_shader
                )
            else:
                shade = max(0, 180 - i * 3)
                seg = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                    position=(wx, CELL_SIZE * 0.3, wz),
                    color=color.rgb(0, shade, 30),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(seg)

        self.spawn_food()
        self.update_ui()
        self.game_over_text.text = ''
        self.restart_text.text = ''

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied
        ]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx, wz = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )

    def update_ui(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {self.speed_level}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return

        if key in ('up', 'w'):
            new_dir = 'up'
        elif key in ('down', 's'):
            new_dir = 'down'
        elif key in ('left', 'a'):
            new_dir = 'left'
        elif key in ('right', 'd'):
            new_dir = 'right'
        else:
            return

        if new_dir != Opposite.get(self.direction, ''):
            self.next_direction = new_dir

    def update(self, time):
        if self.game_over:
            if self.food_entity:
                self.food_entity.rotation_y += time * 90
            return

        if self.food_entity:
            self.food_entity.rotation_y += time * 120
            self.food_entity.y = CELL_SIZE * 0.35 + abs(sin(time.time() * 3)) * 0.15

        self.move_timer += time
        if self.move_timer < self.move_interval:
            return
        self.move_timer = 0.0

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = Direction[self.direction].x, Direction[self.direction].z
        new_x = head_x + int(dx)
        new_z = head_z + int(dz)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = (new_x, new_z) == self.food_pos

        if ate:
            self.score += 10
            self.speed_level = 1 + self.score // 50
            self.move_interval = max(0.06, 0.25 - (self.speed_level - 1) * 0.02)
            self.update_ui()
            self.spawn_food()
        else:
            self.snake.pop()

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            seg = self.snake_entities[i]
            seg.x = wx
            seg.z = wz

        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            shade = max(0, 180 - idx * 3)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                color=color.rgb(0, shade, 30),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            seg = self.snake_entities[i]
            seg.x = wx
            seg.z = wz
            if i == 0:
                seg.y = CELL_SIZE * 0.35
                seg.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
                seg.color = color.rgb(0, 200, 50)
            else:
                seg.y = CELL_SIZE * 0.3
                seg.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85)
                shade = max(0, 180 - i * 3)
                seg.color = color.rgb(0, shade, 30)


game = SnakeGame()
app.run()
