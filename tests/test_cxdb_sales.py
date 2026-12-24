import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import gumroad_sales as sales
import gumroad_autolist as auto
from gumroad_api import APIError
import selltest
import export_status

NOW=dt.datetime(2026,11,28,12,tzinfo=dt.timezone.utc)   # the sales below are of these days


class Sales(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.db=str(Path(temp.name)/'robot.db');self.messages=[];self.client=Mock()
        with auto.connect(self.db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-11-27','disabled','p','https://gumroad.com/l/p','sheets','Families Budget Spreadsheet Records')")
        self.sale={'id':'sale-one','product_id':'p','created_at':'2026-11-27T19:00:00Z','price':int('4'+'00'),'currency':'usd','email':'name@example.com'}
    def watch(self,send=None):return sales.watch(self.db,now=NOW,client=self.client,send=send or self.messages.append)
    def test_pagination_duplicates_private_ledger_and_count_only_public(self):
        self.client.list_sales.side_effect=[{'sales':[self.sale],'next_page_key':'two'}, {'sales':[self.sale,dict(self.sale,id='sale-two')]}]
        self.assertEqual(self.watch(),2)
        self.assertEqual(self.client.list_sales.call_args.kwargs['page_key'],'two')
        self.client.list_sales.side_effect=None;self.client.list_sales.return_value={'sales':[self.sale]}
        self.assertEqual(self.watch(),0);self.assertEqual(len(self.messages),2)
        # U6-K-1: the first read of a day goes back 60 days (an old sale can be refunded), every other read stays short.
        self.assertLess(self.client.list_sales.call_args.kwargs['after'],'2026-11-26')
        self.assertEqual(self.watch(),0);self.assertEqual(len(self.messages),2)
        self.assertEqual(self.client.list_sales.call_args.kwargs['after'],'2026-11-26')
        self.assertEqual(selltest.stats(self.db),[{'id':1,'day':'2026-11-28','sales':2,'views':0,'views_unknown':True}])
        public=export_status.build_status(self.db)
        self.assertEqual(public['store_counts']['gumroad_sales'],2)
        self.assertNotIn('amount',str(public));self.assertNotIn('name@example.com',str(public))
        with auto.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM sales').fetchone()[0],2)
            self.assertEqual(conn.execute('SELECT amount FROM sales LIMIT 1').fetchone()[0],self.sale['price']/100)
    def test_failed_notice_is_retried_without_duplicate_sale(self):
        self.client.list_sales.return_value={'sales':[self.sale]}
        self.assertEqual(self.watch(lambda text:False),0)
        with patch.object(auto,'configured_token',return_value=''):
            self.assertEqual(sales.watch(self.db,send=self.messages.append),1)
        self.assertEqual(sum(r['sales'] for r in sales.counts(self.db)),1)
    def test_missing_fields_unknown_product_and_refund(self):
        self.client.list_sales.return_value={'sales':[{},None,dict(self.sale,product_id='other'),dict(self.sale,created_at='bad'),self.sale]}
        self.assertEqual(self.watch(),1)
        self.client.list_sales.return_value={'sales':[dict(self.sale,refunded=True)]}
        self.assertEqual(self.watch(),0);self.assertEqual(sum(r['sales'] for r in sales.counts(self.db)),0)
        with auto.connect(self.db) as conn:self.assertIsNone(conn.execute('SELECT amount FROM sales').fetchone()[0])
    def test_auth_failure_stops_autolist_and_keeps_cursor(self):
        auto.put('enabled',True,self.db);self.client.list_sales.side_effect=APIError('scope ledu (403)',403)
        self.assertEqual(self.watch(),0);self.assertFalse(auto.get('enabled',db_path=self.db))
        self.assertIsNone(auto.get('sales_cursor',db_path=self.db));self.assertIn('scope ledu',self.messages[-1])
    def test_repeated_page_does_not_advance_cursor(self):
        self.client.list_sales.return_value={'sales':[self.sale],'next_page_key':'same'}
        self.watch();self.assertIsNone(auto.get('sales_cursor',db_path=self.db))
        self.assertEqual(self.client.list_sales.call_count,2)
