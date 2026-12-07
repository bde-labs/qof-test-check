import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from .inputs import InputError, obj, array, amount, rate, line, day, month, boolean


def add_months(d, n):
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    return date(y, m + 1, min(d.day, calendar.monthrange(y, m + 1)[1]))


def fifth_business_day(d, holidays):
    count = 0
    while True:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            count += 1
            if count == 5:
                return d


def round2(value):
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def show(value):
    if value is None:
        return 'blank'
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def evaluate(document):
    d = obj(document, 'tax_year first_qof_month valuation_method tests months reasonable_cause improvements holidays stated')
    year = obj(d['tax_year'], 'start end')
    beginning, end = day(year['start']), day(year['end'])
    if not beginning < end < add_months(beginning, 12):
        raise InputError('tax year')
    if d['valuation_method'] not in ('afs', 'alternative'):
        raise InputError('valuation method')
    start = month(d['first_qof_month']) if d['first_qof_month'] is not None else beginning
    if not beginning.replace(day=1) <= start <= end:
        raise InputError('first month')
    holidays = {day(x) for x in array(d['holidays'])}
    boolean(d['reasonable_cause'])
    tests = []
    for t in array(d['tests']):
        obj(t, 'date total_assets qozp excluded_contributions')
        dt, total, qozp = day(t['date']), amount(t['total_assets']), amount(t['qozp'])
        if not beginning <= dt <= end or total <= 0 or qozp > total:
            raise InputError('test assets or date')
        exclusions = []
        for e in array(t['excluded_contributions']):
            obj(e, 'amount received cash_held_from')
            exclusions.append((amount(e['amount']), day(e['received']), day(e['cash_held_from'])))
        tests.append((dt, total, qozp, exclusions))
    dates = [t[0] for t in tests]
    if len(tests) not in (1, 2) or len(set(dates)) != len(dates) or end not in dates:
        raise InputError('test dates')
    months = []
    for m in array(d['months']):
        obj(m, 'month total_assets qozp underpayment_rate')
        dt = month(m['month'])
        total, qozp, r = amount(m['total_assets']), amount(m['qozp']), rate(m['underpayment_rate'])
        if not beginning.replace(day=1) <= dt <= end:
            raise InputError('month outside year')
        if qozp > total:
            raise InputError('month assets')
        months.append((dt, total, qozp, r))
    if len({m[0] for m in months}) != len(months):
        raise InputError('repeated month')
    improvements = []
    for i in array(d['improvements']):
        obj(i, 'id start_basis_building additions rural_zone period_start period_end')
        ident = i['id']
        if not isinstance(ident, str) or not ident:
            raise InputError('improvement id')
        basis, additions = amount(i['start_basis_building']), amount(i['additions'])
        rural, a, b = boolean(i['rural_zone']), day(i['period_start']), day(i['period_end'])
        if basis <= 0 or b < a:
            raise InputError('improvement period or basis')
        improvements.append((ident, basis, additions, rural, a, b))
    ids = [i[0] for i in improvements]
    if len(set(ids)) != len(ids):
        raise InputError('repeated id')
    s = obj(d['stated'], 'first_test_date line9 line12 line14 meets penalty improvement')
    stated_date = day(s['first_test_date']) if s['first_test_date'] is not None else None
    lines = {k: line(s[k]) if s[k] is not None or k != 'line9' else None for k in ('line9', 'line12', 'line14')}
    boolean(s['meets'])
    stated_penalty = amount(s['penalty'])
    if not isinstance(s['improvement'], dict) or set(s['improvement']) != set(ids):
        raise InputError('stated improvement ids')
    for value in s['improvement'].values():
        boolean(value)
    findings = []
    def emit(check, severity, message):
        findings.append({'check': check, 'severity': severity, 'message': message})
    six_end = add_months(start, 6) - timedelta(days=1) if start.day == 1 else add_months(start - timedelta(days=1), 6)
    first = six_end if six_end < end else None
    if first != stated_date:
        emit('window', 'error', f'first 6-month test date: expected {show(first)}, stated {show(stated_date)}')
    expected_dates = {end} | ({first} if first else set())
    matching = set(dates) == expected_dates
    if not matching:
        fmt = lambda values: ','.join(str(x) for x in sorted(values))
        emit('window', 'error', f'test dates: expected {fmt(expected_dates)}, given {fmt(dates)}')
    ratios = {}
    # Validate denominators for all tests, even if the window does not match.
    refusals = []
    for dt, total, qozp, exclusions in tests:
        denominator = total
        for value, received, cash in exclusions:
            if received <= dt and received >= add_months(dt, -6) and cash <= fifth_business_day(received, holidays) and cash <= dt:
                denominator -= value
            else:
                refusals.append(f'exclusion refused: {value} received {received} for test {dt}')
        if denominator <= 0 or denominator < qozp:
            raise InputError('invalid denominator')
        ratios[dt] = qozp / denominator
    if matching:
        for message in refusals:
            emit('standard', 'error', message)
        l9 = round2(ratios[first]) if first else None
        l12 = round2(ratios[end])
        l14 = round2((l9 + l12) / 2) if first else l12
        exact = (ratios[first] + ratios[end]) / 2 if first else ratios[end]
        meets = l14 >= Decimal('0.90')
        if meets and exact < Decimal('0.90'):
            precise = exact.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
            emit('standard', 'warning', f'line 14 is {l14} after two-place rounding but the unrounded average is {precise}, below 0.90')
        for key, value in (('line9', l9), ('line12', l12), ('line14', l14)):
            stated = lines[key]
            if value is None and (stated is None or stated == 0):
                continue
            if value != stated:
                emit('standard', 'error', f'{key}: expected {show(value)}, stated {show(stated)}')
        if meets != s['meets']:
            emit('standard', 'error', f'meets: expected {show(meets)}, stated {show(s["meets"])}')
        penalty = Decimal('0.00')
        if not meets:
            for dt, total, qozp, r in months:
                if dt >= start.replace(day=1):
                    shortfall = max(Decimal(0), Decimal('0.90') * total - qozp)
                    penalty += (shortfall * r / 12).quantize(Decimal('0.01'), rounding=ROUND_CEILING)
        if d['reasonable_cause']:
            emit('penalty', 'info', 'reasonable cause claimed: no penalty applies if it is shown; the Part IV figure is still compared')
        if penalty != stated_penalty:
            emit('penalty', 'error', f'penalty: expected {penalty}, stated {stated_penalty}')
    for ident, basis, additions, rural, a, b in improvements:
        threshold = basis / 2 if rural else basis
        if b > add_months(a, 30):
            emit('improvement', 'error', f'{ident}: period {a} to {b} is longer than 30 months')
            met = False
        else:
            met = additions >= threshold
            if additions == threshold:
                emit('improvement', 'warning', f'{ident}: boundary: additions {additions} equal the threshold {threshold}; the statute says exceed, the regulation example treats equal as met')
        if s['improvement'][ident] != met:
            emit('improvement', 'error', f'{ident}: expected {show(met)}, stated {show(s["improvement"][ident])}')
    if matching:
        emit('summary', 'info', f'line9={show(l9)} line12={l12} line14={l14} meets={show(meets)} penalty={penalty}')
    else:
        emit('summary', 'info', 'standard not computed: test dates do not match the window')
    return findings
