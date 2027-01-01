"""Coins drop into three growing stacks; the last one lands on HIT."""
START, HIT = 0.0, 1.2
world(.45)
light((-4, -5, 7), 3, 750)
light((5, -3, 3), 2, 300, (1, .78, .45))
look = camera((0, -13, 4.2), (0, 0, 1.0), 62)
catcher()
coins = []
for col, count in enumerate((3, 6, 10)):
    for k in range(count):
        c = cyl((0, 0, 0), .72, .2, COPPER, .035)
        r = cyl((0, 0, .1), .5, .03, COPPER, .012)
        e = empty((0, 0, 0), [c, r])
        coins.append((e, (col - 1) * 1.85 + random.uniform(-.04, .04), .1 + .215 * k, 0.05 + .1 * k + .1 * col))
last = max(t for *_, t in coins)


def pose(T):
    for e, x, z, t in coins:
        t = t * (HIT - .22) / last
        u = c01((T - t) / .22)
        e.location = (x, 0, z + 5 * (1 - u * u))
        e.scale = (1, 1, 1) if u > 0 else (.001,) * 3
        for k in e.children:
            k.hide_render = u <= 0
    g = sm(T, 0, 3.5)
    look((-1.2 + 2.4 * g, -13 + g, 4.2 - .5 * g), (0, 0, 1.15))
