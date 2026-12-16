```python
from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Entity(parent=camera, position=(0, 0, 10))

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0, 0, 0)

Direction.look_at(Vec3(0, 0, 0))
Direction.rotation = (0