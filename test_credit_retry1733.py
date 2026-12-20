import time,unittest
from dynamic_banter import credit_cue
import test_dynamic_banter1724 as fixtures

class CreditRetryTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.GeneratorTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.cue=credit_cue('profit',47250)
    def test_missing_instant_falls_back_to_configured_model(self):
        f=self.f
        f.plan.ask.side_effect=[RuntimeError('No explicitly labelled Instant'), 'The void occasionally pays dividends.']
        self.assertEqual(f.engine.generate(f.plan,'configured-slug',self.cue,'Maximum sarcasm'),'The void occasionally pays dividends.')
        self.assertEqual([c.args[1] for c in f.plan.ask.call_args_list],['instant','configured-slug'])
    def test_instant_setting_failure_uses_auto(self):
        f=self.f;f.plan.ask.side_effect=[RuntimeError('unavailable'),'Unexpectedly solvent. How unsettling.']
        self.assertEqual(f.engine.generate(f.plan,'instant',self.cue,'Maximum sarcasm'),'Unexpectedly solvent. How unsettling.')
        self.assertEqual(f.plan.ask.call_args.args[1],'auto')
    def test_short_quirk_not_rejected(self):
        f=self.f;f.plan.ask.return_value='Solvency. How deeply suspicious.'
        self.assertEqual(f.engine.generate(f.plan,'auto',self.cue,'Maximum sarcasm'),f.plan.ask.return_value)
        f.plan.ask.assert_called_once()
    def test_invalid_retries_on_same_model(self):
        f=self.f;f.plan.ask.side_effect=['We earned 999 credits.','Capitalism has reluctantly acknowledged our existence.']
        self.assertEqual(f.engine.generate(f.plan,'auto',self.cue,'Maximum sarcasm'),'Capitalism has reluctantly acknowledged our existence.')
        self.assertEqual([x.args[1] for x in f.plan.ask.call_args_list],['instant','instant'])
    def test_duplicate_retries(self):
        f=self.f;old='The void occasionally pays dividends.'
        f.engine.history=[old];f.plan.ask.side_effect=[old,'Apparently the universe accepted our invoice.']
        self.assertEqual(f.engine.generate(f.plan,'auto',self.cue,'Maximum sarcasm'),'Apparently the universe accepted our invoice.')
    def test_both_fail_bounded(self):
        f=self.f;f.plan.ask.side_effect=RuntimeError('offline')
        self.assertIsNone(f.engine.generate(f.plan,'auto',self.cue,'Maximum sarcasm'))
        self.assertEqual(f.plan.ask.call_count,2)
        self.assertEqual(f.engine.local.failure,'ChatGPT model request unavailable')
    def test_no_retry_after_deadline(self):
        f=self.f
        self.assertIsNone(f.engine.generate(f.plan,'auto',self.cue,'Maximum sarcasm',time.monotonic()-1))
        f.plan.ask.assert_not_called()
    def test_failure_diagnostic_written_not_spoken(self):
        f=fixtures.DeliveryTests();f.setUp();a=f.a
        req=f.req('profit',amount_auec=47250,scale='modest')
        a.dynamic_banter.peek.return_value=(req,None)
        a.dynamic_banter.last_failure='generated remark repeated recent banter'
        a.poll_banter(f.frame)
        self.assertIn('repeated recent banter',a.events.get_nowait()[1])
        self.assertEqual(a.jobs.get_nowait()[1][2],'47,250 credits received.')
