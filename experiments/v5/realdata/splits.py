"""How rows are held out. Frozen with docs/REAL_DATA_STUDY.md. Nothing here looks at the target."""
import hashlib
def order(names, salt='typedgp-v5-b3'):
    """A fixed order that nobody chose: by the hash of the name."""
    return sorted(names, key=lambda n: hashlib.sha256(f'{salt}:{n}'.encode()).hexdigest())
def even(items, k=5):
    """k contiguous parts whose sizes differ by at most one."""
    n = len(items); return [items[n * i // k: n * (i + 1) // k] for i in range(k)]
def blocks(inputs):
    """One input: five contiguous blocks along it. Rows with the same input stay together.
    Returns [(kind, held-out rows)]; the two end blocks lie outside the training range."""
    where = {}
    for i, x in enumerate(inputs): where.setdefault(x, []).append(i)
    parts = even(sorted(where))
    return [('end' if j in (0, 4) else 'inside', sorted(i for x in p for i in where[x])) for j, p in enumerate(parts)]
def groups(labels):
    """Rows of one group (galaxy, or one setting of several inputs) stay together: five parts by hash."""
    parts = even(order(sorted(set(labels))))
    return [('inside', [i for i, l in enumerate(labels) if l in set(p)]) for p in parts]
