from ursina import *
import random

GRID_SIZE = 20
INITIAL_INTERVAL = 0.32
MIN_INTERVAL = 0.08


def grid_to_world(gx, gz):
    return Vector3(gx - GRID_SIZE / 2 + 0.5, 0.5, gz - GRID_SIZE / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.create_board()
        self.score_text = Text(text='Score: 0', x=-0.9, y=0.9, z=-9, origin=(-1, 1), scale=2, color=color.white)
        self.game_over_text = Text(text='', x=0, y=0.1, z=-9, origin=(0, 0), scale=3, color=color.red)
        self.help_text = Text(text='Arrow Keys / WASD to Move - R to Restart', x=0, y=-0.9, z=-9, origin=(0, -1), scale=1.5, color=color.white)
        self.food = Entity(model='cube', color=color.red, scale=0.8)
        self.reset_game()

    def create_board(self):
        for gx in range(GRID_SIZE):
            for gz in range(GRID_SIZE):
                if (gx + gz) % 2 == 0:
                    tile_color = color.rgba(0.5, 0.5, 0.5, 1)
                else:
                    tile_color = color.rgba(0.35, 0.35, 0.35, 1)
                Entity(model='cube', position=Vector3(gx - GRID_SIZE / 2 + 0.5, 0, gz - GRID_SIZE / 2 + 0.5), scale=(1, 0.2, 1), color=tile_color)
        wall_color = color.rgba(0.6, 0.15, 0.15, 1)
        Entity(model='cube', position=(0, 0.75, -10.25), scale=(21, 1.5, 0.5), color=wall_color)
        Entity(model='cube', position=(0, 0.75, 10.25), scale=(21, 1.5, 0.5), color=wall_color)
        Entity(model='cube', position=(-10.25, 0.75, 0), scale=(0.5, 1.5, 21), color=wall_color)
        Entity(model='cube', position=(10.25, 0.75, 0), scale=(0.5, 1.5, 21), color=wall_color)

    def reset_game(self):
        if hasattr(self, 'snake_entities'):
            for entity in self.snake_entities:
                destroy(entity)
        self.snake_entities = []
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.move_interval = INITIAL_INTERVAL
        self.move_timer = 0
        self.game_over = False
        self.score_text.text = f'Score: {self.score}'
        self.game_over_text.text = ''
        for position in self.snake:
            self.create_snake_entity(position, is_head=(position == self.snake[0]))
        self.spawn_food()

    def create_snake_entity(self, position, is_head=False):
        entity = Entity(model='cube', position=grid_to_world(position[0], position[1]), scale=0.9, color=color.lime if is_head else color.green)
        self.snake_entities.append(entity)
        return entity

    def spawn_food(self):
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in self.snake]
        if not free_cells:
            self.game_over = True
            self.game_over_text.text = 'GAME OVER - Press R to Restart'
            return
        self.food_pos = random.choice(free_cells)
        self.food.position = grid_to_world(self.food_pos[0], self.food_pos[1])
        self.food.rotation = (0, 0, 0)

    def sync_snake_entities(self):
        while len(self.snake_entities) < len(self.snake):
            self.create_snake_entity(self.snake[-1], is_head=False)
        for index, position in enumerate(self.snake):
            self.snake_entities[index].position = grid_to_world(position[0], position[1])
            self.snake_entities[index].color = color.lime if index == 0 else color.green

    def input(self, key):
        if key == 'r':
            self.reset_game()

    def update(self):
        self.food.rotation_y += time.dt * 120
        if self.game_over:
            return
        desired = None
        if input.up_arrow or input.w:
            desired = (0, -1)
        elif input.down_arrow or input.s:
            desired = (0, 1)
        elif input.left_arrow or input.a:
            desired = (-1, 0)
        elif input.right_arrow or input.d:
            desired = (1, 0)
        if desired and desired != (-self.direction[0], -self.direction[1]):
            self.next_direction = desired
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer -= self.move_interval
            self.move_snake()

    def move_snake(self):
        if self.game_over:
            return
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.game_over = True
            self.game_over_text.text = 'GAME OVER - Press R to Restart'
            if self.snake_entities:
                self.snake_entities[0].color = color.red
            return
        will_eat = new_head == self.food_pos
        body_to_check = self.snake if will_eat else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over = True
            self.game_over_text.text = 'GAME OVER - Press R to Restart'
            if self.snake_entities:
                self.snake_entities[0].color = color.red
            return
        self.snake.insert(0, new_head)
        if will_eat:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.move_interval = max(MIN_INTERVAL, self.move_interval - 0.012)
            self.spawn_food()
        else:
            self.snake.pop()
        self.sync_snake_entities()


app = Ursina()
game = Game()
camera.position = Vector3(0, 20, 13)
camera.look_at(Vector3(0, 0, 0))
app.run()
