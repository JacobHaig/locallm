from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

class SnakeSegment(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.green,
            scale=(0.9, 0.9, 0.9),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )

class Food(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.red,
            scale=(0.85, 0.85, 0.85),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )
        self.bob_time = 0

    def update(self):
        self.bob_time += time.dt * 3
        self.y = 0.5 + abs(sin(self.bob_time)) * 0.3
        self.rotation_y += time.dt * 90

class Game:
    def __init__(self):
        self.entities = []
        self.setup()

    def setup(self):
        self.clear_all()

        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START

        self.snake_cells = []
        self.snake_segments = []
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.food = None

        self.build_board()
        self.build_walls()
        self.init_snake()
        self.spawn_food()
        self.update_score_text()

    def clear_all(self):
        for e in self.entities:
            if e:
                destroy(e)
        self.entities.clear()

    def build_board(self):
        board = Entity(
            model='cube',
            texture='white_cube',
            color=color.rgb(34, 85, 34),
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            shader=lit_with_shadows_shader
        )
        self.entities.append(board)

        for i in range(GRID_SIZE + 1):
            offset = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
            line_h = Entity(
                model='cube',
                color=color.rgb(50, 110, 50),
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, offset)
            )
            line_v = Entity(
                model='cube',
                color=color.rgb(50, 110, 50),
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(offset, 0.01, 0)
            )
            self.entities.append(line_h)
            self.entities.append(line_v)

    def build_walls(self):
        wall_color = color.rgb(80, 80, 80)
        half = GRID_SIZE * CELL_SIZE / 2
        wall_h = 0.6
        wall_t = 0.3

        walls = [
            ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
            ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ]
        for pos, sc in walls:
            w = Entity(
                model='cube',
                color=wall_color,
                position=pos,
                scale=sc,
                shader=lit_with_shadows_shader
            )
            self.entities.append(w)

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.45, wz)

    def init_snake(self):
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            gx = start_x - i
            self.snake_cells.append((gx, start_z))
            seg = SnakeSegment(position=self.grid_to_world(gx, start_z))
            self.snake_segments.append(seg)
            self.entities.append(seg)

        head = self.snake_segments[0]
        head.color = color.rgb(0, 200, 0)
        head.scale = (0.95, 0.95, 0.95)

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        self.food = Food(position=self.grid_to_world(pos[0], pos[1]))
        self.entities.append(self.food)

    def update_score_text(self):
        if hasattr(self, 'score_text') and self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )
        self.entities.append(self.score_text)

    def end_game(self):
        self.game_over = True
        if hasattr(self, 'game_over_text') and self.game_over_text:
            destroy(self.game_over_text)
        self.game_over_text = Text(
            text=f'GAME OVER\nScore: {self.score}\n\nPress R to restart',
            position=(0, 0),
            anchor='center',
            scale=2.5,
            color=color.red,
            origin=(0, 0)
        )
        self.entities.append(self.game_over_text)

    def move_snake(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake_cells[0]
        new_head = (head[0] + self.direction.x, head[2] + self.direction.z)

        nx, nz = new_head

        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake_cells[1:]:
            self.end_game()
            return

        ate = (new_head == (self.food.x_cell, self.food.z_cell)) if self.food and hasattr(self.food, 'x_cell') else False

        if self.food:
            food_world = self.grid_to_world(*self.food_cell)
            if abs(nx - self.food_cell[0]) < 0.5 and abs(nz - self.food_cell[1]) < 0.5:
                ate = True

        self.snake_cells.insert(0, new_head)

        new_seg = SnakeSegment(position=self.grid_to_world(new_head[0], new_head[1]))
        new_seg.color = color.rgb(0, 200, 0)
        new_seg.scale = (0.95, 0.95, 0.95)
        self.snake_segments.insert(0, new_seg)
        self.entities.append(new_seg)

        if not ate:
            old_seg = self.snake_segments.pop()
            destroy(old_seg)
            if old_seg in self.entities:
                self.entities.remove(old_seg)
        else:
            self.score += 1
            self.move_interval = max(SPEED_MIN, self.move_interval - SPEED_INCREMENT)
            self.update_score_text()
            if self.food:
                destroy(self.food)
                if self.food in self.entities:
                    self.entities.remove(self.food)
                self.food = None
            self.spawn_food()

        for i, seg in enumerate(self.snake_segments):
            seg.position = self.grid_to_world(self.snake_cells[i][0], self.snake_cells[i][1])
            if i == 0:
                seg.color = color.rgb(0, 200, 0)
            else:
                brightness = max(80, 200 - i * 5)
                seg.color = color.rgb(0, brightness, 0)

    def set_direction(self, new_dir):
        if self.game_over:
            return
        opposite = self.direction * -1
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.move_snake()

game = Game()

def store_food_cell():
    original_spawn = game.spawn_food
    def new_spawn():
        occupied = set(game.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            game.end_game()
            return
        pos = random.choice(free)
        game.food_cell = pos
        game.food = Food(position=game.grid_to_world(pos[0], pos[1]))
        game.entities.append(game.food)
    game.spawn_food = new_spawn
    game.spawn_food()

store_food_cell()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Direction.up)
    elif key in ('down arrow', 's'):
        game.set_direction(Direction.down)
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction.left)
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction.right)
    elif key == 'r':
        game.setup()
        game.spawn_food()

app.run()
