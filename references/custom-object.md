# Your own 3D object

Put a file such as `coins.py` in the job folder and write `"object": "coins.py"` in the scene. A working example is `examples/coins.py`.

The file builds the scene and defines `pose(T)`. `T` is the object's own clock. Two names tell the builder which part of that clock to use:

```python
START, HIT = 0.0, 1.2   # the clock at the start of the scene, and at the main action
world(.45)                                  # soft light from everywhere
light((-4, -5, 7), 3, 750)                  # place, size, power
look = camera((0, -12, 3), (0, 0, 1.3), 66) # place, looking at, lens
catcher()                                   # soft shadow on the floor; catcher(True) for a wall
thing = ball((0, 0, 1), .5, COPPER)

def pose(T):
    s = max(.001, back(T, .2))              # grows with a small bounce
    thing.scale = (s, s, s)
```

Ready helpers: `ball`, `cyl`, `box`, `tube`, `mesh`, `lathe` (turned shapes such as pots), `empty` (groups), `mat(colour, metal, roughness, bump, scale)`, `sm(t, a, b)` (smooth 0 to 1), `back(t, a, d, s)` (bounce), materials `COPPER`, `IRON`, `CREAM`, `OLIVE`.

Tips:

- The picture is 1080x1200 with a transparent background. Keep the object in the middle two thirds.
- Few, rounded, real-looking shapes work best. Bevel every edge.
- Something must happen at `HIT`: it breaks, lands, lights up or opens.
- Test one picture first: `python SKILL/scripts/make.py look <job folder> <scene number> <second>`
