from ursina import *
import random

class SnakeGame(App):
    def __init__(self):
        super().__init__(title="3D Snake")
        window.color = color.rgb(20, 20, 30)
        camera.position = (10, 22, -12)
        camera.rotation = (35, 0, 0)

        self.grid_size = 20
        self.cell_size = 1.0
        self.snake = []
        self.direction = Vec3(1, 0, 0)
        self.food = None
        self.food_model = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.base_speed = 0.25
        self.speed = self.base_speed
        self.snake_models = []
        self.board = None
        self.score_text = None
        self.game_over_text = None
        self.wall_models = []

        self.setup_board()
        self.setup_walls()
        self.setup_ui()
        self.reset_game()

    def setup_board(self):
        self.board = Entity(
            model='square',
            position=(self.grid_size / 2 - 0.5, 0, self.grid_size / 2 - 0.5),
            scale=(self.grid_size, 1, self.grid_size),
            rotation=(90, 0, 0),
            color=color.rgb(30, 60, 30),
            texture=None
        )
        # Grid lines
        for i in range(self.grid_size + 1):
            Entity(
                model='cube',
                position=(i - 0.5, 0.01, self.grid_size / 2 - 0.5),
                scale=(0.02, 0.01, self.grid_size),
                color=color.rgb(50, 80, 50)
            )
            Entity(
                model='cube',
                position=(self.grid_size / 2 - 0.5, 0.01, i - 0.5),
                scale=(self.grid_size, 0.01, 0.02),
                color=color.rgb(50, 80, 50)
            )

    def setup_walls(self):
        wall_color = color.rgb(100, 100, 100)
        h = 0.5
        # Bottom wall (z = -1)
        Entity(model='cube', position=(self.grid_size / 2 - 0.5, h / 2, -1.5),
               scale=(self.grid_size + 1, h, 0.5), color=wall_color)
        # Top wall (z = grid_size)
        Entity(model='cube', position=(self.grid_size / 2 - 0.5, h / 2, self.grid_size - 0.5 + 1),
               scale=(self.grid_size + 1, h, 0.5), color=wall_color)
        # Left wall (x = -1)
        Entity(model='cube', position=(-1.5, h / 2, self.grid_size / 2 - 0.5),
               scale=(0.5, h, self.grid_size + 1), color=wall_color)
        # Right wall (x = grid_size)
        Entity(model='cube', position=(self.grid_size - 0.5 + 1, h / 2, self.grid_size / 2 - 0.5),
               scale=(0.5, h, self.grid_size + 1), color=wall_color)

    def setup_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0), scale=2,
                                   color=color.red, anchor_center=True)

    def reset_game(self):
        # Clear existing snake models
        for m in self.snake_models:
            destroy(m)
        self.snake_models = []
        if self.food_model:
            destroy(self.food_model)
            self.food_model = None

        self.snake = []
        start_x = self.grid_size // 2
        start_z = self.grid_size // 2
        self.snake = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]
        self.direction = Vec3(1, 0, 0)
        self.score = 0
        self.game_over = False
        self.speed = self.base_speed
        self.move_timer = 0.0
        self.game_over_text.text = ''
        self.score_text.text = 'Score: 0'

        self.spawn_snake_models()
        self.spawn_food()

    def spawn_snake_models(self):
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                c = color.rgb(0, 200, 0)
            else:
                c = color.rgb(0, 150, 50)
            e = Entity(model='cube', position=(x, 0.5, z),
                       scale=(0.9, 0.9, 0.9), color=c)
            self.snake_models.append(e)

    def spawn_food(self):
        free_cells = []
        for x in range(self.grid_size):
            for z in range(self.grid_size):
                if (x, z) not in self.snake:
                    free_cells.append((x, z))
        if free_cells:
            self.food = random.choice(free_cells)
            self.food_model = Entity(model='cube', position=(self.food[0], 0.5, self.food[1]),
                                     scale=(0.9, 0.9, 0.9), color=color.rgb(255, 50, 50))

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in ('up arrow', 'w'):
            if self.direction != Vec3(0, 0, -1):
                self.direction = Vec3(0, 0, -1)
        elif key in ('down arrow', 's'):
            if self.direction != Vec3(0, 0, 1):
                self.direction = Vec3(0, 0, 1)
        elif key in ('left arrow', 'a'):
            if self.direction != Vec3(1, 0, 0):
                self.direction = Vec3(-1, 0, 0)
        elif key in ('right arrow', 'd'):
            if self.direction != Vec3(-1, 0, 0):
                self.direction = Vec3(1, 0, 0)

    def update(self, time):
        if self.game_over:
            return

        self.move_timer += time
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.move_snake()

    def move_snake(self):
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # Check wall collision
        if (new_head[0] < 0 or new_head[0] >= self.grid_size or
                new_head[1] < 0 or new_head[1] >= self.grid_size):
            self.end_game()
            return

        # Check self collision
        if new_head in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            # Increase speed gradually
            self.speed = max(0.08, self.base_speed - self.score * 0.008)
            self.spawn_food()
            # Add new segment model
            tail = self.snake[-1]
            e = Entity(model='cube', position=(tail[0], 0.5, tail[1]),
                       scale=(0.9, 0.9, 0.9), color=color.rgb(0, 150, 50))
            self.snake_models.append(e)
        else:
            # Remove tail
            self.snake.pop()
            if self.snake_models:
                old_model = self.snake_models.pop()
                destroy(old_model)

        # Update model positions
        for i, (x, z) in enumerate(self.snake):
            if i < len(self.snake_models):
                self.snake_models[i].position = (x, 0.5, z)
                if i == 0:
                    self.snake_models[i].color = color.rgb(0, 200, 0)
                else:
                    self.snake_models[i].color = color.rgb(0, 150, 50)

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        # Flash snake red
        for m in self.snake_models:
            m.color = color.rgb(200, 0, 0)


def main():
    game = SnakeGame()
    game.run()


if __name__ == '__main__':
    main()
