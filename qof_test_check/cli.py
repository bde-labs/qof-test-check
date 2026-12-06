import argparse
import json
import sys
from . import InputError, evaluate, parse_bytes


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', action='store_true')
    parser.add_argument('files', nargs='+', metavar='FILE')
    args = parser.parse_args(argv)
    findings = []
    bad = False
    for filename in args.files:
        try:
            with open(filename, 'rb') as source:
                results = evaluate(parse_bytes(source.read()))
        except (OSError, InputError) as exc:
            print(f'{filename}: input error: {exc}', file=sys.stderr)
            bad = True
            continue
        for result in results:
            result['file'] = filename
            findings.append(result)
            if not args.json:
                print(f'{filename} {result["check"]} {result["severity"]}: {result["message"]}')
    if args.json:
        print(json.dumps(findings, sort_keys=True))
    return 2 if bad else 1 if any(f['severity'] == 'error' for f in findings) else 0
