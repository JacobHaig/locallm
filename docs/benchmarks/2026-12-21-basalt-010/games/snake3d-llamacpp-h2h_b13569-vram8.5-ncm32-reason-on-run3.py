from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID = 20
CELL = 1.0


class SnakeGame:
    def __init__(self):
        self.window = window
        self.reset()
        self.setup_scene()

    # ---------- setup ----------
    def setup_scene(self):
        camera.position = (0, 22, -20)
        camera.rotation = (50, 0, 0)

        # board floor
        self.floor = Entity(
            model='plane', scale=GRID, texture='white_cube',
            color=color.from_hex('#2e5d34'), y=-0.5
        )
        # grid lines
        for i in range(GRID + 1):
            x = -GRID / 2 + i
            Entity(model='line', scale=(0.02, 0.01, GRID),
                   position=(x, -0.48, 0), color=color.dark_gray)
            Entity(model='line', scale=(GRID, 0.01, 0.02),
                   position=(0, -0.48, -GRID / 2 + i), color=color.dark_gray)

        # walls
        wall_color = color.gray
        h = 0.6
        Entity(model='cube', scale=(GRID + 1, h, 0.5), y=h / 2 - 0.5,
               z=-GRID / 2 - 0.25, color=wall_color)
        Entity(model='cube', scale=(GRID + 1, h, 0.5), y=h / 2 - 0.5,
               z=GRID / 2 + 0.25, color=wall_color)
        Entity(model='cube', scale=(0.5, h, GRID + 1), y=h / 2 - 0.5,
               x=-GRID / 2 - 0.25, color=wall_color)
        Entity(model='cube', scale=(0.5, h, GRID + 1), y=h / 2 - 0.5,
               x=GRID / 2 + 0.25, color=wall_color)

        # score text
        self.score_text = Text(text='', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.message_text = Text(text='', position=(-0.35, -0.05),
                                 scale=2, color=color.red)

        # snake visuals
        self.snake_entities = []
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           y=0)

    # ---------- game state ----------
    def reset(self):
        self.snake = [(GRID // 2 + i, GRID // 2) for i in range(3)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.move_interval = 0.25
        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if free:
            self.food.position = self.cell_to_world(random.choice(free))
        else:
            self.win()

    @staticmethod
    def cell_to_world(cell):
        x, z = cell
        return Vec3(x - GRID / 2 + 0.5, 0, z - GRID / 2 + 0.5)

    def win(self):
        self.game_over = True
        self.message_text.text = 'YOU WIN!\nPress R to restart'
        self.message_text.color = color.green

    def die(self):
        self.game_over = True
        self.message_text.text = 'GAME OVER\nPress R to restart'
        self.message_text.color = color.red

    # ---------- input ----------
    def get_input_direction(self):
        keys = held_keys
        if keys.left_arrow or keys.a:
            return (-1, 0)
        if keys.right_arrow or keys.d:
            return (1, 0)
        if keys.up_arrow or keys.w:
            return (0, 1)
        if keys.down_arrow or keys.s:
            return (0, -1)
        return None

    # ---------- logic ----------
    def step(self):
        # direction can't reverse
        new_dir = self.get_input_direction()
        if new_dir is not None:
            if (new_dir[0] != -self.direction[0] or
                    new_dir[1] != -self.direction[1]):
                self.pending_direction = new_dir
        self.direction = self.pending_direction

        head_x, head_z = self.snake[-1]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        # wall collision
        nx, nz = new_head
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        # self collision (tail will move away unless growing)
        body = self.snake[:-1] if new_head != self.food.position_cell else self.snake
        if new_head in body:
            self.die()
            return

        self.snake.append(new_head)
        self.food.position_cell = new_head

        if new_head == self.food.position_cell:
            self.score += 10
            self.score_text.text = f'Score: {self.score}'
            # speed up gradually
            self.move_interval = max(0.08, 0.25 - self.score * 0.002)
            self.spawn_food()
            self.spawn_food()
        else:
            self.snake.pop(0)

        self.refresh_visuals()

    def refresh_visuals(self):
        # rebuild snake meshes
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, cell in enumerate(self.snake):
            is_head = (i == len(self.snake) - 1)
            e = Entity(
                model='cube',
                scale=0.9,
                position=self.cell_to_world(cell),
                y=0.05,
                color=color.lime if is_head else color.green
            )
            self.snake_entities.append(e)

    # ---------- main update ----------
    def update(self):
        dt = time.dt
        if self.game_over:
            if held_keys['r']:
                self.message_text.text = ''
                self.score_text.text = ''
                self.reset()
                self.refresh_visuals()
            return

        self.move_timer += dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()


if __name__ == '__main__':
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False
    game = SnakeGame()
    game.score_text.text = 'Score: 0'
    game.food.position_cell = None
    game.spawn_food()
    game.refresh_visuals()

    def input(key):
        pass

    app.run()
