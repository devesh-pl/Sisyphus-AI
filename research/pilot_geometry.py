"""Independent topology grouping disregards positions, orientation, budget and model."""
from experiments.pilot10 import OUT,read,geometry,sha
from agents.vault_controller import dump
def topology(rows):
    board=tuple("".join("#" if c=="#" else "." for c in r) for r in rows);images=[]
    for _ in range(4):
        images.extend((board,tuple(r[::-1] for r in board)))
        board=tuple("".join(r) for r in zip(*board[::-1]))
    return sha(repr(min(images)).encode())
def audit():
    layouts=read(OUT/"layouts/inventory.json");seen={};rows=[]
    for l in sorted(layouts,key=lambda l:l["reserved"]):
        key=topology(l["rows"])
        rows.append(dict(seed=l["seed"],game=l["game"],topology=key,duplicate_of=seen.get(key),reserved=l["reserved"]))
        seen.setdefault(key,l["seed"])
    replacement=geometry("dungeon",3221,True)
    key=topology(replacement.rows)
    assert key not in seen
    dump(OUT/"layouts/independence.json",dict(layouts=rows,replacement_reserve=dict(seed=3221,game="dungeon",sealed=True,rows=replacement.rows,topology=key),reason="Reserve 2213 shares a wall topology with used Vault seed 2111; excluded from independent reserves."))
if __name__=="__main__":audit()
