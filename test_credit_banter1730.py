import time
import unittest
from unittest.mock import Mock
from dynamic_banter import credit_cue,credit_summary
from plan import select_model
from spending import Spending
from engagement import Engagement
from cockpit import personality_prompt
from test_engagement import frame
import test_dynamic_banter1724 as fixtures

class CreditBanterTests(unittest.TestCase):
    def test_small_earning_and_large_spend_scale(self):
        self.assertEqual(credit_cue('profit',9250).facts,{'amount_auec':9250,'scale':'small'})
        self.assertEqual(credit_cue('spend',9000000).facts['scale'],'colossal')
        self.assertEqual(credit_summary(credit_cue('profit',9250)),'9,250 credits received.')
    def test_credit_earnings_no_roast_factual(self):
        e=Engagement();cfg={'roast_banter':False}
        e.update(frame(money=10000),cfg,now=0);e.update(frame(money=19250),cfg,now=1)
        kind,payload=e.update(frame(money=19250),cfg,now=3)
        self.assertEqual(kind,'profit');self.assertEqual(payload.facts['amount_auec'],9250)
    def test_spending_no_roast_still_reacts(self):
        s=Spending();s.update(frame(money=20000),now=0);s.update(frame(money=10000),now=1)
        kind,payload=s.update(frame(money=10000),now=3,roast=False)
        self.assertEqual(kind,'spend');self.assertEqual(payload.facts['amount_auec'],10000)
    def test_professional_credit_stays_factual(self):
        e=Engagement();cfg={'roast_banter':False}
        e.update(frame(money=10000),cfg,now=0);e.update(frame(money=19250),cfg,now=1)
        self.assertEqual(e.update(frame(money=19250),cfg,now=3,professional=True),('profit','9,250 credits received.'))
    def test_pending_earnings_and_spend_not_dropped_while_busy(self):
        for tracker,direction in ((Spending(),-1),(Engagement(),1)):
            def update(n,t,ready):
                if direction<0:return tracker.update(frame(money=n),now=t,ready=ready)
                return tracker.update(frame(money=n),{},now=t,ready=ready)
            update(10000,0,False);update(10000+direction*9250,1,False)
            self.assertIsNone(update(10000+direction*9250,3,False))
            self.assertEqual(update(10000+direction*9250,4,True)[1].facts['amount_auec'],9250)
    def test_instant_selects_advertised_model_not_first_or_guessed(self):
        models=[{'slug':'gpt-thinking','title':'Thinking'},{'slug':'actual-slug','title':'GPT Instant'}]
        self.assertEqual(select_model(models,'instant'),'actual-slug')
        self.assertEqual(select_model(models,'gpt-thinking'),'gpt-thinking')
        self.assertEqual(select_model(models,'auto'),'gpt-thinking')
        with self.assertRaises(RuntimeError):select_model(models[:1],'instant')
        self.assertEqual(select_model([{'slug':'gpt-5-instant'}],'instant'),'gpt-5-instant')
    def test_both_directions_use_instant_and_fresh_context(self):
        f=fixtures.GeneratorTests();f.setUp();self.addCleanup(f.doCleanups)
        for kind,amount,line in [('profit',9250,'At this rate the universe may grant us a slightly more expensive funeral.'),('spend',1500000,'Excellent, the treasury has achieved the spiritual serenity of a vacuum.')]:
            f.plan.ask.return_value=line
            cue=credit_cue(kind,amount)
            self.assertEqual(f.engine.generate(f.plan,'some-thinking-model',cue,'Maximum sarcasm'),line)
            payload,model=f.plan.ask.call_args.args
            self.assertEqual(model,'instant');self.assertIn(str(amount),payload['instructions'])
            self.assertIn(cue.facts['scale'],payload['instructions']);self.assertIn('Help first',payload['instructions'])
            self.assertIsNone(f.engine.generate(f.plan,'auto',cue,'Maximum sarcasm'))
    def test_rejects_invented_numeric_figures(self):
        f=fixtures.GeneratorTests();f.setUp();self.addCleanup(f.doCleanups)
        f.plan.ask.return_value='You have spent 999 credits on an impossibly large noodle purchase.'
        self.assertIsNone(f.engine.generate(f.plan,'auto',credit_cue('spend',9250),'Maximum sarcasm'))
    def test_success_and_failed_generation_delivery(self):
        f=fixtures.DeliveryTests();f.setUp()
        a=f.a
        for kind,line in [('spend','Generated snark.'),('profit',None)]:
            req=f.req(kind,amount_auec=9250,scale='small')
            a.dynamic_banter.peek.return_value=(req,line)
            a.poll_banter(f.frame)
            job=a.jobs.get_nowait()
            if line:self.assertEqual(job,('dynamic_banter',(req,'9,250 credits spent. Generated snark.')))
            else:self.assertEqual(job[0],'banter');self.assertEqual(job[1][2],'9,250 credits received.')
    def test_disabled_or_stale_does_not_speak(self):
        f=fixtures.DeliveryTests();f.setUp()
        a=f.a;req=f.req('spend',amount_auec=9250,scale='small')
        a.cfg['spending_banter']=False
        self.assertFalse(a.banter_valid(req,time.monotonic(),f.frame))
        a.cfg['spending_banter']=True
        a.telemetry.connection_generation=2
        self.assertFalse(a.banter_valid(req,time.monotonic(),f.frame))
    def test_conversation_personality_default_wit_preserves_serious_mode(self):
        self.assertIn('useful answer first',personality_prompt('Viking'))
        self.assertIn('useful answer first',personality_prompt('Copilot'))
        self.assertIn('useful answer first',personality_prompt('Maximum sarcasm'))
        self.assertIn('Avoid jokes',personality_prompt('Professional'))
