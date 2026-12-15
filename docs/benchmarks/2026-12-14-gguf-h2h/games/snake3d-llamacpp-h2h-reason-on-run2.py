from ursina import *
import random


class SnakeGame(Entity):
    GRID = 20
    WALL_HEIGHT = 1.0

    def __init__(self):
        super().__init__()
        self.build_board()
        self.new_game()

    # ---------- setup ----------
    def build_board(self):
        # ground
        Entity(
            model='plane', scale=(self.GRID, 1, self.GRID),
            texture='white_cube', texture_scale=(self.GRID, self.GRID),
            color=color.from_hex('#2a5d2a'), double_sided=True
        )
        # grid lines (checkerboard feel with a subtle grid texture)
        for i in range(self.GRID + 1):
            pos = i - self.GRID / 2
            Entity(model='plane', scale=(self.GRID, 1, 0.03), position=(0, 0.01, pos),
                   color=color.rgba(255, 255, 255, 40), double_sided=True)
            Entity(model='plane', scale=(0.03, 1, self.GRID), position=(pos, 0.01, 0),
                   color=color.rgba(255, 255, 255, 40), double_sided=True)
        # walls
        wall_color = color.from_hex('#8b5a2b')
        for pos, scale in [
            ((0, self.WALL_HEIGHT / 2, -self.GRID / 2 - 0.5), (self.GRID + 2, self.WALL_HEIGHT, 1)),
            ((0, self.WALL_HEIGHT / 2, self.GRID / 2 + 0.5), (self.GRID + 2, self.WALL_HEIGHT, 1)),
            ((-self.GRID / 2 - 0.5, self.WALL_HEIGHT / 2, 0), (1, self.WALL_HEIGHT, self.GRID + 2)),
            ((self.GRID / 2 + 0.5, self.WALL_HEIGHT / 2, 0), (1, self.WALL_HEIGHT, self.GRID + 2)),
        ]:
            Entity(model='cube', scale=scale, position=pos, color=wall_color, collider='box')

    def new_game(self):
        # clear dynamic objects
        for e in getattr(self, 'dynamic', []):
            destroy(e)
        self.dynamic = []

        # snake starts in the middle, length 3, heading -z
        mid = self.GRID // 2
        self.snake = [(mid, mid), (mid, mid + 1), (mid, mid + 2)]  # head first
        self.direction = Vec3(0, 0, -1)
        self.next_direction = self.direction
        self.score = 0
        self.move_interval = 0.22
        self.move_timer = 0.0
        self.game_over = False

        # snake models
        self.models = []
        for i, cell in enumerate(self.snake):
            m = Entity(
                model='cube', scale=(0.9, 0.9, 0.9),
                position=self.to_world(cell),
                color=color.lime if i == 0 else color.from_hex('#1f8f1f')
            )
            self.models.append(m)
            self.dynamic.append(m)

        # food
        self.spawn_food()

        # HUD
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.status_text = Text(text='', position=(-0.35, 0.05), scale=2, color=color.red)
        self.dynamic.extend([self.score_text, self.status_text])
        self.update_hud()

    # ---------- helpers ----------
    def to_world(self, cell):
        x, z = cell
        return Vec3(x - self.GRID / 2 + 0.5, 0.5, z - self.GRID / 2 + 0.5)

    def occupied_cells(self):
        return set(self.snake)

    def spawn_food(self):
        free = [(x, z)
                for x in range(self.GRID)
                for z in range(self.GRID)
                if (x, z) not in self.occupied_cells()]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_cell = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.8, color=color.red,
                               position=self.to_world(self.food_cell))
            self.dynamic.append(self.food)
        else:
            self.food.position = self.to_world(self.food_cell)

    def update_hud(self):
        self.score_text.text = f'Score: {self.score}   Speed: {1 / self.move_interval:.1f}'

    def end_game(self, message):
        self.game_over = True
        self.status_text.text = message + '\nPress R to restart'

    # ---------- input ----------
    def set_direction(self, d):
        # ignore 180-degree turns
        if d.x == -self.direction.x and d.z == -self.direction.z:
            return
        if d == self.direction:
            return
        self.next_direction = d

    def on_key_press(self, key, modifier):
        if key in ('up', 'w'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('down', 's'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('left', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right', 'd'):
            self.set_direction(Vec3(1, 0, 0))
        elif key == 'r':
            self.new_game()

    # ---------- game loop ----------
    def update(self):
        # animate food a little
        if self.food and not self.game_over:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.25

        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))
        hx, hz = new_head

        # wall collision
        if not (0 <= hx < self.GRID and 0 <= hz < self.GRID):
            self.end_game('GAME OVER')
            return

        eating = (new_head == self.food_cell)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game('GAME OVER')
            return

        # move: insert new head
        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            self.move_interval = max(0.07, self.move_interval * 0.96)  # speed up
            self.update_hud()
            # grow: add a model at the tail position, respawn food
            tail_cell = self.snake[-1]
            m = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=self.to_world(tail_cell),
                       color=color.from_hex('#1f8f1f'))
            self.models.append(m)
            self.dynamic.append(m)
            self.spawn_food()
        else:
            self.snake.pop()

        # sync models to snake
        for i, m in enumerate(self.models):
            m.position = self.to_world(self.snake[i])
        self.models[0].color = color.lime


if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'
    EditorCamera.disable()

    camera.position = (0, 20, 18)
    camera.look_at(Vec3(0, 0, 0))
    camera.fov = 55

    AmbientLight(color=color.rgba(120, 120, 120))
    DirectionalLight(position=(10, 20, 5), shadows=True)

    Sky(color=color.from_hex('#0b1a33'))

    game = SnakeGame()

    app.run()
