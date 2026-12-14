from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(yrot=30)

def create_material(color):
    mat = Entity(parent=scene, model=Sphere, scale=0, color=color, shader=lit_with_shadows_shader)
    destroy(mat)
    return color

board_color = Color(0.15, 0.55, 0.15)
grid_line_color = Color(0.1, 0.45, 0.1)
wall_color = Color(0.4, 0.25, 0.1)
snake_head_color = Color(0.9, 0.8, 0.1)
snake_body_color = Color(0.2, 0.7, 0.2)
food_color = Color(0.9, 0.15, 0.15)

class SnakeGame:
    def __init__(self):
        self.entities = []
        self.setup()

    def setup(self):
        self.clear_all()
        self.game_over = False
        self.paused = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0.0

        center_offset = (GRID_SIZE - 1) / 2.0

        # Ground
        ground = Entity(
            model='cube',
            scale=(GRID_SIZE + 2, 0.2, GRID_SIZE + 2),
            y=-0.1,
            color=board_color,
            shader=lit_with_shadows_shader,
            texture_scale=(GRID_SIZE, GRID_SIZE)
        )
        self.entities.append(ground)

        # Grid lines
        for i in range(GRID_SIZE + 1):
            pos = i - center_offset - 0.5
            h_line = Entity(
                model='cube',
                scale=(GRID_SIZE + 1, 0.05, 0.03),
                x=0, y=0.01, z=pos,
                color=grid_line_color
            )
            v_line = Entity(
                model='cube',
                scale=(0.03, 0.05, GRID_SIZE + 1),
                x=pos, y=0.01, z=0,
                color=grid_line_color
            )
            self.entities.append(h_line)
            self.entities.append(v_line)

        # Walls
        wall_height = 0.8
        wall_thickness = 0.3
        half = GRID_SIZE / 2.0

        walls = [
            ((GRID_SIZE + 2 * wall_thickness, wall_height, wall_thickness), (0, wall_height / 2, -half - wall_thickness / 2)),
            ((GRID_SIZE + 2 * wall_thickness, wall_height, wall_thickness), (0, wall_height / 2, half + wall_thickness / 2)),
            ((wall_thickness, wall_height, GRID_SIZE), (-half - wall_thickness / 2, wall_height / 2, 0)),
            ((wall_thickness, wall_height, GRID_SIZE), (half + wall_thickness / 2, wall_height / 2, 0)),
        ]
        for scale, pos in walls:
            w = Entity(model='cube', scale=scale, position=pos, color=wall_color, shader=lit_with_shadows_shader)
            self.entities.append(w)

        # Snake initial state
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = False

        # Snake body entities
        self.snake_entities = []
        for i, (sx, sy) in enumerate(self.snake):
            world_x = sx - center_offset
            world_z = sy - center_offset
            if i == 0:
                col = snake_head_color
                sc = (0.9, 0.9, 0.9)
            else:
                col = snake_body_color
                sc = (0.85, 0.85, 0.85)
            seg = Entity(
                model='cube',
                position=(world_x, sc[1] / 2 + 0.01, world_z),
                scale=sc,
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        # Food
        self.food = None
        self.spawn_food()

        # Score text
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )
        self.entities.append(self.score_text)

        # Speed text
        self.speed_text = Text(
            text=f'Speed: {self.speed:.1f}',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.white
        )
        self.entities.append(self.speed_text)

        # Game over text (hidden initially)
        self.game_over_text = Text(
            text='GAME OVER\nPress R to restart',
            position=(0, 0.1),
            origin=(0, 0),
            scale=3,
            color=color.red,
            visible=False
        )
        self.entities.append(self.game_over_text)

    def clear_all(self):
        for e in self.entities:
            if e and e.enabled:
                destroy(e)
        self.entities.clear()
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                if e and e.enabled:
                    destroy(e)
            self.snake_entities.clear()
        if self.food and self.food.enabled:
            destroy(self.food)

    def spawn_food(self):
        center_offset = (GRID_SIZE - 1) / 2.0
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if not free_cells:
            self.win()
            return
        fx, fy = random.choice(free_cells)
        world_x = fx - center_offset
        world_z = fy - center_offset
        if self.food and self.food.enabled:
            destroy(self.food)
        self.food = Entity(
            model='cube',
            position=(world_x, 0.5, world_z),
            scale=(0.8, 0.8, 0.8),
            color=food_color,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fy)
        self.entities.append(self.food)

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!\nPress R to restart'
        self.game_over_text.color = color.gold
        self.game_over_text.visible = True

    def update(self, dt):
        if self.game_over:
            return

        # Animate food bobbing
        if self.food and self.food.enabled:
            self.food.y = 0.5 + 0.15 * abs(sin(time.real_time * 3))
            self.food.rotation_y += 90 * dt

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        # Self collision (check against all except tail if not growing)
        check_snake = self.snake if self.grow_pending else self.snake[:-1]
        if (new_x, new_y) in check_snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_y))

        # Check food
        ate = False
        if (new_x, new_y) == self.food_pos:
            ate = True
            self.score += 10
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.score_text.text = f'Score: {self.score}'
            self.speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_snake_visuals()

    def update_snake_visuals(self):
        center_offset = (GRID_SIZE - 1) / 2.0

        # Remove excess entities if needed
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            seg = Entity(
                model='cube',
                scale=(0.85, 0.85, 0.85),
                color=snake_body_color,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        for i, (sx, sy) in enumerate(self.snake):
            world_x = sx - center_offset
            world_z = sy - center_offset
            seg = self.snake_entities[i]
            if i == 0:
                seg.position = (world_x, 0.46, world_z)
                seg.scale = (0.9, 0.9, 0.9)
                seg.color = snake_head_color
            else:
                seg.position = (world_x, 0.43, world_z)
                seg.scale = (0.85, 0.85, 0.85)
                seg.color = snake_body_color

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        self.game_over_text.color = color.red
        self.game_over_text.visible = True

    def restart(self):
        self.setup()

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)
    elif key == 'r':
        game.restart()

def update(dt):
    game.update(dt)

app.run()
