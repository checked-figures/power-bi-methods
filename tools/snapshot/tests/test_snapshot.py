"""Run from the snapshot folder:  py -m unittest discover tests

The three JSON files in data/ are real results from the Example Bookshop Checks sample in Power BI Desktop.
after_fault.json stands in for a real change: after_fault.dax redefines the changed measure and every measure
that uses it inside the query, so the saved model was never altered. All other results here are made by editing those files.
"""
import contextlib
import csv
import io
import json
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import snapshot  # noqa: E402

DATA = HERE / 'data'
BOOKSHOP = DATA / 'Bookshop.SemanticModel'
HEAD = 'measure,slice,member,before,after\n'


def run(*args):
    """(exit code, everything printed)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = snapshot.main([str(a) for a in args])
    return code, out.getvalue()


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = pathlib.Path(temp.name)
        self.out = self.tmp / 'check'

    def ok(self, result, code=0, *texts):
        self.assertEqual(result[0], code, result[1])
        for t in texts:
            self.assertIn(t, result[1])

    def file(self, name, text):
        path = self.tmp / name
        path.write_bytes(text.encode('utf-8'))
        return path


# ------------------------------------------------------------ reading a model

TRICKY = {
    'tables/Sales.tmdl': """
table Sales
	lineageTag: 1

	/// A description that mentions [Ghost] and measure 'Fake' = 1
	measure Base = SUM( Sales[Amount] )
		formatString: 0

	measure 'Reader''s Pick' = ```
			
			VAR x = [Base]   
			
			RETURN x
			```
		formatString: 0

	measure 'Only Mentioned' =
			// [Base] is not used
			-- nor here: [Base]
			/* or here:
			   [Base] */
			"[Base]" & " and ""[Base]"" too"

	measure 'Uses Pick' = 1 +

			[reader's pick]
		displayFolder: a

	measure Qualified = 'Sales'[Base] + 1

	measure 'Styled' = 1
		formatStringDefinition = IF( [Base] > 1, "0", "0.0" )

	measure 'Odd ]Name' = 2

	measure 'Uses Odd' = [Odd ]]Name]

	measure 'Flagged Rows' = COUNTROWS( FILTER( ALL( Sales ), Sales[Is Big] ) )

	measure 'Loose' = SUMX( Sales, [Is Big] + [Nowhere] )

	measure 'Clocked' = IF( TODAY() > DATE( 2026, 1, 1 ), [Base] )

	measure 'Via Table' = COUNTROWS( 'Top Books' )

	measure 'Via Function' = Twice( 3 )

	column Amount
		dataType: int64
		sourceColumn: Amount

	column 'Is Big' = [Base] > 10
		dataType: boolean

	column Key
		dataType: string
		sourceColumn: Key

	partition Sales = m
		mode: import
		source =
				let
				    measure = "column 'Nope' = [Base]"
				in
				    measure
""",
    'tables/Top Books.tmdl': """
table 'Top Books'

	column Title
		dataType: string
		sourceColumn: [Title]

	partition 'Top Books' = calculated
		mode: import
		source = ADDCOLUMNS( VALUES( Sales[Key] ), "@v", [Base], "@w", [@v] )
""",
    'tables/Periods.tmdl': """
table Periods

	calculationGroup

		calculationItem 'Plus Base' = SELECTEDMEASURE() + [Base]

	column Period
		dataType: string
		sourceColumn: Name
