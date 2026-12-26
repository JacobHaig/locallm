import random
from ursina import Ursina, Entity, Camera, Text, Vec3, color

GRID = 20
CELL = 1.0
ORIGIN = -(GRID * CELL) / 2.0 + CELL / 2.0

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__(title='3D Snake')
        self.title = '3D Snake'
        self.score = 0
        self.game_over = False
        self.step_timer = 0.0
        self.step_interval = 0.25
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.snake = []
        self.segments = []
        self.food = None
        self.food_pos = None

        # Camera looking down at an angle
        Camera.position = Vec3(0, 18, 14)
        Camera.look_at(Vec3(0, 0, 0))
        Camera.rotation = Vec3(0, 0, 0)

        # Board
        for gx in range(GRID):
            for gz in range(GRID):
                x = ORIGIN + gx * CELL
                z = ORIGIN + gz * CELL
                tile = Entity(parent=self, model='cube', scale=(CELL * 0.95, 0.2, CELL * 0.95),
                              position=(x, -0.1, z), color=color.rgb(35, 55, 45))
                tile.rotation = Vec3(0, 0, 0)

        # Score / messages
        self.score_text = Text(text='Score: 0', position=(0.35, 0.45), scale=1.2,
                               origin=(0, 0), color=color.white)
        self.info_text = Text(text='Arrow Keys / WASD to steer  |  R to restart',
                              position=(0, -0.45), scale=0.7, origin=(0, 0), color=color.white)
        self.game_over_text = Text(text='', position=(0, 0.2), scale=2.0,
                                   origin=(0, 0), color=color.red)

        self.reset_game()

    def reset_game(self):
        self.score = 0
        self.game_over = False
        self.step_timer = 0.0
        self.step_interval = 0.25
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.game_over_text.text = ''
        self.score_text.text = 'Score: 0'

        for seg in self.segments:
            destroy(seg)
        self.segments = []
        for i, (gx, gz) in enumerate(self.snake):
            seg = Entity(parent=self, model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                         position=(ORIGIN + gx * CELL, 0.5, ORIGIN + gz * CELL),
                         color=color.rgb(60, 220, 90) if i == 0 else color.rgb(40, 180, 70))
            self.segments.append(seg)

        if self.food:
            destroy(self.food)
        self.spawn_food()

    def spawn_food(self):
        free_cells = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = 'YOU WIN!'
            return
        self.food_pos = random.choice(free_cells)
        gx, gz = self.food_pos
        self.food = Entity(parent=self, model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                           position=(ORIGIN + gx * CELL, 0.5, ORIGIN + gz * CELL),
                           color=color.rgb(230, 40, 40))

    def update(self):
        if input.is_down('r'):
            self.reset_game()
            return
        if self.game_over:
            return

        # Steering: arrows and WASD
        new_dir = None
        if input.is_down('right') or input.is_down('d'):
            new_dir = Vec3(1, 0, 0)
        elif input.is_down('left') or input.is_down('a'):
            new_dir = Vec3(-1, 0, 0)
        elif input.is_down('up') or input.is_down('w'):
            new_dir = Vec3(0, 0, -1)
        elif input.is_down('down') or input.is_down('s'):
            new_dir = Vec3(0, 0, 1)

        if new_dir is not None and new_dir != -self.direction:
            self.next_direction = new_dir

        self.step_timer += dt
        if self.step_timer >= self.step_interval:
            self.step_timer = 0.0
            self.move_snake()

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + int(self.direction.x), head_z + int(self.direction.z))

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.do_game_over()
            return
        # Self collision
        if new_head in self.snake:
            self.do_game_over()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.step_interval = max(0.08, 0.25 - self.score * 0.006)
            seg = Entity(parent=self, model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                         position=(ORIGIN + new_head[0] * CELL, 0.5, ORIGIN + new_head[1] * CELL),
                         color=color.rgb(40, 180, 70))
            self.segments.insert(0, seg)
            if self.food:
                destroy(self.food)
            self.spawn_food()
        else:
            self.snake.pop()
            # Move segment entities to match snake positions
            for i, (gx, gz) in enumerate(self.snake):
                self.segments[i].position = Vec3(ORIGIN + gx * CELL, 0.5, ORIGIN + gz * CELL)
                self.segments[i].color = color.rgb(60, 220, 90) if i == 0 else color.rgb(40, 180, 70)

    def do_game_over(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER!  Press R to restart'

SnakeGame()
