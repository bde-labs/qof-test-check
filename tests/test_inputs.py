import unittest
from copy import deepcopy
from qof_test_check import InputError, evaluate, parse_bytes
from tests.test_rules import base, exclusion, improvement, row


class InputTests(unittest.TestCase):
    def rejects(self, d):
        with self.assertRaises(InputError): evaluate(d)
    def test_parse_bytes_invalid_utf8_and_deep_nesting(self):
        for data in (b'\xff\xfe', b'[' * 100000):
            with self.assertRaises(InputError): parse_bytes(data)
    def test_parse_bytes_invalid_json_repeated_key_and_nan(self):
        for data in (b'{',b'{"a":{"b":1,"b":2}}',b'NaN',b'Infinity',b'-Infinity'):
            with self.assertRaises(InputError): parse_bytes(data)
    def test_missing_and_unknown_keys(self):
        d=base(); d['months']=[row('2026-10')]; improvement(d); d['tests'][0]['excluded_contributions']=[{'amount':'1','received':'2026-01-01','cash_held_from':'2026-01-01'}]
        for path in ((),('tests',0),('tests',0,'excluded_contributions',0),('months',0),('improvements',0),('stated',)):
            for missing in (True,False):
                x=deepcopy(d); o=x
                for key in path: o=o[key]
                if missing: del o[next(iter(o))]
                else: o['extra']=1
                self.rejects(x)
    def test_wrong_json_types(self):
        for path,value in ((('tests',0,'total_assets'),1),(('reasonable_cause',),'false'),(('tax_year',),[]),(('valuation_method',),[])):
            d=base(); o=d
            for key in path[:-1]: o=o[key]
            o[path[-1]]=value; self.rejects(d)
    def test_bad_amount_rate_line_date_month(self):
        for v in ('-1','1e5','100000.001','1234567890123456'):
            d=base(); d['tests'][0]['total_assets']=v; self.rejects(d)
        for v in ('1','0.12345'):
            d=base(); d['months']=[row('2026-10')]; d['months'][0]['underpayment_rate']=v; self.rejects(d)
        for v in ('0.95\n','1234.5'):
            d=base(); d['stated']['line12']=v; self.rejects(d)
        for v in ('2026-02-30','9999-01-01'):
            d=base(); d['tax_year']['start']=v; self.rejects(d)
        d=base(); d['first_qof_month']='2026-13'; self.rejects(d)
    def test_bad_tax_year_and_valuation_method(self):
        for key,v in (('end','2025-12-31'),('end','2027-01-01')):
            d=base(); d['tax_year'][key]=v; self.rejects(d)
        d=base(); d['valuation_method']='fifo'; self.rejects(d)
    def test_first_qof_month_outside_tax_year(self):
        d=base(); d['first_qof_month']='2025-12'; self.rejects(d)
    def test_tests_count_dates_and_year_end(self):
        for dates in ([],['2026-01-01','2026-06-30','2026-12-31'],['2026-12-31','2026-12-31'],['2027-01-01','2026-12-31'],['2026-01-01','2026-06-30']):
            d=base(); d['tests']=[dict(d['tests'][0],date=dt) for dt in dates]; self.rejects(d)
    def test_assets_and_exclusion_denominator(self):
        for total,qozp in (('0','0'),('1','2')):
            d=base(); d['tests'][0].update(total_assets=total,qozp=qozp); self.rejects(d)
        d=exclusion(); d['tests'][0]['excluded_contributions'][0]['amount']='3000000'; self.rejects(d)
    def test_months_outside_year_and_repeated(self):
        for rows in ([row('2025-12')],[row('2026-10'),row('2026-10')]):
            d=base(); d['months']=rows; self.rejects(d)
    def test_month_qozp_above_total_assets_rejected(self):
        for total, qozp in (('1', '8500000'), ('0', '1')):
            d = base()
            d['months'] = [dict(row('2026-10'), total_assets=total, qozp=qozp)]
            self.rejects(d)
        d = base()
        d['months'] = [dict(row('2026-10'), total_assets='0', qozp='0')]
        self.assertTrue(evaluate(d))
    def test_improvement_id_basis_period_and_stated_ids(self):
        for field,value in (('id',''),('start_basis_building','0'),('period_end','2023-01-01')):
            d=base(); improvement(d); d['improvements'][0][field]=value; self.rejects(d)
        d=base(); improvement(d); d['improvements'].append(deepcopy(d['improvements'][0])); self.rejects(d)
        d=base(); improvement(d); d['stated']['improvement']={}; self.rejects(d)
