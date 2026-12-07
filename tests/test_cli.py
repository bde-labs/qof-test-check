import contextlib
import io
import json
import unittest
from unittest.mock import patch
from qof_test_check.cli import main

VALID = '''samples/valid.json standard warning: line 14 is 0.90 after two-place rounding but the unrounded average is 0.8925, below 0.90
samples/valid.json improvement warning: bldg-b: boundary: additions 2000000.00 equal the threshold 2000000.00; the statute says exceed, the regulation example treats equal as met
samples/valid.json summary info: line9=0.93 line12=0.86 line14=0.90 meets=true penalty=0.00
'''
FAIL = '''samples/fail.json window error: first 6-month test date: expected 2026-09-30, stated 2026-06-30
samples/fail.json standard error: line12: expected 0.85, stated 0.86
samples/fail.json penalty info: reasonable cause claimed: no penalty applies if it is shown; the Part IV figure is still compared
samples/fail.json penalty error: penalty: expected 8750.01, stated 11666.68
samples/fail.json improvement error: bldg-c: expected false, stated true
samples/fail.json summary info: line9=0.85 line12=0.85 line14=0.85 meets=false penalty=8750.01
'''

class CliTests(unittest.TestCase):
    def run_cli(self, args):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): result=main(args)
        return result,out.getvalue(),err.getvalue()
    def test_cli_valid_sample_output_and_exit_0(self): self.assertEqual(self.run_cli(['samples/valid.json']),(0,VALID,''))
    def test_cli_fail_sample_output_and_exit_1(self): self.assertEqual(self.run_cli(['samples/fail.json']),(1,FAIL,''))
    def test_cli_input_errors_exit_2(self):
        for path in ('samples/bad_json.json','samples/outside_year.json','samples','samples/missing.json'):
            code,out,err=self.run_cli([path]); self.assertEqual((code,out),(2,'')); self.assertTrue(err.startswith(path+': input error: '))
    def test_cli_mixed_files_exit_2_still_prints_valid(self):
        code,out,err=self.run_cli(['samples/valid.json','samples/bad_json.json']); self.assertEqual((code,out),(2,VALID)); self.assertTrue(err.startswith('samples/bad_json.json: input error: '))
        real_open = open
        def open_input(path, mode):
            if path == 'oversized.json':
                return io.BytesIO(b'{"tax_year":' + b'1' * 5000 + b'}')
            return real_open(path, mode)
        with patch('builtins.open', side_effect=open_input):
            code,out,err=self.run_cli(['oversized.json','samples/valid.json'])
        self.assertEqual((code,out),(2,VALID))
        self.assertTrue(err.startswith('oversized.json: input error: '))
    def test_cli_json_output(self):
        code,out,err=self.run_cli(['--json','samples/valid.json']); expected=[]
        for line in VALID.splitlines():
            filename,check,rest=line.split(' ',2); severity,message=rest.split(': ',1); expected.append(dict(file=filename,check=check,severity=severity,message=message))
        self.assertEqual((code,out,err),(0,json.dumps(expected,sort_keys=True)+'\n',''))
    def test_cli_no_files_usage_exit_2(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm: main([])
        self.assertEqual(cm.exception.code,2)
