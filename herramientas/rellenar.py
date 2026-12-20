"""Cuadros sin caja en medio de una toma de producto: se copia la caja del cuadro con caja más cercano (el detector a
veces pierde el puro unos cuadros y queda a la vista)."""
import json, sys
for f in sys.argv[1:]:
    j = f.replace("/", "/_censurado/", 0)
    import os
    p = os.path.join(os.path.dirname(f), "_censurado", os.path.basename(f) + ".json")
    J = json.load(open(p)); c = J["cajas"]
    con = [i for i, b in enumerate(c) if b]
    if not con:
        continue
    n = 0
    for i, b in enumerate(c):
        if not b:
            c[i] = c[min(con, key=lambda k: abs(k - i))]; n += 1
    json.dump(J, open(p, "w"), indent=0)
    print(os.path.basename(f), "rellenados", n)