""",
    'functions.tmdl': "function Twice =\n\t\t( n ) => n * 2 + [Base]\n",
    'roles/Shop.tmdl': "role Shop\n\tmodelPermission: read\n\n\ttablePermission Sales = [Base] > 0\n",
    'relationships.tmdl': "relationship 12-ab\n\tfromColumn: Sales.'Is Big'\n\ttoColumn: 'Top Books'.Title\n",
}


class ReadingTheModel(Case):
    def model(self, files=TRICKY):
        for name, text in files.items():
            path = self.tmp / 'X.SemanticModel' / 'definition' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
        return self.tmp / 'X.SemanticModel'

    def users(self, name):
        m = snapshot.Model(self.model())
        found = m.reach(m.find_measure(name).key, True)
        return {m.objects[k].label: (d, sure) for k, (d, _, sure) in found.items()}

    def test_who_uses_a_measure(self):
        users = self.users('Base')
        for name in ("Reader's Pick", 'Qualified', 'Clocked', 'Sales[Is Big]', 'Top Books', 'Twice',
                     'Plus Base (in Periods)', 'of Styled', 'Shop, on Sales'):
            self.assertEqual(users.get(name), (1, True), name)
        for name in ('Uses Pick', 'Flagged Rows', 'Via Table', 'Via Function'):
            self.assertEqual(users.get(name), (2, True), name)
        self.assertEqual(users.get('Loose'), (2, False))             # rests on an unqualified name
        for name in ('Only Mentioned', 'Styled', 'Uses Odd', 'Odd ]Name', 'Fake', 'Sales[Nope]'):
            self.assertNotIn(name, users)

    def test_bracket_in_a_name(self):
        self.assertEqual(self.users('Odd ]Name'), {'Uses Odd': (1, True)})

    def test_uncertain_names_are_listed(self):
        r = run('depends', '--model', self.model(), '--measure', 'Base')
        self.ok(r, 0, '[Is Big] in measure Loose: no measure has this name; could be Sales[Is Big]',
                '[Nowhere] in measure Loose', 'used in a relationship', 'calculation item uses', 'role filter uses')
        self.assertNotIn('[@v]', r[1])

    def test_same_name_as_a_column_is_uncertain(self):
        files = {'t.tmdl': "table A\n\tmeasure Price = 1\n\tmeasure Uses = [Price]\n\ntable B\n\tcolumn Price\n\t\tdataType: int64\n"}
        self.ok(run('depends', '--model', self.model(files), '--measure', 'Price'), 0,
                'Measure: Uses - directly', 'counted as the measure, but could be B[Price]')

    def test_depends_on_the_sample(self):
        self.ok(run('depends', '--model', BOOKSHOP, '--measure', 'sales last year'), 0,
                'Used by: 2', 'Months Up on Last Year - through Change on Last Year')

    def test_plan_notes_what_the_query_cannot_show(self):
        self.ok(run('plan', '--model', self.model(), '--out', self.out, '--changed', 'Base', '--by', "'Top Books'[Title]"), 0,
                'clock or a random number', 'Clocked', 'calculated table Top Books', 'Loose (may use it)')

    def test_bad_input_cannot_run(self):
        self.ok(run('depends', '--model', self.tmp, '--measure', 'x'), 3, 'no "definition" folder')
        self.ok(run('depends', '--model', BOOKSHOP, '--measure', 'Sales Last'), 3, 'Similar names: Sales Last Year')
        self.ok(run('plan', '--model', BOOKSHOP, '--out', self.out, '--changed', 'Sales Amount', '--by', 'Sales[Nope]'), 3, 'no such column')
        self.ok(run('depends', '--nonsense'), 3)
        self.ok(run('depends', '--model', self.model({'t.tmdl': 'table A\n\tmeasure M = ```\n\t\t\t1\n'}), '--measure', 'M'), 3, 'never closed')
        self.ok(run('depends', '--model', self.model({'t.tmdl': 'table A\n    measure M = 1\n'}), '--measure', 'M'), 3, 'spaces')


# ------------------------------------------------------------ results

class Results(Case):
    def setUp(self):
        super().setUp()
        self.ok(run('plan', '--model', BOOKSHOP, '--out', self.out, '--changed', 'Sales Last Year', '--by', 'Sales[Month]', '--all'))
        self.plan = json.loads((self.out / 'plan.json').read_text(encoding='utf-8'))
        self.column = {m['name']: m['column'] for m in self.plan['measures']}

    def rows(self, name):
        """A recorded result, stamped with today's plan so a change to the query wording does not break the tests."""
        rows = json.loads((DATA / f'{name}.json').read_text(encoding='utf-8'))
        return [{**r, '[Plan]': self.plan['plan']} for r in rows]

    def collect(self, phase, rows, name='raw.json'):
        return run('collect', '--out', self.out, '--phase', phase, '--results', self.file(name, json.dumps(rows)))

    def compare(self, expected=None):
        if expected is None:
            return run('compare', '--out', self.out)
        return run('compare', '--out', self.out, '--expected', self.file('expected.csv', expected))

    def both(self, after):
        self.ok(self.collect('before', self.rows('before')))
        self.ok(self.collect('after', after))

    def report(self):
        return (self.out / 'report.md').read_text(encoding='utf-8')

    def test_queries_are_identical(self):
        self.assertEqual((self.out / 'before.dax').read_bytes(), (self.out / 'after.dax').read_bytes())

    def test_the_write_up(self):
        """38 of 125 figures move, only 12 were expected."""
        self.both(self.rows('after_fault'))
        self.ok(run('compare', '--out', self.out, '--expected', HERE.parent / 'expected.csv'), 1,
                'STOP: 38 of 125 figures moved', '26 moved that were not expected')
        self.assertIn('| Change on Last Year | Total | Total | 558 | 145128 |', self.report())
        self.assertIn('Was the data refreshed', self.report())
        self.assertIn('1e-12', self.report())

    def test_review_without_an_expected_file(self):
        self.both(self.rows('after_fault'))
        self.ok(self.compare(), 2, 'REVIEW: 38 of 125')

    def test_all_moves_expected_is_a_pass(self):
        self.both(self.rows('after_fault'))
        text = (HERE.parent / 'expected.csv').read_text(encoding='utf-8')
        for m in ('Change on Last Year', 'Months Up on Last Year'):
            text += f'{m},Total,Total,*,*\n' + ''.join(f"{m},'Sales'[Month],2025-{i:02}-01,BLANK,*\n" for i in range(1, 13))
        self.ok(self.compare(text), 0, 'PASS: 38 of 125 figures moved, all as expected')

    def test_undo(self):
        """After an undo, collect 'after' again and expect nothing to move."""
        self.both(self.rows('after_fault'))
        self.ok(self.compare(HEAD), 1)
        self.ok(self.collect('after', self.rows('after_undo')), 0, 'This replaces the after result collected earlier')
        self.ok(self.compare(HEAD), 0, 'PASS: none of 125 figures moved, and none was expected to')

    def test_the_baseline_is_protected(self):
        self.both(self.rows('after_fault'))
        kept = (self.out / 'before.json').read_bytes()
        self.ok(self.collect('before', self.rows('before')), 3, 'baseline')
        self.ok(self.collect('after', self.rows('after_undo')[:5]), 3)          # a failed after still protects it
        self.ok(self.collect('before', self.rows('before')), 3, 'baseline')
        self.assertEqual((self.out / 'before.json').read_bytes(), kept)

    def test_before_can_be_repeated_until_there_is_an_after(self):
        self.ok(self.collect('before', self.rows('before')))
        self.ok(self.collect('before', self.rows('before')), 0, 'replaces the before result')

    def test_a_new_plan_drops_old_results(self):
        self.both(self.rows('after_undo'))
        self.ok(run('plan', '--model', BOOKSHOP, '--out', self.out, '--changed', 'Sales Last Year', '--by', 'Sales[Month]', '--all'))
        self.ok(self.compare(HEAD), 3, 'No before result')
        self.ok(self.collect('before', self.rows('before')))

    def test_expected_move_that_did_not_happen(self):
        self.both(self.rows('after_undo'))
        self.ok(run('compare', '--out', self.out, '--expected', HERE.parent / 'expected.csv'), 1, '12 expected moves did not happen')

    def test_wrong_value(self):
        self.both(self.rows('after_fault'))
        self.ok(self.compare(HEAD + 'Sales Last Year,Sales[Month],2025-01-01,0,0.5\n'), 1, '1 moved from or to a different value')

    def test_star_means_every_member(self):
        self.both(self.rows('after_fault'))
        self.ok(self.compare(HEAD + 'Sales Last Year,Sales[Month],*,*,*\n'), 1, '12 expected moves did not happen')

    def test_bad_expected_file_cannot_run(self):
        self.both(self.rows('after_fault'))
        for text in ('', 'nonsense\n', HEAD + 'Nope,Total,Total,*,*\n', HEAD + 'Sales Amount,Nope,Total,*,*\n',
                     HEAD + 'Sales Amount,Sales[Month],01/01/2025,*,*\n', HEAD + 'Sales Amount,Total,Total,5,5\n',
                     HEAD + 'Sales Amount,Total,Total,five,*\n', HEAD + 'Sales Amount,Total\n'):
            self.ok(self.compare(text), 3)
            self.assertIn('COULD NOT RUN', self.report())

    def test_damaged_results_cannot_run(self):
        good, c = self.rows('before'), self.column['Sales Amount']

        def edit(i, **change):
            rows = [dict(r) for r in good]
            for k, v in change.items():
                k = f'[{k.replace("_", " ")}]'
                rows[i].pop(k) if v is KeyError else rows[i].update({k: v})
            return rows
        cases = {
            'short': good[:-3], 'no total': [r for r in good if r['[Slice]'] != 'Total'], 'empty': [], 'extra row': good + [good[0]],
            'another member': good + [{**good[0], '[Member]': '2030-01-01 00:00:00'}],
            'missing measure': [{k: v for k, v in r.items() if k not in (f'[{c}]', f'[{c} state]')} for r in good],
            'extra measure': edit(0, M99=1), 'other plan': edit(0, Plan='abc'), 'no value': edit(0, **{c: None}),
            'value gone': edit(0, **{c: KeyError}), 'no state': edit(0, **{c + '_state': None}), 'NaN': edit(0, **{c: 'NaN'}),
            'Infinity': edit(0, **{c: 'Infinity'}), 'error text': edit(0, **{c: '#ERROR'}), 'formatted': edit(0, **{c: '9,100'}),
            'error state': edit(0, **{c + '_state': 'error'}),
        }
        for name, rows in cases.items():
            with self.subTest(name):
                self.ok(self.collect('before', rows), 3, 'COULD NOT RUN')
                self.assertFalse((self.out / 'before.json').exists())
        whole = json.dumps(good)
        for name, text in {'cut.json': whole[:len(whole) // 2], 'error.json': '{"error": {"message": "Calculation error in measure"}}',
                           'two.json': json.dumps({'results': [{'tables': [{'rows': good}, {'rows': good}]}]}), 'x.txt': whole}.items():
            with self.subTest(name):
                self.ok(run('collect', '--out', self.out, '--phase', 'before', '--results', self.file(name, text)), 3)

    def test_changed_members_cannot_run(self):
        rows = self.rows('after_undo')
        next(r for r in rows if r['[Member]'].startswith('2026-12'))['[Member]'] = '2027-01-01 00:00:00'
        self.both(rows)
        self.ok(self.compare(HEAD), 3, 'gone: 2026-12-01; new: 2027-01-01')

    def test_same_result_twice_cannot_run(self):
        self.both(self.rows('before'))
        self.ok(self.compare(HEAD), 3, 'not later than the before query')

    def test_blank_zero_and_empty_text_in_every_format(self):
        rows, c = self.rows('before'), self.column
        rows[0].update({f'[{c["Sales Amount"]}]': 0, f'[{c["Sales Target"]}]': '', f'[{c["Sales Target"]} state]': 'text'})

        def table(delimiter):
            f = io.StringIO(newline='')
            w = csv.DictWriter(f, list(rows[0]), delimiter=delimiter)
            w.writeheader()
            w.writerows(rows)                    # None is written as nothing, exactly like empty text
            return f.getvalue()
        no_nulls = [{k: v for k, v in r.items() if v is not None} for r in rows]
        files = {'a.json': json.dumps(rows), 'b.json': json.dumps({'results': [{'tables': [{'rows': no_nulls}]}]}),
                 'c.csv': table(','), 'd.csv': '\ufeff' + table(';').replace('[', '').replace(']', '').replace('SalesMonth', 'Sales[Month]'),
                 'e.tsv': table('\t'), 'zero_for_blank.json': json.dumps([{k: 0 if v is None else v for k, v in r.items()} for r in rows])}
        stored = set()
        for name, text in files.items():
            with self.subTest(name):
                self.ok(run('collect', '--out', self.out, '--phase', 'before', '--results', self.file(name, text)))
                stored.add((self.out / 'before.json').read_text(encoding='utf-8'))
        self.assertEqual(len(stored), 1)
        first = json.loads(stored.pop())['cells']['Sales[Month]']['2025-01-01']
        self.assertEqual([first['Sales Last Year'], first['Sales Amount'], first['Sales Target']], [['blank', None], ['number', 0.0], ['text', '']])

    def test_text_exact_and_numbers_with_tolerance(self):
        a, b, c = self.rows('before'), self.rows('after_undo'), self.column['Sales Target']
        for rows, text in ((a, "<b>Up</b>\n"), (b, "<b>up</b>\n")):
            rows[0].update({f'[{c}]': text, f'[{c} state]': 'text'})
        b[1][f'[{self.column["Sales Amount"]}]'] *= 1 + 1e-14        # rounding noise
        self.ok(self.collect('before', a))
        self.ok(self.collect('after', b))
        self.ok(self.compare(), 2, 'REVIEW: 1 of 125')
        self.ok(self.compare(HEAD + 'Sales Target,Sales[Month],2025-01-01,*,*\n'), 0)
        self.assertFalse(snapshot.same(['number', 2e9], ['number', 2e9 + 1]))
        self.assertFalse(snapshot.same(['number', 0.0], ['blank', None]))


if __name__ == '__main__':
    unittest.main()
