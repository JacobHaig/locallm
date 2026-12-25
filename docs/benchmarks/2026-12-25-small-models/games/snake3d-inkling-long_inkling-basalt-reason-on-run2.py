from ursina import Ursina, Entity, Text, camera, window, color
import random
import math

GRID = 20
CENTER = (GRID - 1) / 2

app = Ursina()
window.title = '3D Snake'


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.base_speed = 7.0
        self.max_speed = 18.0
        self.speed = self.base_speed
        self.eaten = 0
        self.score = 0
        self.step_time_left = 0.0
        self.pulse = 0.0
        self.game_over = False
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.snake = []
        self.food = (0, 0)

        self._create_board()
        try:
            camera.position = (0, 24, -18)
            camera.look_at(self.board)
        except AttributeError:
            camera.position = (0, 24, -18)
            camera.rotation_x = 55

        self.score_text = Text(
            text='Score: 0',
            position=(-0.92, 0.90),
            scale=2.2,
            color=color.white
        )
        self.help_text = Text(
            text='Arrows / WASD steer   |   R restart',
            position=(-0.92, -0.88),
            scale=1.4,
            color=color.gray
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=4,
            color=color.yellow,
            visible=False
        )

        self.segments = []
        for _ in range(GRID * GRID):
            seg = Entity(
                model='cube',
                scale=(0.82, 0.82, 0.82),
                color=color.green,
                position=(0, 0.42, 0),
                visible=False
            )
            self.segments.append(seg)

        self.food_entity = Entity(
            model='cube',
            scale=(0.68, 0.68, 0.68),
            color=color.red,
            position=(0, 0.42, 0)
        )

        self.reset()

    def _create_board(self):
        self.board = Entity(
            model='plane',
            scale=(GRID, 1, GRID),
            color=color.black,
            position=(0, 0, 0)
        )

        for i in range(GRID + 1):
            c = i - GRID / 2
            Entity(
                model='cube',
                scale=(0.05, 0.04, GRID),
                position=(c, 0.02, 0),
                color=color.gray
            )
            Entity(
                model='cube',
                scale=(GRID, 0.04, 0.05),
                position=(0, 0.02, c),
                color=color.gray
            )

        wall_color = color.blue
        half = GRID / 2
        Entity(
            model='cube',
            scale=(GRID + 1.2, 1.0, 0.55),
            position=(0, 0.5, -half - 0.28),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(GRID + 1.2, 1.0, 0.55),
            position=(0, 0.5, half + 0.28),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(0.55, 1.0, GRID + 1.2),
            position=(-half - 0.28, 0.5, 0),
            color=wall_color
        )
        Entity(
            model='cube',
            scale=(0.55, 1.0, GRID + 1.2),
            position=(half + 0.28, 0.5, 0),
            color=wall_color
        )

    def cell_pos(self, cell):
        x, z = cell
        return (x - CENTER, 0.42, z - CENTER)

    def reset(self):
        self.score = 0
        self.eaten = 0
        self.speed = self.base_speed
        self.step_time_left = 0.0
        self.game_over = False
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.snake = [(9, 10), (8, 10), (7, 10)]
        self.game_over_text.visible = False
        self._spawn_food()
        self._sync_entities()
        self._update_score()

    def _spawn_food(self):
        occupied = set(self.snake)
        free = [
            (x, z)
            for x in range(GRID)
            for z in range(GRID)
            if (x, z) not in occupied
        ]
        if not free:
            self.food_entity.visible = False
            return False

        self.food = random.choice(free)
        self.food_entity.visible = True
        self.food_entity.position = self.cell_pos(self.food)
        return True

    def _sync_entities(self):
        for i, seg in enumerate(self.segments):
            if i < len(self.snake):
                seg.visible = True
                seg.position = self.cell_pos(self.snake[i])
                if i == 0:
                    seg.scale = (0.92, 0.92, 0.92)
                    seg.color = color.yellow
                else:
                    seg.scale = (0.82, 0.82, 0.82)
                    seg.color = color.green
            else:
                seg.visible = False

        if self.food_entity.visible:
            self.food_entity.position = self.cell_pos(self.food)

    def _update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def _end_game(self, title):
        if self.game_over:
            return
        self.game_over = True
        self.game_over_text.text = f'{title}\nPress R to restart'
        self.game_over_text.visible = True

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx = hx + self.direction[0]
        nz = hz + self.direction[1]

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self._end_game('GAME OVER')
            return

        body = set(self.snake[:-1])
        if (nx, nz) in body:
            self._end_game('GAME OVER')
            return

        eating = (nx, nz) == self.food
        self.snake.insert(0, (nx, nz))

        if eating:
            self.score += 10
            self.eaten += 1
            self.speed = min(self.max_speed, self.base_speed + self.eaten * 0.5)
            if not self._spawn_food():
                self._sync_entities()
                self._update_score()
                self._end_game('YOU WIN')
                return
        else:
            self.snake.pop()

        self._sync_entities()
        self._update_score()

    def input(self, key):
        k = key.lower()

        if k == 'r':
            self.reset()
            return

        if self.game_over:
            return

        new_dir = None
        if k in ('up', 'w'):
            new_dir = (0, 1)
        elif k in ('down', 's'):
            new_dir = (0, -1)
        elif k in ('left', 'a'):
            new_dir = (-1, 0)
        elif k in ('right', 'd'):
            new_dir = (1, 0)

        if new_dir is None:
            return

        if new_dir == (-self.next_direction[0], -self.next_direction[1]):
            return

        self.next_direction = new_dir

    def update(self, dt):
        self.pulse += dt

        if self.food_entity.visible:
            s = 0.68 + 0.08 * math.sin(self.pulse * 6)
            self.food_entity.scale = (s, s, s)

        if self.game_over:
            return

        self.step_time_left += dt
        step_time = 1.0 / self.speed

        while self.step_time_left >= step_time:
            self.step_time_left -= step_time
            self.step()
            if self.game_over:
                self.step_time_left = 0.0
                return


game = SnakeGame()
app.run()
