import queue
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from app import App, advisor_command
from copilot import Copilot
from crew_history import CrewHistory
from economy import Economy, Market
from session_stats import SessionStats
from test_session188 import frame


def flight(t=0, *, player='Captain', hull=1, shield=1, fuel=.8, jump=False):
    result = frame()
    actor = result['actor']['state']
    actor.update(player_name=player, operator_mode='ACTOR_OPERATOR_MODE_MINING')
    ship = result['vehicle']['state']
    ship.update(health=hull, shields={'level':shield}, power={'shield_generators':True,'powerplants':True})
    ship['flight']['instruments'] = dict(hydrogen_fuel=fuel,quantum_fuel=fuel,speed=300,g_meter={'current':3})
    if jump:
        ship['quantum_travel'] = dict(state=4,destination={'display_name':'Nyx'},remaining_distance_m=1e9-t*1e6)
    return result


class RelationshipTests(unittest.TestCase):
    def test_persistent_history_callback_and_isolation(self):
        with TemporaryDirectory() as work:
            path = Path(work)/'history.json'
            memory = CrewHistory(path)
            mission = ('mission-1','Captain','Delivery','Arrow')
            for t in range(4):
                memory.observe(flight(hull=1 if t==0 else 0),1,[{'type':2}] if t in (1,2) else [],[mission],now=t,wall=5000+t)
            memory.save()
            memory = CrewHistory(path)
            memory.observe(flight(),1,[],[mission],now=10,wall=9000)
            _, report = memory.report()
            self.assertEqual(report.count('telemetry reported a pilot death'),1)
            self.assertEqual(report.count('hull reading fell to zero'),1)
            self.assertIn('1',report.splitlines()[2])
            self.assertTrue(memory.callback(11,True))
            self.assertIsNone(memory.callback(12,True))
            memory.observe(flight(player='Other'),1,[],[mission],now=13,wall=9013)
            self.assertNotIn('Delivery',memory.report()[1])
            self.assertNotIn('pilot death',memory.report()[1])

    def test_bad_file_kept(self):
        with TemporaryDirectory() as work:
            path=Path(work)/'history.json'
            path.write_text('{')
            memory=CrewHistory(path)
            memory.observe(flight(),1,[],[],now=1,wall=4000)
            memory.observe(flight(),1,[],[],now=2,wall=4001)
            memory.save()
            self.assertEqual(path.read_text(),'{')
            self.assertIn('could not be loaded',memory.report()[1])


class CopilotTests(unittest.TestCase):
    def test_endurance_and_quantum_range_need_sustained_data(self):
        c=Copilot()
        for t in range(21):
            c.observe(flight(t,fuel=.8-t*.001),1,False,True,t)
        self.assertIn('hydrogen distance',c.report('fuel range',20)[1])
        self.assertIn('quantum range estimate is unavailable',c.report('fuel range',20)[0])
        for t in range(21,42):
            c.observe(flight(t,fuel=.75-(t-21)*.001,jump=True),1,False,True,t)
        self.assertIn('Estimated quantum range',c.report('fuel range',41)[1])
        c.observe(flight(42,jump=True),2,False,True,42)
        self.assertNotIn('Estimated quantum range',c.report('fuel range',42)[1])
        self.assertIn('unavailable',c.report('fuel range',47)[0])

    def test_break_contact_recommendation_and_debrief(self):
        c=Copilot()
        for t in range(12):
            c.observe(flight(t,hull=1-t*.05,shield=max(.05,1-t*.085)),1,True,True,t)
        self.assertIsNone(c.advisory(11,True,medical=True))
        kind,line=c.advisory(11,True)
        self.assertEqual(kind,'retreat')
        self.assertIn('breaking contact',line)
        self.assertIsNone(c.advisory(12,True))
        c.observe(flight(hull=.45,shield=.08),1,False,True,12)
        summary, report=c.report('combat debrief',12)
        self.assertIn('45%',summary)
        self.assertIn('Threat telemetry cleared',report)


class EconomyTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)
        def row(id,name,terminal,buy=0,sell=0,stock=0,demand=0,held=0,age=0):
            return dict(id_commodity=id,commodity_name=name,terminal_name=terminal,price_buy=buy,price_sell=sell,
                        scu_buy=stock,scu_sell=demand,scu_sell_stock=held,date_modified=1000000-age)
        catalog=[dict(id=1,name='Gold',code='GOLD'),dict(id=2,name='Drug',code='DRUG',is_illegal=1)]
        raw=[row(3,'Raw Ore','Refinery',sell=9)]
        inventory=[row(1,'Gold','Mine',buy=10,stock=80),row(1,'Gold','City',sell=20,demand=60,held=15),
                   row(1,'Gold','Full',sell=50,demand=20,held=20),row(1,'Gold','Stale',sell=100,age=8*86400),
                   row(2,'Drug','Mine',buy=1,stock=80),row(2,'Drug','City',sell=100,stock=50)]
        self.market=Market(self.path/'cache.json',fetch={'commodities':catalog,'commodities_prices_all':inventory,'commodities_raw_prices_all':raw}.__getitem__,clock=lambda:1000000)
        self.e=Economy(self.path/'cargo.json',self.market)

    def test_route_filters_stale_full_and_illegal_and_prices_by_code(self):
        answer, report=self.e.execute('trade routes',['Mine','100','1000'],None)
        self.assertIn('450',answer)
        self.assertIn('45 SCU',report)
        for name in ('Drug','Full','Stale'):
            self.assertNotIn(name,report)
        self.assertIn('Mine',self.e.execute('market price',['GOLD'],None)[1])

    def test_cargo_refining_raw_estimates_and_validation(self):
        self.e.execute('cargo set',['Gold','10','7'],None)
        reopened=Economy(self.path/'cargo.json',self.market)
        answer,report=reopened.execute('cargo value',['City'],None)
        self.assertIn('200',answer)
        self.assertIn('130 aUEC',report)
        self.assertIn('80 aUEC',self.e.execute('refinery estimate',['Gold','10','50','20','City'],None)[0])
        self.assertIn('45 aUEC',self.e.execute('mining estimate',['Raw Ore','5'],None)[0])
        self.assertIn('45 aUEC',self.e.execute('mining rock',['Raw Ore','20','50','50'],None)[0])
        self.assertIn('500 aUEC',self.e.execute('mining estimate',['Unlisted Ore','5','price 100'],None)[0])
        self.assertIn('positive',self.e.execute('cargo set',['Gold','0','7'],None)[0])
        self.assertEqual(self.e.cargo,reopened.cargo)

    def test_trade_net_budget_and_container_compatibility(self):
        quote_rows = self.market.fetch('commodities_prices_all')
        quote_rows[0]['container_sizes'] = '8,16'
        quote_rows[1]['container_sizes'] = '1,8'
        answer, report = self.e.execute('trade routes', ['Mine','50','270','City','cost=30','minutes=30','box=8','verified'],None)
        self.assertIn('210 aUEC', answer)
        self.assertIn('24 SCU', report)
        self.assertIn('420 aUEC/h', report)
        self.assertIn('No profitable', self.e.execute('trade routes',['Mine','50','270','box=16'],None)[0])

    def test_refinery_method_comparison_and_salvage_time(self):
        args=['Gold','100','8','price 20','Slow,90,100,12','Fast,70,50,1']
        answer, report=self.e.execute('refinery compare',args,None)
        self.assertIn('Slow',answer)
        self.assertIn('1,700 aUEC',report)
        self.assertIn('Highest added value per processing hour: Fast',report)
        self.assertIn('raw ore',self.e.execute('refinery compare',[*args[:2],'20',*args[3:]],None)[0])
        _, salvage=self.e.execute('salvage estimate',['Gold','10','price 20','cost=40','minutes=20'],None)
        self.assertIn('480 aUEC',salvage)

    def test_saved_prices_persist_and_expire(self):
        self.e.execute('price save',['Raw Ore','1.000001','My Terminal'],None)
        reopened=Economy(self.path/'cargo.json',self.market)
        self.assertIn('My Terminal',reopened.execute('price book',[],None)[1])
        self.assertIn('50 aUEC',reopened.execute('mining estimate',['Raw Ore','50','saved'],None)[0])
        self.market.clock=lambda:1000000+8*86400
        self.assertIn('expired',reopened.execute('price book',[],None)[1])
        self.assertIn('No current saved quote',reopened.execute('mining estimate',['Raw Ore','50','saved'],None)[0])

    def test_cargo_demand_and_structured_planner_command(self):
        from economy_window import form_command
        self.e.execute('cargo set',['Gold','60','7'],None)
        answer, report=self.e.execute('cargo value',['City'],None)
        self.assertIn('900 aUEC',answer)
        self.assertIn('15 SCU unpriced',report)
        form=form_command('Trade routes',['Mine','50','500','City','25','30','8'],True)
        self.assertEqual(advisor_command(form)[1][-4:],['cost=25','minutes=30','box=8','verified'])
        with self.assertRaises(ValueError):
            form_command('Add or replace cargo',['Gold','','7'])

    def test_activity_segments_and_application_commands(self):
        session=SessionStats()
        for t in range(66):
            f=flight(t)
            f['actor']['state']['uec_balance']=1000 if t<5 else 1600
            session.observe(f,1,t)
        next_frame=flight()
        next_frame['actor']['state'].update(operator_mode=11,uec_balance=1900)
        session.observe(next_frame,1,66)
        self.assertIn('Mining',session.economy_report()[1])
        self.assertIn('Context changed',session.economy_report()[1])
        a=App.__new__(App)
        a.telemetry=SimpleNamespace(session=session)
        a.economy=self.e
        a.events=queue.Queue()
        self.assertEqual(advisor_command('Heimdall, fuel range'),'fuel range')
        self.assertEqual(advisor_command('market price for gold at City'),('market price',['gold','city']))
        self.assertIn('900 credits',a.handle('economy report'))
        self.assertIn('ECONOMY REPORT',a.events.get_nowait()[1])
