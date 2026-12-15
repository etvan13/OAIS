"""Capture one uninterrupted functional segment; backwards retraces, not a log."""
from copy import deepcopy


class FunctionalStickyNote:
    def __init__(self, navigator):
        self.navigator = navigator
        self.start_step = None

    def collect(self):
        if self.start_step is not None:
            raise ValueError('Already collecting; save or clear first.')
        self.start_step = self.navigator.step
        return f'Functional capture started at step {self.start_step}.'

    def clear(self):
        self.start_step = None
        return 'Functional capture cleared.'

    def payload(self):
        n = self.navigator
        if self.start_step is None:
            raise ValueError('Use collect to start a functional capture.')
        return {'storage':'functional_path_v1', 'origin':n.origin, 'universe':0,
                'definition':deepcopy(n.definition), 'start_step':self.start_step,
                'end_step':n.step}

    def save(self, title):
        ref = self.navigator.spacecraft.sticky_note.save_path(title, self.payload())
        self.start_step = None
        return f'Saved {ref["title"]} at OAIS {ref["coordinate"]}.'
