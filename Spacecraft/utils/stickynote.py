"""Transient collection and a narrow adapter to OAIS's persistent memory."""
from copy import deepcopy
from oais.Commands.StickyNote.StickyNoteEngine import StickyNoteEngine
from oais.Commands.Replay.ReplayEngine import ReplayEngine


class StickyNotes:
    def __init__(self, spacecraft, memory_manager, memory_counter, terminal_id='oais_standalone'):
        self.spacecraft = spacecraft
        self.engine = StickyNoteEngine(counter=memory_counter, data_manager=memory_manager, terminal_id=terminal_id)
        self.reader = ReplayEngine(memory_manager, terminal_id=terminal_id)
        self.points = []

    def collect(self):
        self.points.append(self.spacecraft.current_coordinate)
        return f'Collected {self.points[-1]} ({len(self.points)} selected).'

    def collection(self):
        return '\n'.join(f'{i}. {c}' for i,c in enumerate(self.points,1)) or 'Collection is empty.'

    def undo(self):
        if not self.points:
            raise ValueError('Collection is empty.')
        return f'Removed {self.points.pop()}.'

    def clear(self):
        self.points.clear()
        return 'Collection cleared.'

    def save_path(self, title, payload):
        payload = deepcopy(payload)
        state = self.spacecraft.observe_position()
        if state['counter_universe'] != 0:
            raise ValueError('OAIS storage coordinate must be in universe zero.')
        return self.engine.save_spatial_path(title, payload, storage_coordinate=state['coordinate'])

    def save(self, title):
        ref = self.save_path(title, {'storage':'ordered_coordinates_v1', 'points':self.points})
        self.points.clear()  # Only after both OAIS writes succeeded.
        return f'Saved {ref["title"]} at OAIS {ref["coordinate"]}.'

    def notes(self):
        return self.engine.list_spatial_paths()

    def browse(self):
        return '\n'.join(f'{i}. {n["title"]} [OAIS {n["coordinate"]}]' for i,n in enumerate(self.notes(),1)) or 'No spatial Sticky Notes.'

    def recover(self, selection):
        notes = self.notes()
        if selection.isdecimal():
            index = int(selection)-1
            if not 0 <= index < len(notes):
                raise ValueError('Choose a number from notes.')
            ref = notes[index]
        else:
            matches = [n for n in notes if n['title'] == selection]
            if len(matches) != 1:
                raise ValueError('No unique matching title; use a note number.')
            ref = matches[0]
        path = self.reader.read_spatial_path(**ref)
        return ref, path
