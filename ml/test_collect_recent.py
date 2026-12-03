import copy,unittest
from collect_recent import rows_from_log

def item(stamp,result,terminal=False):
    return {'battleTime':stamp,'event':{'mode':'bounty','map':'Test Map'},'battle':{'type':'soloRanked','result':result,'starPlayer':{'tag':'#A'} if terminal else None,'teams':[[{'tag':'#'+tag,'brawler':{'name':tag,'power':11,'trophies':16}} for tag in side] for side in ['ABC','DEF']]}}

class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.log=[item('20261202T120300.000Z','victory',True),item('20261202T120100.000Z','victory'),item('20261201T120000.000Z','defeat',True)]
    def rows(self,log,tag='#A'):
        return rows_from_log(log,tag,'20261120T000000.000Z','20261217T090000.000Z')
    def test_complete_set_and_truncated_tail(self):
        r=self.rows(self.log);self.assertEqual(len(r),1);self.assertEqual(r[0]['record'],'T1-T1')
        self.assertEqual(self.rows(self.log[:2]),[])
    def test_team_and_slot_order_do_not_change_result(self):
        log=copy.deepcopy(self.log)
        for x in log:x['battle']['teams']=[list(reversed(t)) for t in reversed(x['battle']['teams'])]
        self.assertEqual(self.rows(self.log),self.rows(log))
        for x in log:x['battle']['result']='defeat' if x['battle']['result']=='victory' else 'victory'
        self.assertEqual(self.rows(self.log),self.rows(log,'#D'))
    def test_rejects_mixed_map_players_and_unknown_results(self):
        for field in ['map','player','result','power','rank']:
            log=copy.deepcopy(self.log)
            if field=='map':log[1]['event']['map']='Other'
            if field=='player':log[1]['battle']['teams'][0][0]['tag']='#Z'
            if field=='result':log[1]['battle']['result']='unknown'
            if field=='power':log[1]['battle']['teams'][0][0]['brawler']['power']=9
            if field=='rank':log[1]['battle']['teams'][0][0]['brawler']['trophies']=999
            self.assertEqual(self.rows(log),[],field)
    def test_rejects_cross_boundary_and_incomplete_scores(self):
        log=copy.deepcopy(self.log);log[1]['battleTime']='20261119T235959.000Z';self.assertEqual(self.rows(log),[])
        log=copy.deepcopy(self.log);log[1]['battle']['result']='defeat';self.assertEqual(self.rows(log),[])
    def test_three_round_set_with_draw(self):
        log=[item('20261202T120700.000Z','victory',True),item('20261202T120500.000Z','draw'),item('20261202T120300.000Z','defeat'),item('20261202T120100.000Z','victory'),self.log[-1]]
        self.assertEqual(self.rows(log)[0]['record'],'T1-T2-D-T1')

if __name__=='__main__':unittest.main()
