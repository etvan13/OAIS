"""Angular exploration with fresh occupancy pings and shared list collection."""
from Spacecraft.spacecraft_terminal import run_loop, split_command
from Spacecraft.utils.ping import region_ping, angle


class Gear:
    label = 'Gear'

    def __init__(self, spacecraft):
        self.spacecraft = spacecraft
        self.align('')
        self.commands = {
            'left': (lambda _: self.move(-1), 'left — previous occupied bearing'),
            'right': (lambda _: self.move(1), 'right — next occupied bearing'),
            'in': (self.enter, 'in — descend into selected bearing'),
            'out': (self.out, 'out — inspect parent gear'),
            'align': (self.align, 'align — inspect current coordinate'),
            'root': (self.root, 'root — outermost gear'),
            'select': (self.select, 'select DIGIT — choose a bearing'),
            'ping': (lambda _: self.default_message(), 'ping — fresh region observation'),
            'collect': (self.collect, 'collect — append current committed coordinate'),
            'collection': (lambda _: spacecraft.sticky_note.collection(), 'collection — show selected path'),
            'undo': (lambda _: spacecraft.sticky_note.undo(), 'undo — remove last selection'),
            'clear': (lambda _: spacecraft.sticky_note.clear(), 'clear — discard selection'),
            'save': (spacecraft.save, 'save "title" — save ordered path'),
            'read': (spacecraft.read, 'read — read current committed coordinate'),
            'write': (spacecraft.write, 'write "title" — write at committed coordinate'),
            'help': (lambda _: self.show_help(), 'help — available commands'),
        }

    def align(self, argument=''):
        route = tuple(reversed(self.spacecraft.counter.get_counters_list()))
        self.prefix, self.selected = route[:-1],route[-1]
        return self.default_message()

    def root(self, argument=''):
        self.prefix, self.selected = (), self.spacecraft.counter.get_counters_list()[-1]
        return self.default_message()

    def branches(self):
        return region_ping(self.spacecraft.data_manager,self.prefix)

    def default_message(self):
        found = self.branches()
        bits = ['1' if i in found else '0' for i in range(60)]
        bits[self.selected] = '['+bits[self.selected]+']'
        bearing = angle((*self.prefix,self.selected))
        return (f'Coordinate: {self.spacecraft.current_coordinate}\n'
                f'G{5-len(self.prefix)} | Bearing: {float(bearing):.12g}° | {len(found)}/60 detected\n'
                + ''.join(bits))

    def arrive(self):
        coordinate = ' '.join(map(str,reversed((*self.prefix,self.selected))))
        return self.spacecraft.move_to(coordinate)

    def move(self,direction):
        choices = self.branches()
        if not choices: raise ValueError('No occupied bearings. Use out or select.')
        if direction > 0:
            self.selected = next((d for d in choices if d>self.selected),choices[0])
        else:
            self.selected = next((d for d in reversed(choices) if d<self.selected),choices[-1])
        msg = self.arrive()+'\n' if len(self.prefix)==5 else ''
        return msg+self.default_message()

    def enter(self,argument=''):
        if len(self.prefix)==5:
            return self.arrive()+'\n'+self.default_message()
        candidate = (*self.prefix,self.selected)
        route = tuple(reversed(self.spacecraft.counter.get_counters_list()))
        if self.selected not in self.branches() and route[:len(candidate)] != candidate:
            raise ValueError('No detected branch at selected bearing.')
        children = region_ping(self.spacecraft.data_manager,candidate)
        self.prefix = candidate
        self.selected = route[len(candidate)] if route[:len(candidate)]==candidate else (children[0] if children else 0)
        return self.default_message()

    def out(self,argument=''):
        if self.prefix:
            self.selected,self.prefix = self.prefix[-1],self.prefix[:-1]
        return self.default_message()

    def select(self,argument):
        digit=int(argument)
        if not 0<=digit<60: raise ValueError('Select 0–59.')
        self.selected=digit
        return self.default_message()

    def collect(self,argument=''):
        return self.spacecraft.collect()

    def show_help(self):
        return '\n'.join(desc for _,desc in self.commands.values())+'\nback — return to spacecraft'

    def process_command(self,raw):
        command,arg=split_command(raw)
        if not command: return ''
        if command not in self.commands: return 'Unknown command. Type help.'
        return self.commands[command][0](arg)

    def can_exit(self): return True  # shared selection remains available at root
    def run(self): run_loop(self)
