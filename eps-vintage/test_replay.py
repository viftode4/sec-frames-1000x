from collections import Counter
import unittest
from replay import scan, predict, D

class Replay(unittest.TestCase):
    def setUp(self):
        self.first=dict(form='10-Q', filed='2017-08-09',accn='A',start='2016-10-01',end='2017-06-30')
        self.eps=[dict(self.first,val=-70),dict(self.first,filed='2018-08-08',accn='B',val=0)]
        self.income=[dict(self.first,val=-674000)]
        self.shares=[dict(self.first,val=10176626)]

    def rows(self):
        return list(scan(49728,[self.eps,self.income,self.shares],Counter()))

    def test_zero_is_an_observation(self):
        self.assertEqual(self.rows()[0][-5:],[D('-0.07'),'2018-08-08','B',0,'other'])

    def test_no_hindsight(self):
        self.eps.append(dict(self.first,filed='2019-08-08',accn='C',val=D('-0.07')))
        self.assertEqual(self.rows()[0][-1],'other')
        self.eps=self.eps[:1]
        self.assertEqual(self.rows()[0][-1],'missing')

    def test_wrong_period(self):
        self.income[0]['start']='2017-04-01'
        self.assertFalse(self.rows())

    def test_wrong_filing(self):
        self.shares[0]['accn']='B'
        self.assertFalse(self.rows())

    def test_collision(self):
        self.shares.append(dict(self.first,val=10000000))
        self.assertFalse(self.rows())

    def test_tied_next(self):
        self.eps.append(dict(self.eps[-1],accn='C'))
        self.assertEqual(self.rows()[0][-1],'ambiguous')

    def test_rounding(self):
        self.assertEqual(predict(D(-10),D(-1),D(200)),D('-0.01'))
        self.assertIsNone(predict(D(0),D(1),D(201)))
        self.assertIsNone(predict(D(10),D(-1),D(200)))

    def test_future(self):
        from score import score
        from replay import index
        r=dict(self.first,accession='A',eps='-70',forecast='-0.07')
        self.assertEqual(score(r,index(self.eps[:1]))[0],'pending')
        self.assertEqual(score(r,index(self.eps[1:]))[0],'source_changed')
        self.assertEqual(score(r,index(self.eps))[0],'other')
        self.eps[-1]['val']=D('-0.07')
        self.assertEqual(score(r,index(self.eps))[0],'hit')
        self.eps[-1]['val']=-70
        self.assertEqual(score(r,index(self.eps))[0],'repeat')
