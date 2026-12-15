"""One spacecraft, direct movement by default; command classes own their UI."""
import argparse
import json
from pathlib import Path
import shlex
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from oais.utils.counter import Counter
from oais.utils.virtual_counter import VirtualCounter
from oais.utils.data_manager import DataManager, DATA_DIR
from Spacecraft.utils.ping import coordinate_node, coordinate_ping
from Spacecraft.utils.stickynote import StickyNotes

LOCAL = Path(__file__).resolve().parent / 'Data'
ERRORS = (ValueError, OSError, KeyError, TypeError, ArithmeticError, RuntimeError)


def split_command(raw):
    lexer = shlex.shlex(raw, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    lexer.escape = ""  # Preserve Windows paths and literal backslashes.
    parts = list(lexer)
    return (parts[0].lower(), ' '.join(parts[1:])) if parts else ('', '')


def run_loop(view, *, exits=('back','exit')):
    """Small shared UI convention, not a switching framework."""
    t = view.spacecraft if hasattr(view, 'spacecraft') else view
    t.output(view.default_message())
    while True:
        try:
            line = t.input(f'{view.label}> ')
            command, arg = split_command(line)
            if command in exits and not arg:
                if view.can_exit():
                    return
                continue
            result = view.process_command(line)
            if result:
                t.output(result)
        except (EOFError, KeyboardInterrupt):
            t.output('\nInput ended; unsaved local drafts are not persisted.')
            return
        except ERRORS as exc:
            t.output(f'Error: {exc}')


class SpacecraftTerminal:
    label = 'Spacecraft'

    def __init__(self, space=None, *, memory=None, writable=None,
                 starting_coordinate='0 0 0 0 0 0', memory_coordinate=None,
                 input_fn=input, output=print):
        self.input, self.output = input_fn, output
        self.counter = Counter(load_state=False, persist=False)
        self.counter.sync(starting_coordinate, universes=0)
        self.memory_counter = Counter(load_state=False, persist=False)
        self.virtual_counter = VirtualCounter(self.current_coordinate)
        self.virtual_counter.sync_to_host(self.current_coordinate, 0)
        if memory_coordinate is not None:
            self.virtual_counter.set_projection(memory_coordinate)
        self.sync_memory_counter()
        self.memory_root = Path(memory or DATA_DIR).expanduser().resolve()
        self._attach(space, writable)
        self.memory_manager = DataManager(self.memory_root)
        self.sticky_note = StickyNotes(self, self.memory_manager, self.memory_counter)
        self.commands = {
            'go': (self.go, 'go C1 C2 C3 C4 C5 C6 — visit a coordinate'),
            'collect': (self.collect, 'collect — append current coordinate'),
            'collection': (lambda _: self.sticky_note.collection(), 'collection — show draft'),
            'undo': (lambda _: self.sticky_note.undo(), 'undo — remove last selection'),
            'clear': (lambda _: self.sticky_note.clear(), 'clear — discard selection'),
            'save': (self.save, 'save "title" — save selected path to OAIS'),
            'notes': (lambda _: self.sticky_note.browse(), 'notes — browse OAIS paths'),
            'load': (self.load, 'load NUMBER or "title" — traverse a saved path'),
            'read': (self.read, 'read — show current information'),
            'write': (self.write, 'write "title" — enter message data'),
            'ping': (self.ping, 'ping — observe current coordinate'),
            'functional': (self.functional, 'functional — enter mathematical navigation'),
            'gear': (self.gear, 'gear — enter angular navigation'),
            'connect': (self.connect, 'connect PATH — attach read-only space'),
            'oais': (self.memory_control, 'oais [follow|hold|go COORDINATE] — OAIS virtual position'),
            'status': (lambda _: self.default_message(), 'status — current spacecraft state'),
            'help': (lambda _: self.show_help(), 'help — available commands'),
        }

    def _attach(self, space, writable):
        root = Path(space or LOCAL).expanduser().resolve()
        if root.name == 'coordinate_data':
            root = root.parent
        if root == self.memory_root or root in self.memory_root.parents or self.memory_root in root.parents:
            raise ValueError('Spacecraft and OAIS memory must use separate, non-overlapping roots.')
        if space is not None and not (root/'coordinate_data').is_dir():
            raise ValueError('Choose an existing Data directory containing coordinate_data.')
        self.data_manager = DataManager(root)
        self.space_root = root
        self.writable = (space is None) if writable is None else bool(writable)

    @property
    def current_coordinate(self):
        return self.counter.get_counters()

    def sync_memory_counter(self):
        """Mirror OAIS's virtual real position into its storage Counter only."""
        state = self.virtual_counter.snapshot()
        self.memory_counter.sync(state['coordinate'], universes=state['counter_universe'])
        return state

    def observe_position(self):
        self.virtual_counter.observe_host(self.current_coordinate, self.counter.universes)
        return self.sync_memory_counter()

    def memory_control(self, argument=''):
        command, value = split_command(argument)
        if command == 'follow' and not value:
            self.virtual_counter.sync_to_host(self.current_coordinate, self.counter.universes)
        elif command == 'hold' and not value:
            self.virtual_counter.hold()
        elif command == 'go' and value:
            self.virtual_counter.set_projection(value, universe=0)
        elif command or value:
            raise ValueError('Usage: oais [follow|hold|go COORDINATE]')
        state = self.sync_memory_counter()
        return f'OAIS: {state["coordinate"]} | {state["mode"].upper()} | Host: {self.current_coordinate}'

    def move_to(self, coordinate, universe=0):
        if universe != 0:
            raise ValueError('External coordinate storage currently supports universe zero only.')
        if not isinstance(coordinate, str):
            raise ValueError('Expected six coordinate digits.')
        self.counter.sync(coordinate, universes=0)
        self.observe_position()
        try:
            observation = self.ping()
        except (ValueError, OSError) as exc:
            observation = f'Ping: unreadable coordinate ({exc}).'
        return f'Coordinate: {self.current_coordinate}\n{observation}'

    def go(self, argument):
        return self.move_to(argument)

    def collect(self, argument=''):
        return self.sticky_note.collect()

    def save(self, title):
        return self.sticky_note.save(title)

    def ping(self, argument=''):
        return coordinate_ping(self.data_manager, self.current_coordinate)

    def read(self, argument=''):
        node = coordinate_node(self.data_manager, self.current_coordinate)
        return json.dumps(node, indent=2, ensure_ascii=False) if node is not None else 'No information at this coordinate.'

    def write(self, title):
        if not self.writable:
            raise ValueError('Connected space is read-only. Launch with --write to enable writes.')
        if not title.strip():
            raise ValueError('Usage: write "title"')
        message = self.input('Message: ')
        if not message.strip():
            raise ValueError('Empty message; nothing written.')
        node = coordinate_node(self.data_manager, self.current_coordinate)
        if node is not None and not isinstance(node.get('messages', []), list):
            raise ValueError('Malformed messages; original data preserved.')
        self.data_manager.create_coordinate_message(self.current_coordinate, title, message)
        return 'Data written in connected space (not collected automatically).'

    def connect(self, argument):
        if self.sticky_note.points:
            raise ValueError('Save or clear the collection before changing spaces.')
        if not argument:
            raise ValueError('Usage: connect PATH')
        self._attach(argument, False)
        self.counter.sync('0 0 0 0 0 0', universes=0)
        self.observe_position()
        return self.default_message()

    def functional(self, argument=''):
        from Spacecraft.Commands.Functional.Functional import Functional
        Functional(self, expression=argument or 'linear').run()
        return self.default_message()

    def gear(self, argument=''):
        from Spacecraft.Commands.Gear.Gear import Gear
        Gear(self).run()
        return self.default_message()

    def load(self, selection):
        if not selection:
            return self.sticky_note.browse()
        ref, path = self.sticky_note.recover(selection)
        if path['storage'] == 'ordered_coordinates_v1':
            from Spacecraft.Commands.Sequence.Sequence import Sequence
            Sequence(self, path['points'], title=ref['title']).run()
        else:
            from Spacecraft.Commands.Functional.Functional import Functional
            Functional(self, path=path, title=ref['title']).run()
        return self.default_message()

    def default_message(self):
        return f'Current Coordinate: {self.current_coordinate}\nSpace: {self.space_root} | {"writable" if self.writable else "read-only"}\nType help for commands.'

    def show_help(self):
        return '\n'.join(desc for _,desc in self.commands.values())+'\nexit — close spacecraft'

    def process_command(self, raw):
        command,arg = split_command(raw)
        if not command: return ''
        if command not in self.commands: return 'Unknown command. Type help.'
        return self.commands[command][0](arg)

    def can_exit(self):
        return not self.sticky_note.points or self.input('Discard unsaved coordinate collection? [y/N] ').strip().lower() == 'y'

    def run(self):
        run_loop(self, exits=('exit','quit'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--space', help='Existing Data directory (read-only by default)')
    parser.add_argument('--memory', help='Independent OAIS Data directory')
    parser.add_argument('--write', action='store_true', help='Enable external writes')
    parser.add_argument('--coordinate', default='0 0 0 0 0 0')
    parser.add_argument('--memory-coordinate', help='Start OAIS in FREE at this coordinate (default: FOLLOW)')
    args = parser.parse_args()
    try:
        SpacecraftTerminal(args.space, memory=args.memory,
                          writable=True if args.write else None,
                          starting_coordinate=args.coordinate, memory_coordinate=args.memory_coordinate).run()
    except ERRORS as exc:
        parser.exit(1, f'Error: {exc}\n')

if __name__ == '__main__':
    main()
