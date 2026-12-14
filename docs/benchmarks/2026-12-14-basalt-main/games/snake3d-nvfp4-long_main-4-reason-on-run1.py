from ursina import *
import random

GRID_SIZE = 20


def world_pos(cell):
    """Convert a grid cell (col, row) to a world position."""
    x = cell[0] - (GRID_SIZE - 1) / 2
    z = cell[1] - (GRID_SIZE - 1) / 2
    return Vec3(x, 0.5, z)


OPPOSITES = {
    (1, 0): (-1, 0),
    (-1, 0): (1, 0),
    (0, 1): (0, -1),
    (0, -1): (0, 1),
}


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.title_text = Text(text='3D SNAKE', position=(0, 0.45),
                               scale=2, color=color.yellow, origin=(0, 0))
        self.hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                              position=(-0.85, -0.45), scale=1.1,
                              color=color.white)
        self.message_text = Text(text='', position=(0, 0.05), scale=3,
                                 color=color.red, origin=(0, 0))

        self.snake_entities = []
        self.food = None
        self.reset()

    # ---------- board ----------
    def build_board(self):
        Entity(model='plane', scale=GRID_SIZE, position=(0, 0, 0),
               color=color.rgb(30, 90, 40))
        wall_color = color.rgb(90, 60, 30)
        t = 0.5
        half = GRID_SIZE / 2 + t / 2
        Entity(model='cube', position=(0, 0.5, -half),
               scale=(GRID_SIZE + 2 * t, 1, t), color=wall_color)
        Entity(model='cube', position=(0, 0.5, half),
               scale=(GRID_SIZE + 2 * t, 1, t), color=wall_color)
        Entity(model='cube', position=(-half, 0.5, 0),
               scale=(t, 1, GRID_SIZE), color=wall_color)
        Entity(model='cube', position=(half, 0.5, 0),
               scale=(t, 1, GRID_SIZE), color=wall_color)

    # ---------- game state ----------
    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_dir = None
        self.score = 0
        self.game_over = False
        self.step_interval = 0.22
        self.step_timer = 0.0

        self.score_text.text = 'Score: 0'
        self.message_text.text = ''

        for i, cell in enumerate(self.snake):
            col = color.lime if i == 0 else color.green
            e = Entity(model='cube', position=world_pos(cell),
                       scale=0.9, color=col)
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE)
                for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free:
            self.end_game('YOU WIN! Press R to play again')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', position=world_pos(self.food_cell),
                           scale=0.8, color=color.red)

    def end_game(self, message):
        self.game_over = True
        self.message_text.text = message + '\nPress R to restart'

    # ---------- input ----------
    def handle_input(self):
        new_dir = None
        if held_keys['arrow up'] or held_keys['w']:
            new_dir = (0, 1)
        elif held_keys['arrow down'] or held_keys['s']:
            new_dir = (0, -1)
        elif held_keys['arrow left'] or held_keys['a']:
            new_dir = (-1, 0)
        elif held_keys['arrow right'] or held_keys['d']:
            new_dir = (1, 0)

        if new_dir and new_dir != OPPOSITES[self.direction]:
            self.pending_dir = new_dir

    # ---------- stepping ----------
    def step(self):
        if self.pending_dir:
            self.direction = self.pending_dir
            self.pending_dir = None

        dx, dz = self.direction
        hx, hz = self.snake[0]
        new_head = (hx + dx, hz + dz)

        # wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game('GAME OVER - you hit a wall!')
            return

        eating = (new_head == self.food_cell)
        body_to_check = self.snake if eating else self.snake[:-1]

        # self collision
        if new_head in body_to_check:
            self.end_game('GAME OVER - you hit yourself!')
            return

        self.snake.insert(0, new_head)
        head_entity = Entity(model='cube', position=world_pos(new_head),
                             scale=0.9, color=color.lime)
        self.snake_entities.insert(0, head_entity)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
            # gradually increase speed
            self.step_interval = max(0.07, self.step_interval - 0.008)
        else:
            self.snake.pop()
            old = self.snake_entities.pop()
            destroy(old)

        # sync entity positions
        for e, cell in zip(self.snake_entities, self.snake):
            e.x = world_pos(cell).x
            e.z = world_pos(cell).z

    # ---------- main loop ----------
    def update(self):
        if held_keys['r']:
            self.reset()
            return

        if self.food and not self.game_over:
            self.food.y = 0.5 + abs(sin(time.time() * 5)) * 0.25
            self.food.rotation_y += time.dt * 120

        if self.game_over:
            return

        self.handle_input()

        self.step_timer -= time.dt
        if self.step_timer <= 0:
            self.step_timer = self.step_interval
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    sky.color = color.rgb(20, 20, 40)

    camera.position = Vec3(0, 20, -16)
    camera.look_at(Vec3(0, 0, 0))

    game = SnakeGame()

    app.run()


if __name__ == '__main__':
    main()
