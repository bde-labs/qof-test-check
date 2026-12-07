import unittest
from decimal import Decimal
from qof_test_check import evaluate, InputError
from qof_test_check.rules import round2


def base():
    return {'tax_year': {'start': '2026-01-01', 'end': '2026-12-31'}, 'first_qof_month': None, 'valuation_method': 'afs', 'tests': [{'date': dt, 'total_assets': '100000', 'qozp': '95000', 'excluded_contributions': []} for dt in ('2026-06-30', '2026-12-31')], 'months': [], 'reasonable_cause': False, 'improvements': [], 'holidays': [], 'stated': {'first_test_date': '2026-06-30', 'line9': '0.95', 'line12': '0.95', 'line14': '0.95', 'meets': True, 'penalty': '0.00', 'improvement': {}}}


def april():
    d = base(); d['first_qof_month'] = '2026-04'; d['tests'][0]['date'] = '2026-09-30'; d['stated']['first_test_date'] = '2026-09-30'
    return d


def exclusion():
    d = april(); d['tests'][0].update(total_assets='10000000', qozp='7400000', excluded_contributions=[{'amount': '2000000', 'received': '2026-06-15', 'cash_held_from': '2026-06-22'}]); d['stated'].update(line9='0.93', line14='0.94')
    return d


def failing():
    d = base()
    for t in d['tests']: t['qozp'] = '85000'
    d['stated'].update(line9='0.85', line12='0.85', line14='0.85', meets=False)
    return d


def row(m):
    return {'month': m, 'total_assets': '10000000', 'qozp': '8500000', 'underpayment_rate': '0.07'}


def improvement(d, additions='4000000', rural=False, a='2024-01-15', b='2026-07-15', stated=True):
    d['improvements'] = [{'id':'a', 'start_basis_building':'4000000', 'additions': additions, 'rural_zone':rural, 'period_start':a, 'period_end':b}]; d['stated']['improvement'] = {'a':stated}


