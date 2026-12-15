"""Mathematical command terminal, using OAIS's validated expression evaluator."""
from copy import deepcopy
from oais.Commands.Navigator.NavigatorEngine import function_definition, evaluate_offset
from oais.utils.virtual_counter import address_to_integer, integer_to_address
from Spacecraft.spacecraft_terminal import run_loop, split_command
from .StickyNote import FunctionalStickyNote

PRESETS = {'linear':'k', 'quadratic':'k**2', 'cubic':'k**3', 'backward':'-k',
           'constant':'0', 'wave':'2-abs((k+2)%8-4)'}


class Functional:
    label = 'Functional'

    def __init__(self, spacecraft, expression='linear', *, path=None, title=None):
        self.spacecraft = spacecraft
        self.title = title
        self.replay = path is not None
        self.origin = spacecraft.current_coordinate if path is None else path['origin']
        self.definition = self.define(expression) if path is None else deepcopy(path['definition'])
        self.step = 0 if path is None else path['start_step']
        self.end = None if path is None else path['end_step']
        self.start = self.step
        self.direction = 1 if path is None or self.end >= self.start else -1
        self.capture = FunctionalStickyNote(self)
        self.commands = {
            'forward': (lambda arg: self.move(1,arg), 'forward [N] — advance drive/path'),
            'backward': (lambda arg: self.move(-1,arg), 'backward [N] — retrace drive/path'),
            'function': (self.select_function, 'function [name/expression] — choose drive'),
            'collect': (lambda _: self.capture.collect(), 'collect — begin functional capture'),
            'collection': (lambda _: str(self.capture.payload()), 'collection — current functional draft'),
            'save': (self.capture.save, 'save "title" — save functional path to OAIS'),
            'clear': (lambda _: self.capture.clear(), 'clear — discard functional capture'),
            'read': (spacecraft.read, 'read — show coordinate data'),
            'write': (spacecraft.write, 'write "title" — store coordinate data'),
            'ping': (spacecraft.ping, 'ping — observe current coordinate'),
            'status': (lambda _: self.default_message(), 'status — current drive'),
            'help': (lambda _: self.show_help(), 'help — available commands'),
        }
        if self.replay:
            for command in ('function','collect','collection','save','clear'):
                del self.commands[command]

    @staticmethod
    def define(expression):
        expression = expression.strip()
        if expression.startswith('reverse '):
            expression = expression[8:].strip()
            expression = '-('+PRESETS.get(expression,expression)+')'
        try:
            return function_definition(PRESETS.get(expression,expression))
        except ValueError as exc:
            raise ValueError(f"Invalid function {expression!r}: {exc}. Use function to list presets.") from exc

    def select_function(self, expression):
        if self.replay: raise ValueError('A recovered drive cannot be changed.')
        if not expression:
            return 'Functions: '+', '.join(PRESETS)+'\nOr function reverse quadratic / function 2*k**2'
        if self.capture.start_step is not None:
            raise ValueError('Save or clear the active functional capture before changing drive.')
        try:
            definition = self.define(expression)
        except ValueError as exc:
            raise ValueError(f'{exc} Active function unchanged: {self.definition["f"]}.') from exc
        self.origin = self.spacecraft.current_coordinate
        self.definition, self.step = definition, 0
        return self.default_message()

    def address_at(self, step):
        offset = evaluate_offset(self.definition, step)
        coordinate, universe = integer_to_address(address_to_integer(self.origin) + offset)
        if universe != 0:
            raise ValueError('Drive would leave universe zero.')
        return coordinate

    def move(self, direction, argument=''):
        count = int(argument or '1')
        if not 1 <= count <= 1000: raise ValueError('Choose 1–1000 steps.')
        messages = []
        for _ in range(count):
            next_step = self.step + direction*self.direction
            if next_step < 0 or (self.replay and not min(self.start,self.end) <= next_step <= max(self.start,self.end)):
                messages.append('Path boundary reached.'); break
            try:
                coordinate = self.address_at(next_step)
            except (ValueError, ArithmeticError) as exc:
                messages.append(str(exc)); break
            self.step = next_step
            messages.append(self.spacecraft.move_to(coordinate))
        return '\n'.join(messages + [self.default_message()])

    def default_message(self):
        return (f'Coordinate: {self.spacecraft.current_coordinate} | Origin: {self.origin}\n'
                f'Function: {self.definition["f"]} | Step: {self.step}' +
                (f' | Saved path: {self.title} ({self.start} → {self.end})' if self.replay else ''))

    def show_help(self):
        return '\n'.join(desc for _,desc in self.commands.values())+'\nback — return to spacecraft'

    def process_command(self, raw):
        command,arg = split_command(raw)
        if not command: return ''
        if command not in self.commands: return 'Unknown command. Type help.'
        return self.commands[command][0](arg)

    def can_exit(self):
        return self.capture.start_step is None or self.spacecraft.input('Discard unsaved functional capture? [y/N] ').strip().lower() == 'y'

    def run(self):
        if self.replay:
            self.spacecraft.output(self.spacecraft.move_to(self.address_at(self.step)))
        run_loop(self)
