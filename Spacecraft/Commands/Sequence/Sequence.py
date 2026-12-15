"""Traverse an OAIS-recovered ordered list; repeated encounters are distinct."""
from Spacecraft.spacecraft_terminal import run_loop, split_command


class Sequence:
    label='Sequence'

    def __init__(self,spacecraft,coordinates,*,title='Saved path'):
        self.spacecraft=spacecraft
        self.coordinates=tuple(' '.join(map(str,spacecraft.counter.parse_coordinate(c))) for c in coordinates)
        if not self.coordinates: raise ValueError('Empty sequence.')
        self.title,self.cursor=title,0
        self.commands={
            'forward': (lambda _: self.move(1), 'forward — next encounter'),
            'backward': (lambda _: self.move(-1), 'backward — previous encounter'),
            'list': (lambda _: self.list(), 'list — ordered path'),
            'read': (spacecraft.read,'read — show current data'),
            'write': (spacecraft.write,'write "title" — store coordinate data'),
            'ping': (spacecraft.ping,'ping — observe current coordinate'),
            'help': (lambda _: self.show_help(),'help — available commands'),
        }

    def default_message(self):
        return f'{self.title} | Encounter {self.cursor+1}/{len(self.coordinates)}\nCoordinate: {self.spacecraft.current_coordinate}'

    def list(self):
        return '\n'.join(f'{">" if i==self.cursor else " "} {i+1}. {c}' for i,c in enumerate(self.coordinates))

    def move(self,direction):
        target=self.cursor+direction
        if not 0<=target<len(self.coordinates): return 'Path boundary reached.'
        self.cursor=target
        return self.spacecraft.move_to(self.coordinates[target])+'\n'+self.default_message()

    def show_help(self): return '\n'.join(desc for _,desc in self.commands.values())+'\nback — return to spacecraft'
    def process_command(self,raw):
        command,arg=split_command(raw)
        if not command: return ''
        if command not in self.commands: return 'Unknown command. Type help.'
        return self.commands[command][0](arg)
    def can_exit(self): return True
    def run(self):
        self.spacecraft.output(self.spacecraft.move_to(self.coordinates[self.cursor]))
        run_loop(self)