class RulesTests(unittest.TestCase):
    def results(self, d, expected=(), summary='line9=0.95 line12=0.95 line14=0.95 meets=true penalty=0.00'):
        actual = [(f['check'], f['severity'], f['message']) for f in evaluate(d)]
        self.assertEqual(actual, list(expected) + [('summary', 'info', summary)])

    def refused(self, d, received):
        self.results(d, [
            ('standard', 'error', f'exclusion refused: 2000000 received {received} for test 2026-09-30'),
            ('standard', 'error', 'line9: expected 0.74, stated 0.93'),
            ('standard', 'error', 'line14: expected 0.85, stated 0.94'),
            ('standard', 'error', 'meets: expected false, stated true'),
        ], 'line9=0.74 line12=0.95 line14=0.85 meets=false penalty=0.00')

    def test_round_half_up_example_6(self):
        self.assertEqual([round2(Decimal(x)/100000) for x in ('89500','89400')], [Decimal('.90'), Decimal('.89')])
    def test_base_document_meets_with_summary_only(self): self.results(base())
    def test_average_0905_rounds_to_091(self):
        d=base(); d['tests'][0]['qozp']='85000'; d['tests'][1]['qozp']='96000'; d['stated'].update(line9='0.85',line12='0.96',line14='0.91')
        self.results(d, summary='line9=0.85 line12=0.96 line14=0.91 meets=true penalty=0.00')
    def test_rounding_pass_warning_two_tests(self):
        d=base(); d['tests'][0]['qozp']='88000'; d['tests'][1]['qozp']='91000'; d['stated'].update(line9='0.88',line12='0.91',line14='0.90')
        self.results(d, [('standard','warning','line 14 is 0.90 after two-place rounding but the unrounded average is 0.8950, below 0.90')], 'line9=0.88 line12=0.91 line14=0.90 meets=true penalty=0.00')
    def test_rounding_pass_warning_year_end_only(self):
        d=base(); d['first_qof_month']='2026-07'; d['tests']=d['tests'][1:]; d['tests'][0]['qozp']='89500'; d['stated'].update(first_test_date=None,line9=None,line12='0.90',line14='0.90')
        self.results(d, [('standard','warning','line 14 is 0.90 after two-place rounding but the unrounded average is 0.8950, below 0.90')], 'line9=blank line12=0.90 line14=0.90 meets=true penalty=0.00')
    def test_window_april_sept_30(self): self.results(april())
    def test_window_june_nov_30(self):
        d=april(); d['first_qof_month']='2026-06'; d['tests'][0]['date']='2026-11-30'; d['stated']['first_test_date']='2026-11-30'; self.results(d)
    def test_window_july_no_six_month_test(self):
        d=base(); d['first_qof_month']='2026-07'; d['tests']=d['tests'][1:]; d['stated'].update(first_test_date=None,line9=None)
        self.results(d, summary='line9=blank line12=0.95 line14=0.95 meets=true penalty=0.00')
    def test_window_mid_month_tax_year_without_first_qof_month(self):
        d=base(); d['tax_year']['start']='2026-01-15'; d['tests'][0]['date']='2026-07-14'; d['stated']['first_test_date']='2026-07-14'
        self.results(d)
    def test_window_mid_month_tax_year_with_explicit_first_qof_month(self):
        d=base(); d['tax_year']['start']='2026-01-15'; d['first_qof_month']='2026-01'; d['tests'][0]['date']='2026-06-30'; d['stated']['first_test_date']='2026-06-30'
        self.results(d)
    def test_window_month_end_start_clamps_after_day_subtraction(self):
        for start_dt, end_dt, expected_first in (
            ('2026-08-29', '2027-08-28', '2027-02-28'),
            ('2026-08-31', '2027-08-30', '2027-02-28'),
            ('2026-03-01', '2027-02-28', '2026-08-31'),
        ):
            d=base(); d['tax_year']={'start': start_dt, 'end': end_dt}; d['tests'][0]['date']=expected_first; d['tests'][1]['date']=end_dt; d['stated']['first_test_date']=expected_first
            self.results(d)
    def test_window_stated_date_mismatch_error(self):
        d=april(); d['stated']['first_test_date']='2026-06-30'; self.results(d, [('window','error','first 6-month test date: expected 2026-09-30, stated 2026-06-30')])
    def test_window_test_dates_mismatch_skips_standard(self):
        d=base(); d['first_qof_month']='2026-04'; d['stated']['first_test_date']='2026-09-30'
        self.results(d, [('window','error','test dates: expected 2026-09-30,2026-12-31, given 2026-06-30,2026-12-31')], 'standard not computed: test dates do not match the window')
    def test_line9_expected_blank_accepts_null_or_zero_and_flags_value(self):
        d=base(); d['first_qof_month']='2026-07'; d['tests']=d['tests'][1:]; d['tests'][0]['qozp']='89500'; d['stated'].update(first_test_date=None,line12='0.90',line14='0.90')
        warning=('standard','warning','line 14 is 0.90 after two-place rounding but the unrounded average is 0.8950, below 0.90')
        summary='line9=blank line12=0.90 line14=0.90 meets=true penalty=0.00'
        for v in (None,'0','0.00'):
            d['stated']['line9']=v; self.results(d, [warning], summary)
        d['stated']['line9']='0.90'; self.results(d, [warning,('standard','error','line9: expected blank, stated 0.90')], summary)
    def test_line9_stated_blank_error(self):
        d=base(); d['stated']['line9']=None; self.results(d, [('standard','error','line9: expected 0.95, stated blank')])
    def test_line12_line14_meets_mismatch_errors(self):
        d=base(); d['stated'].update(line12='0.96',line14='0.96',meets=False)
        self.results(d, [('standard','error','line12: expected 0.95, stated 0.96'),('standard','error','line14: expected 0.95, stated 0.96'),('standard','error','meets: expected true, stated false')])
    def test_stated_line_compares_as_decimal(self):
        d=base(); d['stated']['line12']='0.950'; self.results(d)
    def test_exclusion_fifth_business_day_allowed(self): self.results(exclusion(), summary='line9=0.93 line12=0.95 line14=0.94 meets=true penalty=0.00')
    def test_exclusion_sixth_business_day_refused(self):
        d=exclusion(); d['tests'][0]['excluded_contributions'][0]['cash_held_from']='2026-06-23'; self.refused(d, '2026-06-15')
    def test_exclusion_july_cash_refused(self):
        d=exclusion(); d['tests'][0]['excluded_contributions'][0]['cash_held_from']='2026-07-01'; self.refused(d, '2026-06-15')
    def test_exclusion_holiday_moves_fifth_business_day(self):
        d=exclusion(); d['holidays']=['2026-06-19']; d['tests'][0]['excluded_contributions'][0]['cash_held_from']='2026-06-23'; self.results(d, summary='line9=0.93 line12=0.95 line14=0.94 meets=true penalty=0.00')
    def test_exclusion_six_month_boundary(self):
        d=exclusion(); e=d['tests'][0]['excluded_contributions'][0]; e.update(received='2026-03-30',cash_held_from='2026-04-06'); self.results(d, summary='line9=0.93 line12=0.95 line14=0.94 meets=true penalty=0.00')
        e.update(received='2026-03-29',cash_held_from='2026-04-03'); self.refused(d, '2026-03-29')
    def test_exclusion_cash_after_test_date_refused(self):
        d=exclusion(); d['tests'][0]['excluded_contributions'][0].update(received='2026-09-28',cash_held_from='2026-10-01'); self.refused(d, '2026-09-28')
    def test_exclusion_received_after_test_refused(self):
        d=exclusion(); d['tests'][0]['excluded_contributions'][0].update(received='2026-10-01',cash_held_from='2026-10-01'); self.refused(d, '2026-10-01')
    def test_penalty_three_months_rounded_up(self):
        d=failing(); d['months']=[row('2026-'+m) for m in ('10','11','12')]; d['stated']['penalty']='8750.01'; self.results(d, summary='line9=0.85 line12=0.85 line14=0.85 meets=false penalty=8750.01')
        d['months']=d['months'][:1]; d['stated']['penalty']='2916.67'; self.results(d, summary='line9=0.85 line12=0.85 line14=0.85 meets=false penalty=2916.67')
    def test_penalty_zero_shortfall_and_reasonable_cause_info(self):
        d=failing(); d['months']=[row('2026-10')]; d['months'][0]['qozp']='9000000'; d['reasonable_cause']=True
        self.results(d, [('penalty','info','reasonable cause claimed: no penalty applies if it is shown; the Part IV figure is still compared')], 'line9=0.85 line12=0.85 line14=0.85 meets=false penalty=0.00')
    def test_penalty_skips_months_before_first_qof_month(self):
        d=failing(); d['first_qof_month']='2026-04'; d['tests'][0]['date']='2026-09-30'; d['stated'].update(first_test_date='2026-09-30',penalty='2916.67'); d['months']=[row('2026-03'),row('2026-04')]; self.results(d, summary='line9=0.85 line12=0.85 line14=0.85 meets=false penalty=2916.67')
    def test_penalty_zero_when_meets(self):
        d=base(); d['months']=[row('2026-10')]; self.results(d)
    def test_penalty_mismatch_error(self):
        d=failing(); d['months']=[row('2026-10')]; self.results(d, [('penalty','error','penalty: expected 2916.67, stated 0.00')], 'line9=0.85 line12=0.85 line14=0.85 meets=false penalty=2916.67')
    def test_improvement_boundary_met_not_met(self):
        d=base(); improvement(d); self.results(d, [('improvement','warning','a: boundary: additions 4000000 equal the threshold 4000000; the statute says exceed, the regulation example treats equal as met')])
        improvement(d,'4000001'); self.results(d); improvement(d,'3999999',stated=False); self.results(d)
    def test_improvement_rural_half_threshold(self):
        d=base(); improvement(d,'2000000',True); self.results(d, [('improvement','warning','a: boundary: additions 2000000 equal the threshold 2000000; the statute says exceed, the regulation example treats equal as met')])
        improvement(d,'2000001',True); self.results(d)
    def test_improvement_30_month_limit(self):
        d=base(); improvement(d,'4000001'); self.results(d); improvement(d,'4000001',b='2026-07-16',stated=False)
        self.results(d, [('improvement','error','a: period 2024-01-15 to 2026-07-16 is longer than 30 months')])
    def test_improvement_30_month_clamp_and_stated_mismatch(self):
        d=base(); improvement(d,'4000001',a='2024-08-31',b='2027-02-28'); self.results(d); improvement(d,'4000001',a='2024-08-31',b='2027-03-01')
        self.results(d, [('improvement','error','a: period 2024-08-31 to 2027-03-01 is longer than 30 months'),('improvement','error','a: expected false, stated true')])
