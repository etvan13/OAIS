import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from Spacecraft.spacecraft_terminal import SpacecraftTerminal, split_command
from Spacecraft.Commands.Functional.Functional import Functional
from Spacecraft.Commands.Gear.Gear import Gear
from Spacecraft.Commands.Sequence.Sequence import Sequence
from Spacecraft.utils.ping import region_ping
from oais.Commands.StickyNote.StickyNoteEngine import StickyNoteEngine
from oais.Commands.StickyNote.StickyNote import StickyNote

Z='0 0 0 0 0 0'
A='17 0 0 0 0 0'
B='34 2 0 0 0 0'

class TestSpacecraft(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.space=root/'external'; (self.space/'coordinate_data').mkdir(parents=True)
        self.memory=root/'memory'; self.output=[]
        self.t=self.make()

    def make(self,**kwargs):
        opts=dict(memory=self.memory,writable=True,output=self.output.append,input_fn=lambda _: 'Message')
        opts.update(kwargs)
        return SpacecraftTerminal(self.space,**opts)

    def test_direct_and_case(self):
        self.t.process_command('GO 017 00 0 0 0 0'); self.assertEqual(self.t.current_coordinate,A)
        self.t.process_command('write "My Case"'); self.assertIn('My Case',self.t.read())
        self.assertEqual(split_command(r'connect "C:\My Folder\Data"'),('connect',r'C:\My Folder\Data'))
        self.assertFalse((self.memory/'coordinate_data'/'0').exists())

    def test_list_storage_restart_and_repeat(self):
        for c in [A,B,A]: self.t.go(c); self.t.collect()
        self.t.save('Case Sensitive')
        idx=self.memory/'terminal_data/oais_standalone/sticky_notes_spatial.json'
        self.assertEqual(json.loads(idx.read_text()),{'notes':[{'coordinate':A,'title':'Case Sensitive'}]})
        _,file=self.t.memory_manager.coordinate_location(A)
        data=json.loads(file.read_text()); self.assertEqual(data[A]['objects']['spatial_sticky_note'][0]['path']['points'],[A,B,A])
        t2=self.make(); ref,path=t2.sticky_note.recover('Case Sensitive'); self.assertEqual(path['points'],[A,B,A]); self.assertEqual(t2.current_coordinate,Z)
        self.assertEqual(list((self.space/'coordinate_data').rglob('*.json')),[])
        it=iter(['forward','forward','backward','back']); t2.input=lambda _:next(it); t2.load('1'); self.assertEqual(t2.current_coordinate,B)

    def test_list_duplicate_and_draft(self):
        self.t.collect(); self.t.save('A'); self.t.collect()
        with self.assertRaises(ValueError): self.t.save('A')
        self.assertEqual(self.t.sticky_note.points,[Z]); self.t.save('B'); self.assertEqual(len(self.t.sticky_note.notes()),2)

    def test_portable_path_and_legacy_target(self):
        self.t.go(A); self.t.collect(); self.t.save('A')
        _, file = self.t.memory_manager.coordinate_location(A)
        data = json.loads(file.read_text())
        path = data[A]['objects']['spatial_sticky_note'][0]['path']
        self.assertNotIn('target_space', path)
        path['target_space'] = '/legacy/private/path'
        file.write_text(json.dumps(data))
        other = self.space.parent/'other'; (other/'coordinate_data').mkdir(parents=True)
        t = SpacecraftTerminal(other, memory=self.memory, output=self.output.append)
        ref, recovered = t.sticky_note.recover('A')
        self.assertEqual(ref['coordinate'], A)
        self.assertNotIn('target_space', recovered)
        self.assertEqual(recovered['points'], [A])
        self.assertEqual(json.loads(file.read_text()), data)
        it=iter(['back']); t.input=lambda _:next(it); t.load('A')
        self.assertEqual(t.current_coordinate,A)
        self.assertIn('empty coordinate', t.ping())

    def test_virtual_follow_free_and_resync(self):
        t=self.make(starting_coordinate=A)
        self.assertEqual(t.virtual_counter.coordinate,A)
        t.go(B); self.assertEqual(t.virtual_counter.coordinate,B)
        self.assertEqual(t.memory_counter.get_counters(),B)
        t.memory_control('hold'); t.go(Z)
        self.assertEqual(t.virtual_counter.coordinate,B)
        self.assertEqual(t.virtual_counter.snapshot()['host']['coordinate'],Z)
        t.collect(); t.save('Held'); self.assertEqual(t.sticky_note.notes()[0]['coordinate'],B)
        t.memory_control('go '+A); t.collect(); t.save('Projected')
        self.assertEqual(t.sticky_note.notes()[1]['coordinate'],A)
        t.memory_control('follow'); self.assertEqual(t.virtual_counter.coordinate,Z)
        t.go(B); self.assertEqual(t.virtual_counter.coordinate,B)

    def test_virtual_function_and_sequence_and_connect(self):
        self.t.go(A); f=Functional(self.t,'quadratic'); f.capture.collect(); f.move(1,'5'); f.capture.save('Drive')
        end='42 0 0 0 0 0'
        self.assertEqual(self.t.virtual_counter.coordinate,end)
        self.assertEqual(self.t.sticky_note.notes()[0]['coordinate'],end)
        g=Sequence(self.t,[A,B]); g.move(1)
        self.assertEqual(self.t.virtual_counter.coordinate,B)
        self.t.connect(str(self.space)); self.assertEqual(self.t.virtual_counter.coordinate,Z)

    def test_invalid_function_retains_drive(self):
        f=Functional(self.t,'quadratic')
        with self.assertRaisesRegex(ValueError,'Active function unchanged: k\\*\\*2'):
            f.select_function('qudratic')
        self.assertEqual(f.definition['f'],'k**2')

    def test_unreadable_ping_does_not_desync(self):
        _,p=self.t.data_manager.coordinate_location(A,create=True); p.write_text('{bad')
        self.assertIn('unreadable', self.t.go(A))
        self.assertEqual(self.t.virtual_counter.coordinate,A)
        self.assertEqual(p.read_text(),'{bad')

    def test_functional_math_and_reanchor(self):
        self.t.go(A); f=Functional(self.t,'quadratic'); f.move(1,'5'); self.assertEqual(self.t.current_coordinate,'42 0 0 0 0 0')
        f.move(-1,'2'); self.assertEqual(self.t.current_coordinate,'26 0 0 0 0 0'); f.select_function('reverse linear'); f.move(1,'2'); self.assertEqual(self.t.current_coordinate,'24 0 0 0 0 0')
        f.select_function('2*k+7'); f.move(1); self.assertEqual(self.t.current_coordinate,'26 0 0 0 0 0')

    def test_functional_capture_restart_and_bounds(self):
        self.t.go(A); f=Functional(self.t,'quadratic'); f.move(1,'2'); f.capture.collect(); f.move(1,'3')
        with self.assertRaises(ValueError): f.select_function('cubic')
        f.capture.save('Drive'); t2=self.make(); ref,path=t2.sticky_note.recover('Drive'); self.assertEqual((path['start_step'],path['end_step']),(2,5))
        it=iter(['forward 9','backward','back']); t2.input=lambda _:next(it); t2.load('Drive'); self.assertEqual(t2.current_coordinate,'33 0 0 0 0 0')

    def test_reverse_step_range(self):
        f=Functional(self.t,'cubic'); f.move(1,'5'); f.capture.collect(); f.move(-1,'3'); f.capture.save('Reverse')
        t2=self.make(); it=iter(['forward 3','back']); t2.input=lambda _:next(it); t2.load('Reverse'); self.assertEqual(t2.current_coordinate,'8 0 0 0 0 0')

    def test_functional_carry_and_no_rollover(self):
        self.t.go('59 0 0 0 0 0'); f=Functional(self.t); f.move(1); self.assertEqual(self.t.current_coordinate,'0 1 0 0 0 0')
        self.t.go('59 59 59 59 59 59'); f=Functional(self.t); f.move(1); self.assertEqual(f.step,0); self.assertEqual(self.t.current_coordinate,'59 59 59 59 59 59')

    def test_gear_collect_and_fresh_ping(self):
        for c in [Z,A]: self.t.go(c); self.t.write('Point')
        self.t.go(Z); g=Gear(self.t); self.assertEqual(g.branches(),(0,17)); g.move(1); self.assertEqual(self.t.current_coordinate,A); g.collect(); g.move(1); self.assertEqual(self.t.current_coordinate,Z); g.collect()
        self.t.go('34 0 0 0 0 0'); self.t.write('New'); self.assertEqual(g.branches(),(0,17,34)); g.out(); self.assertEqual(self.t.current_coordinate,'34 0 0 0 0 0'); self.assertEqual(self.t.sticky_note.points,[A,Z])
        g.root(); self.assertEqual(g.branches(),(0,)); [g.enter() for _ in range(5)]; self.assertEqual(len(g.prefix),5)

    def test_ping_no_write_and_readonly(self):
        t=self.make(writable=False); t.go(A); t.ping(); region_ping(t.data_manager,(0,0,0,0,0)); self.assertEqual(list(self.space.rglob('*.json')),[])
        with self.assertRaises(ValueError): t.write('Denied')

    def test_corrupt_data_not_overwritten(self):
        _,p=self.t.data_manager.coordinate_location(Z,create=True); p.write_text('{bad')
        with self.assertRaises(ValueError): self.t.write('X')
        self.assertEqual(p.read_text(),'{bad')
        _,q=self.t.memory_manager.coordinate_location(Z,create=True); q.write_text('{bad'); self.t.collect()
        with self.assertRaises(ValueError): self.t.save('X')
        self.assertEqual(q.read_text(),'{bad'); self.assertEqual(self.t.sticky_note.points,[Z])

    def test_index_failure_retry(self):
        self.t.collect()
        with patch.object(self.t.memory_manager,'save_terminal_data',side_effect=OSError('disk full')):
            with self.assertRaises(OSError): self.t.save('A')
        self.assertEqual(self.t.sticky_note.points,[Z]); self.assertEqual(self.t.sticky_note.notes(),[]); self.t.save('A'); self.assertEqual(len(self.t.sticky_note.notes()),1)

    def test_nested_terminal_position(self):
        it=iter(['go 17 0 0 0 0 0','functional quadratic','forward 5','back','collect','save "My Path"','exit']); self.t.input=lambda _:next(it); self.t.run(); self.assertEqual(self.t.current_coordinate,'42 0 0 0 0 0'); self.assertEqual(self.t.sticky_note.recover('My Path')[1]['points'],['42 0 0 0 0 0'])

    def test_oais_command_browse_and_read(self):
        self.t.collect(); self.t.save('A')
        from types import SimpleNamespace
        cli=StickyNote(SimpleNamespace(sticky_note=self.t.sticky_note.engine))
        self.assertIn('A',cli.process_command('paths')); self.assertIn('ordered_coordinates_v1',cli.process_command('pathread 1'))

    def test_storage_coordinate_title_pair(self):
        self.t.collect(); self.t.save('A'); self.t.memory_control('go '+B); self.t.collect(); self.t.save('A')
        self.assertEqual([n['coordinate'] for n in self.t.sticky_note.notes()],[Z,B]); self.assertEqual(self.t.sticky_note.recover('2')[0]['coordinate'],B)
        with self.assertRaises(ValueError): self.t.sticky_note.recover('A')

    def test_invalid_descriptor(self):
        e=self.t.sticky_note.engine
        with self.assertRaises(ValueError): e.save_spatial_path('x',{'storage':'ordered_coordinates_v1','points':['60 0 0 0 0 0']})
        f=Functional(self.t,'k**2'); self.t.go(Z)
        with self.assertRaises(ValueError): e.save_spatial_path('x',{'storage':'functional_path_v1','origin':Z,'definition':f.definition,'start_step':-1,'end_step':0})

if __name__=='__main__': unittest.main()
