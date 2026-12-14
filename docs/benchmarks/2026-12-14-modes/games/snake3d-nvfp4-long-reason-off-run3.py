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
DEAD_COLOR = color.rgb(100, 50, 50)

BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.move_interval = 1.0 / BASE_SPEED
        self.snake_entities = []
        self.board_entities = []
        self.wall_entities = []
        self.setup_board()
        self.setup_ui()
        self.reset_game()

    def setup_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_cull=True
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

        half = GRID_SIZE * CELL_SIZE / 2
        wall_height = 0.5
        wall_thickness = 0.3

        walls = [
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ]

        for pos, scale in walls:
            w = Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=WALL_COLOR,
                shader=lit_with_shadows_shader
            )
            self.wall_entities.append(w)

    def setup_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )
        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.gray
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=3,
            color=color.red,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )
        self.restart_text = Text(
            text='',
            position=(0, -0.08),
            scale=2,
            color=color.yellow,
            origin=(0, 0),
            anchor_v='center',
            anchor_h='center'
        )

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_interval = 1.0 / BASE_SPEED
        self.move_timer = 0.0

        self.score_text.text = 'Score: 0'
        self.speed_text.text = ''
        self.game_over_text.text = ''
        self.restart_text.text = ''

        for seg in self.snake:
            self.add_snake_segment(seg)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.3, wz)

    def add_snake_segment(self, grid_pos, is_head=False):
        world_pos = self.grid_to_world(*grid_pos)
        seg = Entity(
            model='cube',
            position=world_pos,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.6, CELL_SIZE * 0.9),
            color=SNAKE_COLOR if not is_head else color.rgb(0, 220, 0),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(seg)
        return seg

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.win()
            return

        self.food = random.choice(free_cells)
        world_pos = self.grid_to_world(*self.food)

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=(world_pos[0], 0.4, world_pos[2]),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )
        self.food.rotation_speed = 90

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.restart_text.text = 'Press R to restart'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = DEAD_COLOR

    def update(self):
        if self.food_entity:
            self.food_entity.rotation_y += time.dt * self.food_entity.rotation_speed
            self.food_entity.y = 0.4 + sin(time.time() * 3) * 0.1

        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_y = self.snake[-1]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        new_pos = (new_x, new_y)

        # Self collision (check against all except tail which will move)
        if new_pos in self.snake[:-1]:
            self.end_game()
            return

        # Move snake
        self.snake.append(new_pos)

        # Check food
        if new_pos == self.food:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.add_snake_segment(new_pos, is_head=False)

            # Speed increase
            speed = min(BASE_SPEED + self.score * SPEED_INCREMENT, MAX_SPEED)
            self.move_interval = 1.0 / speed
            self.speed_text.text = f'Speed: {speed:.1f}'

            self.spawn_food()
        else:
            # Remove tail
            old_tail = self.snake.pop(0)
            if self.snake_entities:
                destroy(self.snake_entities[0])
                self.snake_entities.pop(0)
            self.add_snake_segment(new_pos, is_head=False)

        # Update head color
        if self.snake_entities:
            self.snake_entities[-1].color = color.rgb(0, 220, 0)
            if len(self.snake_entities) > 1:
                self.snake_entities[-2].color = SNAKE_COLOR

    def set_direction(self, new_dir):
        if self.game_over:
            return
        dx, dy = new_dir
        cdx, cdy = self.direction
        # Prevent reversing
        if dx == -cdx and dy == -cdy:
            return
        self.next_direction = new_dir

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset_game()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))

# Setup scene
EditorCamera(active=False)
Camera(
    position=(0, 22, -18),
    rotation=(50, 0, 0),
    fov=60
)

DirectionalLight(position=(5, 10, -5), shadows=True)
AmbientLight(color=color.rgb(60, 60, 80), intensity=1)

game = Game()

app.run()
