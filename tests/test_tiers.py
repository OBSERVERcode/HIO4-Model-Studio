"""Check host-specific service-year routing without generating game content."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_tier_plan import assign, catalog, identity

ROLE='modern_tank_chassis'
TIERS=catalog('utt')[ROLE]['tiers']

def request(year, pin=None):
    model={} if not pin else {'tech_choices':{'utt':{ROLE:pin}}}
    return model,year,TIERS

class TierTests(unittest.TestCase):
    def schedule(self,*rows):
        result=assign({(i,'PRC',ROLE):row for i,row in enumerate(rows)},'utt')
        return [result[i,'PRC',ROLE] for i in range(len(rows))]

    def test_fill(self):
        for years,expected in [([1989],[1985]),([1985,1989],[1985,1990]),
            ([1985,1989,1991],[1985,1985,1990]),([1986,1988,1989],[1985,1985,1990]),
            ([1985,1985],[1985,1985]),([1983,1984],[1980,1985])]:
            self.assertEqual([r['year'] for r in self.schedule(*map(request,years))],expected)

    def test_separate(self):
        other='helicopter_airframe'
        rows=assign({('a','USA',ROLE):request(1987),('b','PRC',ROLE):request(1987),
                     ('b','PRC',other):({},1987,catalog('utt')[other]['tiers'])},'utt')
        self.assertEqual([v['year'] for v in rows.values()],[1985,1985,1980])
        self.assertEqual(self.schedule(request(1900))[0]['mode'],'early')

    def test_override(self):
        first=identity(TIERS[0])
        last=identity(TIERS[-1])
        a,b,c=self.schedule(request(1985),request(1989),request(1973,last))
        self.assertEqual((a['year'],b['year'],c['mode'],c['year']),(1985,1985,'manual',1990))
        self.assertEqual(self.schedule(request(1989,first))[0]['equipment'],TIERS[0]['equipment'])
        with self.assertRaises(ValueError):
            self.schedule(request(1989,'obsolete/obsolete'))
        model,y,_=request(1989,first)
        key=('a','PRC',ROLE)
        self.assertEqual(assign({key:(model,y,catalog('vanilla')[ROLE]['tiers'])},'vanilla')[key]['year'],1945)

    def test_official(self):
        vanilla=catalog('vanilla')
        self.assertTrue(vanilla['armored_support_vehicle']['special'])
        tiers=vanilla['medium_tank_chassis']['tiers']
        self.assertEqual([r['year'] for r in tiers],[1918,1938,1940,1943])
        self.assertEqual([r['year'] for r in catalog('utt')['heavy_mechanized_equipment']['tiers']],
                         [1950,1960,1970,1980,1990])

if __name__=='__main__':
    unittest.main()
