from ursina import *
import random

GRID = 20
WALL_COLOR = color.gray
SNAKE_COLOR = color.green
FOOD_COLOR = color.red


class SnakeGame(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.window.title = '3D Snake'
        self.world_center = Entity(parent=camera.ui, model='quad',
                                   scale=(1.05, 1.05), color=color.black,
                                   position=z=10)

        # Camera looking down at an angle
        Camera.position = (0, 22, -20)
        Camera.rotation = (48, 0, 0)

        # Floor
        Entity(model='plane', scale=(GRID, 1, GRID), color=color.dark_gray,
               y=-0.5, texture='white_cube', texture_scale=(GRID, GRID))

        # Checkerboard cells for clarity
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    Entity(model='plane', scale=(1, 1, 1),
                           position=self.cell_to_pos((x, z)) + Vec3(0, 0.01, 0),
                           color=color.gray)

        # Walls
        self.make_walls()

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.speed_text = Text(text='', position=(-0.85, 0.38),
                               scale=1.2, color=color.light_gray)
        self.game_over_text = Text(text='', position=(0, 0), origin=(0, 0),
                                   scale=3, color=color.red)

        self.reset_game()

    def make_walls(self):
        h = 0.75
        t = 0.25
        for pos, scale in [
            ((0, h / 2 - 0.5, GRID / 2 + t / 2), (GRID + 2 * t, h, t)),
            ((0, h / 2 - 0.5, -GRID / 2 - t / 2), (GRID + 2 * t, h, t)),
            ((GRID / 2 + t / 2, h / 2 - 0.5, 0), (t, h, GRID)),
            ((-GRID / 2 - t / 2, h / 2 - 0.5, 0), (t, h, GRID)),
        ]:
            Entity(model='cube', position=pos, scale=scale, color=WALL_COLOR)

    def cell_to_pos(self, cell):
        x, z = cell
        return Vec3(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5)

    def reset_game(self):
        # Clear previous snake / food
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
        self.food = None

        self.game_over = False
        self.score = 0
        self.interval = 0.25
        self.timer = 0.0

        start = (GRID // 2, GRID // 2)
        self.snake = [start, (start[0] - 1, start[1]), (start[0] - 2, start[1])]
        self.direction = Vec3(1, 0, 0)
        self.pending_dir = self.direction
        self.grow_pending = 0

        for cell in self.snake:
            e = Entity(model='cube', scale=0.9, color=SNAKE_COLOR,
                       position=self.cell_to_pos(cell))
            self.snake_entities.append(e)

        self.game_over_text.text = ''
        self.update_score_text()
        self.spawn_food()

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {1.0 / self.interval:.1f} steps/s'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game('You win! You filled the board!')
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food = Entity(model='cube', scale=0.8, color=FOOD_COLOR,
                           position=self.cell_to_pos(cell) + Vec3(0, 0.1, 0))

    def end_game(self, reason):
        self.game_over = True
        self.game_over_text.text = f'Game Over!\n{reason}\nScore: {self.score}\nPress R to restart'

    def on_key_press(self, key, modifier):
        if self.game_over:
            if key in (KEY.R,):
                self.reset_game()
            return

        new_dir = None
        if key in (KEY.up, KEY.w):
            new_dir = Vec3(0, 0, 1)
        elif key in (KEY.down, KEY.s):
            new_dir = Vec3(0, 0, -1)
        elif key in (KEY.left, KEY.a):
            new_dir = Vec3(-1, 0, 0)
        elif key in (KEY.right, KEY.d):
            new_dir = Vec3(1, 0, 0)

        if new_dir and new_dir != -self.direction:
            self.pending_dir = new_dir

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game('You hit a wall!')
            return

        # Self collision (tail will move away unless growing)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game('You hit yourself!')
            return

        # Move snake
        self.snake.insert(0, new_head)
        head_entity = Entity(model='cube', scale=0.9,
                             color=color.lime,
                             position=self.cell_to_pos(new_head))
        self.snake_entities.insert(0, head_entity)

        ate = (new_head == self.food_cell)
        if ate:
            self.score += 1
            self.grow_pending += 1
            self.interval = max(0.07, self.interval - 0.008)
            destroy(self.food)
            self.food = None
            self.update_score_text()
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
            # Highlight the tail as the newest segment
            self.snake_entities[-1].color = SNAKE_COLOR
            self.snake_entities[0].color = color.lime
        else:
            destroy(self.snake.pop())
            destroy(self.snake_entities.pop())
            self.snake_entities[0].color = color.lime

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        while self.timer >= self.interval:
            self.timer -= self.interval
            self.step()
            if self.game_over:
                break


if __name__ == '__main__':
    SnakeGame().run()
