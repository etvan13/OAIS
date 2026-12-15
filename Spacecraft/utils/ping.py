"""Fresh, read-only observations of canonical OAIS-format space."""
from fractions import Fraction


def coordinate_node(manager, coordinate):
    coordinate = manager.coordinate_string(coordinate)
    _, path = manager.coordinate_location(coordinate)
    if path.is_symlink() or manager.coordinate_dir.resolve() not in path.resolve().parents:
        raise ValueError("Coordinate file escapes connected space or is symlinked.")
    data = manager._load_block_file(path)
    if coordinate not in data:
        return None
    node = data[coordinate]
    if not isinstance(node, dict):
        raise ValueError(f'Malformed coordinate node: {coordinate}')
    return node


def coordinate_ping(manager, coordinate):
    node = coordinate_node(manager, coordinate)
    if node is None:
        return 'Ping: empty coordinate.'
    titles = [str(item.get('title', 'Untitled')) for item in node.get('messages', []) if isinstance(item, dict)] if isinstance(node.get('messages', []), list) else []
    return 'Ping: occupied' + (f' | {", ".join(titles)}' if titles else '') + '.'


def region_ping(manager, prefix=()):
    """Return occupied digits of a C6-first prefix. Read a leaf JSON only once."""
    if len(prefix) > 5 or any(type(d) is not int or not 0 <= d < 60 for d in prefix):
        raise ValueError('Invalid gear prefix.')
    root = manager.coordinate_dir
    folder = root.joinpath(*map(str, prefix[:4]))
    if folder.resolve() != root.resolve() and root.resolve() not in folder.resolve().parents:
        raise ValueError('Region escapes connected space.')
    if len(prefix) == 5:
        path = folder / f'{prefix[4]}.json'
        if path.is_symlink():
            raise ValueError('Symlinked coordinate file is unsupported.')
        data = manager._load_block_file(path)
        found = []
        for digit in range(60):
            key = ' '.join(map(str, reversed((*prefix, digit))))
            if key in data:
                if not isinstance(data[key], dict):
                    raise ValueError(f'Malformed coordinate node: {key}')
                found.append(digit)
        return tuple(found)
    found = []
    for digit in range(60):
        path = folder / (f'{digit}.json' if len(prefix) == 4 else str(digit))
        if not path.is_symlink() and (path.is_file() if len(prefix) == 4 else path.is_dir()):
            found.append(digit)
    return tuple(found)


def angle(prefix):
    return sum((Fraction(360*d, 60**i) for i,d in enumerate(prefix, 1)), Fraction(0))
