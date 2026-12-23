import json
import queue
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from app import App
from lore_archive import LESSONS, LoreArchive, parse_lesson, narrate, references
from speech_text import speech_text

class LoreTests(unittest.TestCase):
    def test_trigger_variations(self):
        for text in ('Teach me something','HISTORY LESSON','Heimdall, give me a history lesson please','Could you teach me some lore?','next history lesson','teach me something about Star Citizen','another lesson'):
            self.assertEqual(parse_lesson(text),('random',None),text)
        self.assertEqual(parse_lesson('history lesson about Levski'),('named','levski'))
        self.assertEqual(parse_lesson('teach me about the Messer Era'),('named','messer'))
        self.assertEqual(parse_lesson('repeat the history lesson'),('repeat',None))
        self.assertEqual(parse_lesson('history topics'),('list',None))
        self.assertEqual(parse_lesson('history lesson about an unknown place')[0],'unknown')
        for text in ('teach me about landing gear','play radio','deploy landing gear','clear history','do not give me a history lesson'):
            self.assertIsNone(parse_lesson(text),text)
    def test_no_repeat_even_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'history.json'
            seen=[]
            for i in range(len(LESSONS)):
                archive=LoreArchive(path,random.Random(i))
                lesson=archive.choose(('random',None))
                self.assertNotIn(lesson.key,seen)
                self.assertTrue(archive.remember(lesson))
                seen.append(lesson.key)
            archive=LoreArchive(path,random.Random(2))
            self.assertEqual(archive.choose(('repeat',None)).key,seen[-1])
            self.assertNotEqual(archive.choose(('random',None)).key,seen[-1])
    def test_corrupt_state_and_empty_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'history.json'
            path.write_text('bad json')
            archive=LoreArchive(path)
            self.assertIsNone(archive.choose(('repeat',None)))
            self.assertIsNotNone(archive.choose(('random',None)))
    def test_named_and_full_speech(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive=LoreArchive(Path(tmp)/'history.json')
            lesson=archive.choose(('named','stanton'))
            self.assertEqual(lesson.key,'stanton')
            for lesson in LESSONS:
                text=narrate(lesson,True)
                self.assertGreaterEqual(len(text.split()),185)
                self.assertTrue(all(url.startswith('https://robertsspaceindustries.com/galactapedia/article/') for url in references(lesson)))
                self.assertNotIn('https',text)
                spoken=speech_text(text,max_chars=6000)
                self.assertNotIn('The rest is in the terminal',spoken)
                self.assertTrue(spoken.endswith(lesson.text.strip()[-35:]))
                self.assertNotIn('Captain',text.split('.')[0])
            spoken_full=narrate(lesson,False)
            self.assertNotIn('the diplomat was not you',spoken_full)
            self.assertNotIn('make you think your current ship',spoken_full)
    def test_handle_is_local_and_references_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=App.__new__(App)
            a.lore_archive=LoreArchive(Path(tmp)/'history.json')
            a.history=[];a.mode='Maximum sarcasm';a.events=queue.Queue()
            a.plan=Mock()
            answer=a.handle('history lesson about Levski')
            self.assertTrue(a.reply_lesson)
            self.assertIn('2655',answer)
            self.assertNotIn('https',answer)
            self.assertEqual(a.history[-1]['assistant'],answer)
            refs=[]
            while not a.events.empty():refs.append(a.events.get()[1])
            self.assertTrue(any('https://robertsspaceindustries.com/galactapedia/article/' in r for r in refs))
            self.assertEqual(a.handle('repeat history lesson'),answer)
            a.plan.ask.assert_not_called()
    def test_settings_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=App.__new__(App)
            a.lore_archive=LoreArchive(Path(tmp)/'history.json')
            a.history=[];a.mode='Professional';a.events=queue.Queue()
            answer=a.handle('history lesson about Levski')
            self.assertNotIn('hope for our mining operations',answer)
            self.assertFalse(a.reply_humor)
            response=a.handle('list history topics')
            self.assertFalse(a.reply_lesson)
            self.assertIn('terminal',response)
