from ursina import *
import random

GRID = 20
START_SPEED = 5.0      # steps per second
SPEED_INCREASE = 0.15  # extra steps per second per food
MAX_SPEED = 15.0

def cell_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)

class SnakeGame(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        window.title = '3D Snake - Ursina'
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # Camera looking down at an angle
        Camera(position=(0, 22, 20), rotation=(50, 0, 0))

        # Board
        Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.from_hex('#2e5e2e'),
               y=0, double_sided=True)

        # Walls
        wall_color = color.gray
        t = 0.5
        h = 1.0
        Entity(model='cube', scale=(GRID + 2 * t, h, t), origin_y=-0.5,
               position=(0, 0, -GRID / 2 - t / 2), color=wall_color)
        Entity(model='cube', scale=(GRID + 2 * t, h, t), origin_y=-0.5,
               position=(0, 0, GRID / 2 + t / 2), color=wall_color)
        Entity(model='cube', scale=(t, h, GRID), origin_y=-0.5,
               position=(-GRID / 2 - t / 2, 0, 0), color=wall_color)
        Entity(model='cube', scale=(t, h, GRID), origin_y=-0.5,
               position=(GRID / 2 + t / 2, 0, 0), color=wall_color)

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2,
                               color=color.white, origin=(-0.5, 0.5))
        self.game_over_text = Text(text='', position=(0, 0), scale=3,
                                   color=color.red, origin=(0, 0), enabled=False)

        self.snake_meshes = []
        self.food = None
        self.reset()

    def reset(self):
        # Clear old snake
        for m in self.snake_meshes:
            destroy(m)
        self.snake_meshes = []
        if self.food:
            destroy(self.food)
            self.food = None

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec3(1, 0, 0)
        self.next_direction = self.direction
        self.score = 0
        self.speed = START_SPEED
        self.game_over = False
        self.timer = 0.0
        self.game_over_text.enabled = False

        for cell in self.snake:
            self.add_segment(cell)
        self.spawn_food()
        self.update_score()

    def add_segment(self, cell):
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     position=cell_pos(cell),
                     color=color.lime if len(self.snake_meshes) == 0 else color.green)
        self.snake_meshes.append(seg)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game(True)
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                           position=cell_pos(self.food_cell) + Vec3(0, 0.15, 0),
                           color=color.red, rotation=(0, 45, 0))

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self, won=False):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!\nPress R to restart' if won else 'GAME OVER\nPress R to restart'
        self.game_over_text.enabled = True

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x),
                    head[1] + int(self.direction.z))

        # Wall collision
        x, z = new_head
        if x < 0 or x >= GRID or z < 0 or z >= GRID:
            self.end_game()
            return

        # Self collision (tail will move away unless we just ate)
        body = self.snake[:-1] if new_head != self.food_cell else self.snake
        if new_head in body:
            self.end_game()
            return

        self.snake.insert(0, new_head)
        self.snake_meshes.insert(0, deep_copy(self.snake_meshes[1]))

        if new_head == self.food_cell:
            self.score += 1
            self.speed = min(MAX_SPEED, self.speed + SPEED_INCREASE)
            self.update_score()
            self.spawn_food()
        else:
            tail = self.snake.pop()
            destroy(self.snake_meshes.pop())

        # Update positions
        for seg, cell in zip(self.snake_meshes, self.snake):
            seg.position = cell_pos(cell)
            seg.color = color.lime if seg == self.snake_meshes[0] else color.green

    def update(self):
        time.sleep(0)  # no-op placeholder

        if time.paused:
            return

        if held_keys['r']:
            self.reset()
            return

        # Input
        if not self.game_over:
            if held_keys['up arrow'] or held_keys['w']:
                candidate = Vec3(0, 0, -1)
            elif held_keys['down arrow'] or held_keys['s']:
                candidate = Vec3(0, 0, 1)
            elif held_keys['left arrow'] or held_keys['a']:
                candidate = Vec3(-1, 0, 0)
            elif held_keys['right arrow'] or held_keys['d']:
                candidate = Vec3(1, 0, 0)
            else:
                candidate = None

            if candidate is not None:
                # Disallow 180-degree reversal
                if candidate.dot(self.direction) != -1:
                    self.next_direction = candidate

            # Food spin animation
            if self.food:
                self.food.rotation_y += time.dt * 90

            # Steady movement
            self.timer += time.dt
            step_interval = 1.0 / self.speed
            while self.timer >= step_interval and not self.game_over:
                self.timer -= step_interval
                self.step()


if __name__ == '__main__':
    app = Ursina()
    SnakeGame()
    app.run()
