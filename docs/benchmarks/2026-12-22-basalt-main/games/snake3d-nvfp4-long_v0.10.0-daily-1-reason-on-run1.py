from ursina import *
import random

GRID = 20
HALF = GRID / 2

class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.ui()
        self.reset_game()

    def build_board(self):
        # Floor (checkerboard)
        for x in range(GRID):
            for y in range(GRID):
                color = color.gray if (x + y) % 2 == 0 else color.dark_gray
                Entity(
                    parent=self,
                    model='cube',
                    scale=(1, 0.1, 1),
                    position=(x - HALF + 0.5, -0.05, y - HALF + 0.5),
                    color=color.rgb(random.randint(60, 90), random.randint(110, 150), random.randint(50, 80)) if (x + y) % 2 == 0 else color.rgb(40, 80, 40),
                    collider=None
                )
        # Walls
        wall_color = color.rgb(120, 85, 60)
        for i in range(GRID + 1):
            p = i - HALF
            Entity(parent=self, model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.5,  p - 0.25), color=wall_color, collider=None)
            Entity(parent=self, model='cube', scale=(GRID + 2, 1, 0.5), position=(0, 0.5, -p + 0.25), color=wall_color, collider=None)
            Entity(parent=self, model='cube', scale=(0.5, 1, GRID + 2), position=( p - 0.25, 0.5, 0), color=wall_color, collider=None)
            Entity(parent=self, model='cube', scale=(0.5, 1, GRID + 2), position=(-p + 0.25, 0.5, 0), color=wall_color, collider=None)

    def ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            origin=(-0.5, 0.5),
            scale=2,
            color=color.white
        )
        self.game_over_text = Text(
            text='GAME OVER\nPress R to restart',
            origin=(0, 0),
            position=(0, 0.1),
            scale=3,
            color=color.red,
            enabled=False
        )

    def reset_game(self):
        # Clear previous snake / food
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food_entity', None):
            destroy(self.food_entity)

        cx, cy = GRID // 2, GRID // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = Vec3(1, 0, 0)
        self.next_directions = []
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.base_interval = 0.22

        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            e = Entity(
                parent=self,
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=self.cell_to_world(x, y),
                color=color.lime if i == 0 else color.green,
                collider=None
            )
            self.snake_entities.append(e)

        self.game_over_text.enabled = False
        self.update_score()
        self.spawn_food()

    def cell_to_world(self, x, y):
        return (x - HALF + 0.5, 0.45, y - HALF + 0.5)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake]
        if not free:
            self.trigger_game_over()
            return
        fx, fy = random.choice(free)
        if getattr(self, 'food_entity', None):
            destroy(self.food_entity)
        self.food_pos = (fx, fy)
        self.food_entity = Entity(
            parent=self,
            model='cube',
            scale=(0.8, 0.8, 0.8),
            position=self.cell_to_world(fx, fy),
            color=color.red,
            collider=None
        )

    def queue_direction(self, new_dir):
        # Compare against last queued direction (or current) to avoid reversing
        last = self.next_directions[-1] if self.next_directions else self.direction
        if new_dir != -last and new_dir != last:
            self.next_directions.append(new_dir)

    def input(self, key):
        if key in ('left arrow', 'a'):
            self.queue_direction(Vec3(-1, 0, 0))
        elif key in ('right arrow', 'd'):
            self.queue_direction(Vec3(1, 0, 0))
        elif key in ('up arrow', 'w'):
            self.queue_direction(Vec3(0, 0, 1))
        elif key in ('down arrow', 's'):
            self.queue_direction(Vec3(0, 0, -1))
        elif key == 'r':
            self.reset_game()

    def step(self):
        if self.next_directions:
            self.direction = self.next_directions.pop(0)

        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[2] + int(self.direction.z))

        # Wall collision
        nx, ny = new_head
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.trigger_game_over()
            return

        growing = (new_head == self.food_pos)
        body_to_check = self.snake if growing else self.snake[:-1]
        if new_head in body_to_check:
            self.trigger_game_over()
            return

        # Move snake
        self.snake.insert(0, new_head)
        if growing:
            self.score += 1
            self.update_score()
            self.spawn_food()
        else:
            self.snake.pop()

        # Update visuals
        for i, e in enumerate(self.snake_entities):
            e.position = self.cell_to_world(*self.snake[i])
        if len(self.snake) > len(self.snake_entities):
            x, y = self.snake[-1]
            self.snake_entities.append(Entity(
                parent=self,
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=self.cell_to_world(x, y),
                color=color.green,
                collider=None
            ))
        self.snake_entities[0].color = color.lime

    def trigger_game_over(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def update(self):
        if self.game_over:
            return
        # Gradual speed increase
        interval = max(0.06, self.base_interval - self.score * 0.004)
        self.move_timer += time.dt
        while self.move_timer >= interval and not self.game_over:
            self.move_timer -= interval
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'

    camera.position = (0, 22, -17)
    camera.rotation = (45, 0, 0)

    Entity(model='plane', scale=(100, 1, 100), position=(0, -0.2, 0), color=color.rgb(20, 30, 50), collider=None)

    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
