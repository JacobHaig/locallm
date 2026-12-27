import random
from ursina import *

GRID = 20
CELL = 1.0

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.window.title = "3D Snake"

        # Camera looking down at an angle
        camera.position = (0, 22, 22)
        camera.look_at((0, 0, 0))
        camera.rotation = (0, 0, 0)

        # Board base
        board = Entity(parent=camera, model="cube", scale=(GRID, 1, GRID),
                       position=(0, -0.5, 0), color=color.rgb(30, 30, 45))
        board.name = "board"

        # Border walls
        wall_color = color.rgb(120, 120, 140)
        for i in range(-GRID // 2 - 1, GRID // 2 + 1):
            Entity(model="cube", scale=(1, 1, 1), position=(i, 0.5, -GRID // 2 - 1), color=wall_color)
            Entity(model="cube", scale=(1, 1, 1), position=(i, 0.5, GRID // 2), color=wall_color)
            Entity(model="cube", scale=(1, 1, 1), position=(-GRID // 2 - 1, 0.5, i), color=wall_color)
            Entity(model="cube", scale=(1, 1, 1), position=(GRID // 2, 0.5, i), color=wall_color)

        # Grid dots / checker pattern (subtle)
        for x in range(-GRID // 2, GRID // 2):
            for z in range(-GRID // 2, GRID // 2):
                if (x + z) % 2 == 0:
                    Entity(model="cube", scale=(0.9, 0.1, 0.9),
                           position=(x, -0.45, z), color=color.rgb(45, 45, 65))

        self.score = 0
        self.game_over = False
        self.direction = (1, 0)  # (dx, dz)
        self.next_direction = (1, 0)
        self.timer = 0.0
        self.interval = 0.25

        self.score_text = Text("Score: 0", position=(0.35, 0.45), scale=1.2,
                               origin=(0, 0), color=color.white)
        self.info_text = Text("Arrow Keys / WASD to steer  |  R to restart",
                              position=(0.35, 0.38), scale=0.7, origin=(0, 0),
                              color=color.rgb(180, 180, 180))
        self.game_over_text = Text("", position=(0.5, 0.5), scale=2.0,
                                   origin=(0, 0), color=color.red, enabled=False)

        self.snake_positions = []
        self.snake_entities = []
        self.food_entity = None
        self.food_pos = None

        self.reset_game()

    def reset_game(self):
        # Remove old snake entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.score = 0
        self.game_over = False
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.timer = 0.0
        self.interval = 0.25
        self.game_over_text.enabled = False
        self.game_over_text.text = ""
        self.score_text.text = "Score: 0"

        start_x = -GRID // 2 + 2
        start_z = 0
        self.snake_positions = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
        for pos in self.snake_positions:
            self.add_segment(pos)

        self.spawn_food()

    def add_segment(self, pos):
        x, z = pos
        is_head = (pos == self.snake_positions[0])
        e = Entity(model="cube", scale=(0.9, 0.9, 0.9), position=(x, 0.5, z),
                   color=color.rgb(60, 220, 90) if is_head else color.rgb(40, 180, 70))
        self.snake_entities.insert(0, e)
        return e

    def spawn_food(self):
        free_cells = []
        occupied = set(self.snake_positions)
        for x in range(-GRID // 2, GRID // 2):
            for z in range(-GRID // 2, GRID // 2):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = "YOU WIN!"
            self.game_over_text.enabled = True
            return
        self.food_pos = random.choice(free_cells)
        x, z = self.food_pos
        self.food_entity = Entity(model="cube", scale=(0.8, 0.8, 0.8),
                                  position=(x, 0.5, z), color=color.rgb(230, 40, 40))
        # Make food pulse slightly via scale in update
        self.food_pulse = 0.0

    def set_direction(self, dx, dz):
        # Prevent reversing into itself
        if (dx, dz) == (-self.direction[0], -self.direction[1]) and len(self.snake_positions) > 1:
            return
        self.next_direction = (dx, dz)

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake_positions[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (-GRID // 2 <= new_head[0] < GRID // 2 and -GRID // 2 <= new_head[1] < GRID // 2):
            self.do_game_over("GAME OVER - Hit the wall!")
            return

        # Self collision
        if new_head in self.snake_positions:
            self.do_game_over("GAME OVER - Bit yourself!")
            return

        ate = (new_head == self.food_pos)

        self.snake_positions.insert(0, new_head)
        self.add_segment(new_head)

        if ate:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            # Speed increases gradually
            self.interval = max(0.08, 0.25 - self.score * 0.006)
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            self.spawn_food()
        else:
            # Remove tail
            tail_pos = self.snake_positions.pop()
            # snake_entities[0] is head, last is tail
            tail_entity = self.snake_entities.pop()
            destroy(tail_entity)

        # Update head color
        if self.snake_entities:
            self.snake_entities[0].color = color.rgb(60, 220, 90)

    def do_game_over(self, message):
        self.game_over = True
        self.game_over_text.text = message + "\nPress R to restart"
        self.game_over_text.enabled = True

    def update(self):
        if self.game_over:
            return

        # Food pulse animation
        if self.food_entity:
            self.food_pulse += dt * 4.0
            s = 0.8 + 0.1 * abs(sin(self.food_pulse))
            self.food_entity.scale = (s, s, s)

        self.timer += dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.move_snake()

    def input(self, key):
        if key == 'r':
            self.reset_game()
            return
        if self.game_over:
            return

        if key == 'right' or key == 'd':
            self.set_direction(1, 0)
        elif key == 'left' or key == 'a':
            self.set_direction(-1, 0)
        elif key == 'down' or key == 's':
            self.set_direction(0, 1)
        elif key == 'up' or key == 'w':
            self.set_direction(0, -1)

game = SnakeGame()
run()
