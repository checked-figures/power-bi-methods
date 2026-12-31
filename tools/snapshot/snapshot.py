"""Before-and-after snapshot for a Power BI model change, with a dependency list.

It reads a model saved as TMDL, writes a DAX query, and compares two results of that query.
It never connects to Power BI and never changes a model: you run the query and save the result.

  py snapshot.py depends --model <X.SemanticModel> --measure "Name"
  py snapshot.py plan    --model <X.SemanticModel> --out <folder> --changed "Name" --by "Table[Column]" [--all]
  py snapshot.py collect --out <folder> --phase before|after --results <file.csv|file.tsv|file.json>
  py snapshot.py compare --out <folder> [--expected expected.csv]

Exit codes: 0 PASS (or the step worked), 1 STOP, 2 REVIEW, 3 could not run.
Python 3.10 or later, standard library only. See README.md for a worked example and the limits.
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import pathlib
import re
import sys
from collections import deque

PASS, STOP, REVIEW, CANNOT = 0, 1, 2, 3
REL_TOL, ABS_TOL = 1e-12, 1e-9
TOTAL = 'Total'
BLANK_MEMBER, EMPTY_MEMBER = '(blank)', '(empty text)'


class CannotRun(Exception):
    """The step cannot give a trustworthy answer. Always ends with exit code 3."""


# ---------------------------------------------------------------- 1. Read TMDL

TMDL_NAME = r"(?:'((?:[^']|'')+)'|([^\s=':]+))"
DECLARATION = re.compile(r'(\w+)\s+' + TMDL_NAME + r'\s*(?:=(.*))?$')
ASSIGNMENT = re.compile(r'(\w+)\s*=(.*)$')
RELATIONSHIP_END = re.compile(r"(?:'((?:[^']|'')+)'|([^\s=':.]+))\.(?:'((?:[^']|'')+)'|([^\s=':.]+))")
# Properties that hold DAX but are not the value of a measure.
DAX_PROPERTIES = {
    'formatstringdefinition': 'Format string', 'detailrowsdefinition': 'Detail rows',
    'defaultdetailrowsdefinition': 'Detail rows', 'targetexpression': 'KPI target',
    'statusexpression': 'KPI status', 'trendexpression': 'KPI trend',
    'noselectionexpression': 'No-selection expression',
    'multipleoremptyselectionexpression': 'Multiple-selection expression',
}


def either(quoted, bare):
    return quoted.replace("''", "'") if quoted else bare


def indent_of(line):
    return len(line) - len(line.lstrip('\t'))


def parse_tmdl(text, where):
    """Return a flat list of nodes: dict(word, name, expr, props, parent)."""
    lines = text.replace('\r\n', '\n').split('\n')
    nodes, stack, i = [], [], 0          # stack holds (indent, node)

    def expression(first, depth, i):
        """The text after '=': on the same line, on deeper lines below, or between triple backticks."""
        first = first.strip()
        if first == '```':
            start, out = i, []
            while i < len(lines) and lines[i].strip() != '```':
                out.append(lines[i])
                i += 1
            if i == len(lines):
                raise CannotRun(f'{where}, line {start}: an expression opened with ``` is never closed.')
            return '\n'.join(out), i + 1
        out = [first] if first else []
        while i < len(lines) and (not lines[i].strip() or indent_of(lines[i]) >= depth + 2):
            out.append(lines[i])
            i += 1
        return '\n'.join(out).strip(), i

    while i < len(lines):
        line = lines[i]
        i += 1
        body = line.strip()
        if not body or body.startswith('///'):
            continue
        depth = indent_of(line)
        if line[depth] == ' ':
            raise CannotRun(f'{where}, line {i}: indented with spaces. This tool reads TMDL as saved by '
                            'Power BI Desktop, which uses tabs.')
        while stack and stack[-1][0] >= depth:
            stack.pop()
        parent = stack[-1][1] if stack else None
        if re.match(r'\w+:(\s|$)', body):
            key, value = body.split(':', 1)
            if parent:
                parent['props'][key.lower()] = value.strip()
            continue
        name = expr = None
        if m := ASSIGNMENT.match(body):
            expr, i = expression(m[2], depth, i)
        elif m := DECLARATION.match(body):
            name = either(m[2], m[3])
            if m[4] is not None:
                expr, i = expression(m[4], depth, i)
        elif re.match(r'(table|measure|column|calculationItem|function)\s', body, re.I) or '```' in body:
            raise CannotRun(f'{where}, line {i}: cannot read "{body[:80]}".')
        word = m[1] if m else body.split()[0]
        node = dict(word=word.lower(), name=name, expr=expr, props={}, parent=parent)
        nodes.append(node)
        stack.append((depth, node))
    return nodes


class Obj:
    def __init__(self, key, kind, label, table=None, expr=None):
        self.key, self.kind, self.label, self.table, self.expr = key, kind, label, table, expr


class Model:
    """Objects and the links between them. Names are matched without regard to case, as DAX does."""

    def __init__(self, folder):
        root = pathlib.Path(folder)
        definition = root / 'definition'
        if not definition.is_dir():
            raise CannotRun(f'{root} has no "definition" folder. Point --model at the .SemanticModel folder of a '
                            'Power BI project (.pbip) saved in TMDL format.')
        self.objects, self.columns, self.relationship_columns = {}, {}, set()
        for path in sorted(definition.rglob('*.tmdl')):
            if 'cultures' in [p.lower() for p in path.relative_to(definition).parts]:
                continue
            try:
                text = path.read_text(encoding='utf-8-sig')
            except UnicodeDecodeError:
                raise CannotRun(f'{path.name} is not UTF-8 text.')
            self._add(parse_tmdl(text, path.name))
        if not self.measures():
            raise CannotRun(f'No measures found under {definition}. Save the project in Power BI Desktop and check the path.')
        self._link()

    def measures(self):
        return [o for o in self.objects.values() if o.kind == 'Measure']

    def _put(self, key, kind, label, table=None, expr=None):
        old = self.objects.get(key)
        if old and expr is not None and old.expr is not None:
            raise CannotRun(f'{label} is defined twice in the saved model.')
        if not old or expr is not None:
            self.objects[key] = Obj(key, kind, label, table, expr)

    def _add(self, nodes):
        def table_of(node):
            while node and node['word'] != 'table':
                node = node['parent']
            return node['name'] if node else None

        for n in nodes:
            word, name, expr, t, parent = n['word'], n['name'], n['expr'], table_of(n), n['parent']
            low = (t or '').lower()
            if word == 'table' and name:
                self._put(('table', name.lower()), 'Table', name, name)
            elif word == 'measure' and name and t:
                self._put(('measure', name.lower()), 'Measure', name, t, expr or '')
            elif word == 'column' and name and t:
                kind = 'Column' if expr is None else 'Calculated column'
                self._put(('column', low, name.lower()), kind, f'{t}[{name}]', t, expr)
                self.columns[(low, name.lower())] = (t, name, n['props'])
            elif word == 'calculationitem' and name and t:
                self._put(('item', low, name.lower()), 'Calculation item', f'{name} (in {t})', t, expr or '')
            elif word == 'function' and name:
                self._put(('function', name.lower()), 'Function', name, None, expr or '')
            elif word == 'tablepermission' and name:
                role = parent['name'] if parent else '?'
                self._put(('role', role.lower(), name.lower()), 'Role filter', f'{role}, on {name}', name, expr or '')
            elif word == 'source' and t and parent and (parent['expr'] or '').strip().lower() == 'calculated':
                self.objects[('table', low)] = Obj(('table', low), 'Calculated table', t, t, expr or '')
            elif word in DAX_PROPERTIES and expr is not None and parent:
                while parent['name'] is None and parent['parent']:      # e.g. a KPI belongs to its measure
                    parent = parent['parent']
                owner = parent['name'] or t or '?'
                self._put(('property', word, low, owner.lower()), DAX_PROPERTIES[word], f'of {owner}', t, expr)
            elif word == 'relationship' and parent is None:
                for end in ('fromcolumn', 'tocolumn'):
                    if m := RELATIONSHIP_END.fullmatch(n['props'].get(end, '')):
                        self.relationship_columns.add((either(m[1], m[2]).lower(), either(m[3], m[4]).lower()))

    # ------------------------------------------------------------ 2. References

    def _link(self):
        self.uses = {}               # key -> {key it uses: True if certain, False if only possible}
        self.uncertain = []          # (owner key, text, note, candidate keys)
        items = {}
        for k in self.objects:
            if k[0] == 'item':
                items.setdefault(k[1], []).append(k)
        for key, obj in self.objects.items():
            links = self.uses[key] = {}
            if key[0] == 'column' and obj.expr is None:
                table = self.objects.get(('table', key[1]))
                if table and (table.kind == 'Calculated table' or key[1] in items):
                    links[table.key] = True
            if key[0] == 'table':
                links.update({k: True for k in items.get(key[1], [])})
            if obj.expr:
                self._references(obj, links)
            links.pop(key, None)

    def _references(self, obj, links):
        tokens = dax_tokens(obj.expr)
        local = {v.lower() for k, v in tokens if k == 'string'}       # names made inside the formula, e.g. "@Sales"
        named_tables = {v.lower() for k, v in tokens if k in ('table', 'word') and ('table', v.lower()) in self.objects}
        by_name = {}
        i = 0
        while i < len(tokens):
            kind, value = tokens[i]
            after = tokens[i + 1] if i + 1 < len(tokens) else ('', '')
            low = value.lower()
            i += 1
            if kind == 'word' and after == ('other', '('):            # DATE( ) is a function even if a table is called Date
                if ('function', low) in self.objects:
                    links[('function', low)] = True
            elif kind in ('table', 'word') and ('table', low) in self.objects:
                links[('table', low)] = True
                if after[0] == 'bracket':
                    name = after[1].lower()
                    measure = self.objects.get(('measure', name))
                    if ('column', low, name) in self.objects:
                        links[('column', low, name)] = True
                        i += 1
                    elif measure and measure.table.lower() == low:
                        links[measure.key] = True
                        i += 1
                    # otherwise the bracket is read next, as a name on its own
            elif kind == 'bracket':
                by_name.setdefault(low, value)
        for low, value in by_name.items():
            self._unqualified(obj, value, low, local, named_tables, links)

    def _unqualified(self, obj, value, low, local, named_tables, links):
        """[Name] with no table: a measure if one has that name, then this table's own column, else uncertain."""
        columns = [k for k in self.objects if k[0] == 'column' and k[2] == low]
        measure, own = ('measure', low), ('column', (obj.table or '').lower(), low)
        made_here = ['a column made inside the formula'] if low in local else []
        if measure in self.objects:
            links[measure] = True
            others = [self.objects[k].label for k in columns] + made_here
            if others:
                note = 'counted as the measure, but could be ' + ' or '.join(others)
                self.uncertain.append((obj.key, value, note, [measure] + columns))
        elif obj.kind in ('Calculated column', 'Role filter') and own in self.objects:
            links[own] = True
        elif columns:
            near = [k for k in columns if k[1] in named_tables] or columns
            for k in near:
                links.setdefault(k, False)
            note = 'no measure has this name; could be ' + ' or '.join([self.objects[k].label for k in near] + made_here)
            self.uncertain.append((obj.key, value, note, near))
        elif not made_here and not re.fullmatch(r'value\d*|date', low):       # names DAX itself makes
            self.uncertain.append((obj.key, value, 'no measure or column has this name in the saved model', []))

    # ------------------------------------------------------------ 3. Follow the chain

    def find_measure(self, name):
        wanted = name.strip().lower()
        obj = self.objects.get(('measure', wanted)) or self.objects.get(('measure', plain_heading(wanted)))
        if not obj:
            similar = [o.label for o in self.measures() if wanted in o.label.lower()][:5]
            hint = f' Similar names: {", ".join(similar)}.' if similar else ''
            raise CannotRun(f'No measure called "{name}" in the saved model.{hint} Check the name, and save the model first.')
        return obj

    def reach(self, start, upwards):
        """Everything linked to start: {key: (steps, key it was reached through, certain)}."""
        graph = self.uses
        if upwards:
            graph = {}
            for owner, links in self.uses.items():
                for used, sure in links.items():
                    graph.setdefault(used, {})[owner] = sure
        found = {start: (0, None, True)}
        for certain in (True, False):    # certain links first, so "possible" means no certain route exists
            queue = deque(sorted(found, key=lambda k: found[k][0]))
            while queue:
                here = queue.popleft()
                for there, sure in graph.get(here, {}).items():
                    if there not in found and (sure or not certain):
                        found[there] = (found[here][0] + 1, here, certain)
                        queue.append(there)
        found.pop(start)
        return found


DAX_TOKEN = re.compile(r'''
    (?P<comment>//[^\n]*|--[^\n]*|/\*.*?(?:\*/|\Z))
  | (?P<string>"(?:[^"]|"")*(?:"|\Z))
  | (?P<table>'(?:[^']|\'\')*')
  | (?P<bracket>\[(?:[^\]]|\]\])*\])
  | (?P<word>[^\W\d][\w.]*)
  | (?P<number>\d[\w.]*)
  | (?P<other>\S)''', re.X | re.S)


def dax_tokens(expr):
    """Words, names and strings in a DAX expression. Comments are dropped."""
    out = []
    for m in DAX_TOKEN.finditer(expr):
        kind, text = m.lastgroup, m[0]
        if kind == 'comment':
            continue
        if kind == 'string':
            text = text[1:-1].replace('""', '"')
        elif kind == 'table':
            text = text[1:-1].replace("''", "'")
        elif kind == 'bracket':
            text = text[1:-1].replace(']]', ']')
        out.append((kind, text))
    return out


# ---------------------------------------------------------------- depends

def cmd_depends(args):
    model = Model(args.model)
    target = model.find_measure(args.measure)
    print(f'Measure: {target.label} (table {target.table})')
    users, used = model.reach(target.key, True), model.reach(target.key, False)
    for found, title in ((users, 'Used by'), (used, 'Uses')):
        for certain in (True, False):
            rows = sorted((d, model.objects[k].kind, model.objects[k].label, via)
                          for k, (d, via, c) in found.items() if c == certain)
            if certain:
                print(f'\n{title}: {len(rows) or "nothing"}')
            elif rows:
                print(f'\n{title}, possibly (rests on an uncertain name, see below): {len(rows)}')
            for d, kind, label, via in rows:
                print(f'  {kind}: {label} - {"directly" if d == 1 else "through " + model.objects[via].label}')
    for warning in reach_warnings(model, users):
        print('\nNote: ' + warning)
    relevant = {target.key} | set(users)
    shown = [u for u in model.uncertain if u[0] in relevant or relevant & set(u[3])]
    if shown:
        print(f'\nUncertain names ({len(shown)}). Check these by eye:')
        for owner, text, note, _ in shown:
            o = model.objects[owner]
            print(f'  [{text}] in {o.kind.lower()} {o.label}: {note}')
    if len(model.uncertain) > len(shown):
        print(f'\n{len(model.uncertain) - len(shown)} other uncertain names in the model do not touch this measure.')
    return PASS


def reach_warnings(model, users):
    out = []
    joined = [model.objects[k].label for k in users if k[0] == 'column' and k[1:] in model.relationship_columns]
    if joined:
        out.append(f'{", ".join(joined)} is used in a relationship, so measures that never name it can move too. Use --all.')
    if any(k[0] == 'item' for k in users):
        out.append('a calculation item uses this measure. Any measure can move when that item is applied, '
                   'and the query does not apply it.')
    if any(k[0] == 'role' for k in users):
        out.append('a role filter uses this measure. The query shows what the person running it can see, '
                   'not what the role sees.')
    return out


# ---------------------------------------------------------------- plan

def dax_string(s):
    return '"' + s.replace('"', '""') + '"'


def dax_name(s):
    return '[' + s.replace(']', ']]') + ']'


def member_text(ref, data_type):
    """DAX that turns one member into text that does not depend on the computer's language settings."""
    if data_type == 'datetime':
        text = f'FORMAT( {ref}, "yyyy-mm-dd hh:nn:ss", "en-US" )'
    elif data_type in ('double', 'decimal'):
        text = f'FORMAT( {ref}, "0.###############", "en-US" )'
    elif data_type == 'boolean':
        text = f'IF( {ref}, "True", "False" )'
    elif data_type == 'string':
        text = f'IF( {ref} == "", "{EMPTY_MEMBER}", {ref} )'
    else:
        text = f'{ref} & ""'
    return f'IF( ISBLANK( {ref} ), "{BLANK_MEMBER}", {text} )'


def build_query(measures, slices):
    """One result: a row for the total and for each member; for each measure a value column and a state column.
    The state column is what keeps blank, zero and empty text apart in every file format."""
    prefix = '@'
    while any(name.startswith(prefix) for name in measures):
        prefix += '@'

    def block(source, slice_label, member, count):
        added = ',\n            '.join(f'"{prefix}{i}", {dax_name(m)}' for i, m in enumerate(measures, 1))
        out = []
        for i in range(1, len(measures) + 1):
            v = f'[{prefix}{i}]'
            out.append(f'"M{i}", {v}, "M{i} state", SWITCH( TRUE(), ISBLANK( {v} ), "blank", ISTEXT( {v} ), "text", '
                       f'ISLOGICAL( {v} ), "logical", ISNUMBER( {v} ), "number", "other" )')
        return (f'    SELECTCOLUMNS(\n        ADDCOLUMNS(\n            {source},\n            {added}\n        ),\n'
                f'        "Plan", "@PLAN@", "Run at", _RunAt,\n'
                f'        "Slice", {dax_string(slice_label)}, "Rows in slice", {count},\n'
                f'        "Member", {member},\n        ' + ',\n        '.join(out) + '\n    )')

    blocks = [block(f'ROW( "{prefix}Row", 1 )', TOTAL, f'"{TOTAL}"', '1')]
    for table, column, data_type in slices:
        ref = "'" + table.replace("'", "''") + "'" + dax_name(column)
        blocks.append(block(f'VALUES( {ref} )', f'{table}[{column}]', member_text(ref, data_type),
                            f'COUNTROWS( VALUES( {ref} ) )'))
    legend = '\n'.join(f'//   M{i} = {m}' for i, m in enumerate(measures, 1))
    query = ('// Written by snapshot.py. Run it unchanged, before and after the change, and save the whole result.\n'
             f'{legend}\nEVALUATE\nVAR _RunAt = FORMAT( UTCNOW(), "yyyy-mm-dd hh:nn:ss", "en-US" )\nRETURN\n'
             'UNION(\n' + ',\n'.join(blocks) + '\n)\nORDER BY [Slice], [Member]\n')
    plan_id = hashlib.sha256(query.encode('utf-8')).hexdigest()[:12]
    return query.replace('"@PLAN@"', f'"{plan_id}"'), plan_id


def set_aside(path, tag='old'):
    """Keep an old file, but under a name that no later step will read."""
    if path.exists():
        path.replace(path.with_name(f'{path.stem}.{tag}{path.suffix}'))
        return True
    return False


def write_text(path, text):
    path.write_text(text, encoding='utf-8', newline='\n')


def cmd_plan(args):
    model = Model(args.model)
    changed = list(dict.fromkeys(model.find_measure(n).key for n in args.changed))
    slices = []
    for text in args.by:
        m = re.fullmatch(r"\s*(?:'((?:[^']|'')+)'|([^'\[]+?))\s*\[(.+)\]\s*", text)
        found = m and model.columns.get((either(m[1], m[2]).lower(), m[3].replace(']]', ']').lower()))
        if not found:
            raise CannotRun(f'--by "{text}": no such column in the saved model. Write it as Table[Column].')
        item = (found[0], found[1], found[2].get('datatype', '').lower())
        if item in slices:
            raise CannotRun(f'--by "{text}" is given twice.')
        slices.append(item)

    users = {}
    for k in changed:
        for other, (steps, _, sure) in model.reach(k, True).items():
            if other not in users or (not users[other][1] and sure):
                users[other] = (steps, sure)
    link = {k: 'changed' for k in changed}           # measure key -> how it is linked, in the order of the query
    for k, (steps, sure) in sorted(users.items(), key=lambda x: (x[1][0], x[0])):
        if k[0] == 'measure':
            link.setdefault(k, 'uses it' if sure else 'may use it')
    if args.all:
        for o in sorted(model.measures(), key=lambda o: o.label.lower()):
            link.setdefault(o.key, 'not linked')

    warnings = reach_warnings(model, users)
    others = sorted(k for k in users if k[0] not in ('measure', 'function'))
    if others:
        warnings.append('these also use the change, but are not measures so are not in the query: '
                        + '; '.join(f'{model.objects[k].kind.lower()} {model.objects[k].label}' for k in others) + '.')
    clock = {'today', 'now', 'utcnow', 'utctoday', 'rand', 'randbetween'}
    timed = [model.objects[k].label for k in link
             if any(kind == 'word' and v.lower() in clock for c in [k, *model.reach(k, False)]
                    for kind, v in dax_tokens(model.objects[c].expr or '') if model.objects[c].kind != 'Role filter')]
    if timed:
        warnings.append('these use the clock or a random number, so can move with no change: ' + ', '.join(timed) + '.')

    names = [model.objects[k].label for k in link]
    query, plan_id = build_query(names, slices)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    old = [n for n in ('before.json', 'after.json', 'before.old.json', 'after.old.json', 'report.md')
           if set_aside(out / n, 'earlier-plan')]
    write_text(out / 'before.dax', query)
    write_text(out / 'after.dax', query)
    write_text(out / 'plan.json', json.dumps(dict(
        plan=plan_id, model=pathlib.Path(args.model).name,
        measures=[dict(column=f'M{i}', name=n, link=how) for i, (n, how) in enumerate(zip(names, link.values()), 1)],
        slices=[dict(name=f'{t}[{c}]', type=d) for t, c, d in slices], warnings=warnings), indent=2, ensure_ascii=False))
    print(f'Plan {plan_id}: {len(names)} measures, by {", ".join(f"{t}[{c}]" for t, c, _ in slices)}, plus the total.')
    for n, how in zip(names, link.values()):
        print(f'  {n} ({how})')
    for w in warnings:
        print('Note: ' + w)
    if not args.all:
        print('Note: measures with no link to the change are left out. Add --all to prove that they stay still.')
    if old:
        print('Results from an earlier plan in this folder were set aside and will not be used.')
    print(f'Next: run {out / "before.dax"}, save the result, and collect it BEFORE making the change.')
    return PASS


# ---------------------------------------------------------------- collect

def read_text(path):
    try:
        raw = pathlib.Path(path).read_bytes()
    except OSError as e:
        raise CannotRun(f'Cannot read {path}: {e.strerror}.')
    try:
        text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    except UnicodeDecodeError:
        raise CannotRun(f'{path} is not UTF-8 or UTF-16 text. Save it again as UTF-8.')
    if not text.strip():
        raise CannotRun(f'{path} is empty.')
    return text


def read_table(text, delimiters, path):
    """Rows as dicts. Every row must be as wide as the heading."""
    first = text.split('\n', 1)[0]
    delimiter = next((d for d in delimiters if d in first), delimiters[0])
    csv.field_size_limit(2 ** 31 - 1)
    try:
        rows = [r for r in csv.reader(io.StringIO(text, newline=''), delimiter=delimiter, strict=True) if r]
    except csv.Error as e:
        raise CannotRun(f'{path} is damaged: {e}.')
    head = [h.strip() for h in rows[0]]
    if len(set(head)) != len(head):
        raise CannotRun(f'{path} has two columns with the same heading.')
    for n, r in enumerate(rows[1:], 1):
        if len(r) != len(head):
            raise CannotRun(f'{path}, data row {n}: {len(r)} values under {len(head)} headings. '
                            'The file is damaged or cut short.')
    return head, [dict(zip(head, r)) for r in rows[1:]]


def read_json_rows(text, path):
    """A plain list of rows, {"rows": [...]}, or the nested shape results > tables > rows."""
    try:
        data = json.loads(text)
    except ValueError as e:
        raise CannotRun(f'{path} is not complete JSON ({e}). It may have been cut short, or hold an error message.')
    while True:
        if isinstance(data, dict):
            if data.get('error'):
                raise CannotRun(f'{path} holds an error, not a result: {json.dumps(data["error"])[:300]}')
            name = next((k for k in ('results', 'tables', 'rows') if k in data), None)
            if name is None:
                break
            data = data[name]
            if name != 'rows' and isinstance(data, list):
                if len(data) != 1:
                    raise CannotRun(f'{path} holds {len(data)} results. Save only the result of the snapshot query.')
                data = data[0]
                continue
        break
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise CannotRun(f'{path} does not hold a list of rows.')
    return data


def plain_heading(h):
    """[M1] and M1 are the same heading: tools differ."""
    h = h.strip()
    return h[1:-1] if h.startswith('[') and h.endswith(']') else h


def read_value(state, value, what):
    """(state, value) as stored. Anything that does not add up stops the run."""
    empty = value is None or value == ''
    if state == 'blank':
        # Some tools write a blank as 0. The state column is what counts.
        if empty or str(value).strip().lower() in ('null', '(blank)', '0', '0.0'):
            return ['blank', None]
        raise CannotRun(f'{what} is marked blank but holds "{str(value)[:40]}". The file is damaged.')
    if state == 'text':
        if not empty and not isinstance(value, str):
            raise CannotRun(f'{what} should be text, but the file holds something else. '
                            'Save the result without converting types.')
        return ['text', value or '']
    if state in (None, ''):
        raise CannotRun(f'{what} has no state. The measure may be in error, or the file is damaged.')
    if state not in ('logical', 'number'):
        raise CannotRun(f'{what} has the state "{state}", which this tool does not know.')
    if empty:
        raise CannotRun(f'{what} is marked "{state}" but has no value. The measure may be in error, or the file is damaged.')
    text = str(value).strip()
    if state == 'logical':
        if text.lower() in ('true', '1', '1.0', '-1'):
            return ['logical', 'True']
        if text.lower() in ('false', '0', '0.0'):
            return ['logical', 'False']
        raise CannotRun(f'{what} should be true or false, but holds "{text[:40]}".')
    if re.match(r'\d{1,4}[-/]\d{1,2}[-/]\d{1,4}', text):      # DAX counts a date as a number
        return ['date', text]
    try:
        number = float(text.replace('_', '?'))
    except ValueError:
        raise CannotRun(f'{what} holds "{text[:40]}", which is not a plain number. Save the result without '
                        'currency signs or thousands separators, and with a dot for decimals.')
    if not math.isfinite(number):
        raise CannotRun(f'{what} is in error: it returns {text}. Put the measure right first, then start again.')
    return ['number', number]


def load_json(path, missing):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise CannotRun(missing)
    except ValueError:
        raise CannotRun(f'{path} is damaged. Make it again.')


def load_plan(out):
    return load_json(out / 'plan.json', f'No plan.json in {out}. Run "plan" first.')


def read_results(plan, path):
    path = pathlib.Path(path)
    text, suffix = read_text(path), path.suffix.lower()
    if suffix == '.json':
        rows = read_json_rows(text, path.name)
    elif suffix in ('.csv', '.tsv'):
        rows = read_table(text, ',;' if suffix == '.csv' else '\t', path.name)[1]
    else:
        raise CannotRun(f'{path.name}: --results must be a .csv, .tsv or .json file.')
    if not rows:
        raise CannotRun(f'{path.name} has no rows.')

    fixed = ['Plan', 'Run at', 'Slice', 'Rows in slice', 'Member']
    names = {m['column']: m['name'] for m in plan['measures']}
    allowed = set(fixed) | set(names) | {c + ' state' for c in names}
    types = {s['name']: s['type'] for s in plan['slices']}
    cells, said, times = {}, {}, set()
    for n, raw in enumerate(rows, 1):
        where = f'{path.name}, row {n}'
        row = {plain_heading(k): v for k, v in raw.items()}
        if len(row) != len(raw):
            raise CannotRun(f'{where}: two columns have the same heading.')
        lost = [c for c in fixed if row.get(c) in (None, '')]
        if lost:
            raise CannotRun(f'{where}: no value for {", ".join(lost)}. This is not a whole result of the snapshot query.')
        # A JSON writer may leave out nulls, so a missing value is allowed only where the state says blank.
        lost = [names[c] for c in names if c + ' state' not in row or (c not in row and row[c + ' state'] != 'blank')]
        if lost:
            raise CannotRun(f'{where}: missing measure, or measure in error: {", ".join(lost)}.')
        extra = sorted(set(row) - allowed)
        if extra:
            raise CannotRun(f'{path.name} has columns that are not in the plan: {", ".join(extra[:5])}.')
        if str(row['Plan']) != plan['plan']:
            raise CannotRun(f'{path.name} came from a different plan ({row["Plan"]}, expected {plan["plan"]}). '
                            'Run the query in this folder.')
        try:
            time = datetime.datetime.strptime(str(row['Run at'])[:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S')
            count = float(row['Rows in slice'])
        except ValueError:
            raise CannotRun(f'{where}: "Run at" or "Rows in slice" is not as the query wrote it. '
                            'Do not open and re-save the file in Excel.')
        times.add(time.isoformat(' '))
        slice_, member = str(row['Slice']), str(row['Member'])
        if slice_ != TOTAL and slice_ not in types:
            raise CannotRun(f'{where}: "{slice_}" is not a slice in the plan.')
        if types.get(slice_) == 'datetime' and member.endswith(' 00:00:00'):
            member = member[:-9]
        if types.get(slice_) in ('double', 'decimal'):
            member = member.rstrip('.')
        members = cells.setdefault(slice_, {})
        if member in members:
            raise CannotRun(f'{path.name}: two rows for {slice_} = {member}. '
                            'The file has an extra row, or two members look the same as text.')
        if said.setdefault(slice_, count) != count:
            raise CannotRun(f'{path.name}: the rows of {slice_} do not agree on how many there should be.')
        members[member] = {name: read_value(row[c + ' state'], row.get(c), f'{name}, {slice_} = {member},')
                           for c, name in names.items()}
    for slice_ in [TOTAL, *types]:
        if slice_ not in cells:
            raise CannotRun(f'{path.name} has no rows for {slice_}. The result is short.')
        if len(cells[slice_]) != said[slice_]:
            raise CannotRun(f'{path.name} has {len(cells[slice_])} rows for {slice_}, but the model said {said[slice_]:g}. '
                            'The result is short or has extra rows.')
    return dict(plan=plan['plan'], first=min(times), last=max(times), cells=cells)


def cmd_collect(args):
    out = pathlib.Path(args.out)
    plan = load_plan(out)
    store = out / f'{args.phase}.json'
    if args.phase == 'before' and any((out / n).exists() for n in ('after.json', 'after.old.json')):
        raise CannotRun('An after result has already been collected, so the before result is now the baseline and is kept as it is. '
                        'To check an undo, collect the new result as "after". To start a new check, run "plan" again.')
    if pathlib.Path(args.results).resolve() == store.resolve():
        raise CannotRun(f'Save the raw result under another name: {store.name} is where this tool keeps its own copy.')
    replaced = set_aside(store)          # so a failed collect can never leave an old result in use
    set_aside(out / 'report.md')
    data = read_results(plan, args.results)
    write_text(store, json.dumps(data, ensure_ascii=False, indent=1))
    figures = [c for s in data['cells'].values() for m in s.values() for c in m.values()]
    print(f'Stored {args.phase}: {sum(len(m) for m in data["cells"].values())} rows x {len(plan["measures"])} measures '
          f'= {len(figures)} figures ({sum(c[0] == "blank" for c in figures)} blank, '
          f'{sum(c == ["number", 0.0] for c in figures)} zero). Query ran at {data["first"]} UTC.')
    if replaced:
        print(f'This replaces the {args.phase} result collected earlier (kept as {store.stem}.old.json, not used).')
    if args.phase == 'before':
        print('Next: write down what should move, make the change, then run after.dax. Do not refresh the data unless the change needs it, as a Power Query change does.')
    return PASS


# ---------------------------------------------------------------- compare

def same(a, b):
    if a[0] != b[0]:
        return False                     # blank and zero are different states, so they never match
    if a[0] == 'number':
        return math.isclose(a[1], b[1], rel_tol=REL_TOL, abs_tol=ABS_TOL)
    return a[1] == b[1]


def read_expected(path, plan, cells):
    """expected.csv -> a list of dict(before, after, targets). A heading and no rows means nothing should move."""
    head, rows = read_table(read_text(path), ',;\t', path)
    if sorted(h.lower() for h in head) != ['after', 'before', 'measure', 'member', 'slice']:
        raise CannotRun(f'{path}: the first line must be measure,slice,member,before,after.')
    measures = {m['name'].lower(): m['name'] for m in plan['measures']}
    slices = {s.lower(): s for s in cells}

    def value(s, where):
        s = s.strip()
        if s == '*':
            return None
        if s.upper() == 'BLANK':
            return ['blank', None]
        try:
            number = float(s.replace('_', '?'))
        except ValueError:
            number = math.nan
        if not math.isfinite(number):
            raise CannotRun(f'{where}: before and after must be a plain number, BLANK or *. Found "{s}".')
        return ['number', number]

    out = []
    for n, raw in enumerate(rows, 1):
        r = {k.lower(): v for k, v in raw.items()}
        where = f'{path}, data row {n}'
        measure = measures.get(r['measure'].strip().lower())
        if not measure:
            raise CannotRun(f'{where}: the measure "{r["measure"]}" is not in this snapshot.')
        wanted = re.sub(r"^'(.*)'\[", lambda m: m[1].replace("''", "'") + '[', r['slice'].strip()).lower()
        slice_ = slices.get(wanted)
        if not slice_:
            raise CannotRun(f'{where}: the slice "{r["slice"]}" is not in this snapshot. Use {" or ".join(cells)}.')
        members = cells[slice_]
        member = r['member'] if r['member'] in members else r['member'].strip()
        if member != '*' and member not in members:
            raise CannotRun(f'{where}: "{member}" is not a member of {slice_}. '
                            f'Members look like: {", ".join(list(members)[:3])}.')
        before, after = value(r['before'], where), value(r['after'], where)
        if before and after and same(before, after):
            raise CannotRun(f'{where}: before and after are the same, so it does not describe a move.')
        out.append(dict(before=before, after=after,
                        targets=[(measure, slice_, m) for m in (members if member == '*' else [member])]))
    return out


def show(cell):
    if cell is None:
        return 'any'
    state, value = cell
    if state == 'blank':
        return 'BLANK'
    if state == 'number':
        return f'{value:.15g}'
    return value or '(empty text)'


def show_pair(a, b):
    """Long texts: show the part where they first differ."""
    x, y = show(a), show(b)
    if max(len(x), len(y)) > 60:
        at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
        start = max(0, at - 15)
        x, y = (f'{"..." if start else ""}{t[start:start + 45]}{"..." if len(t) > start + 45 else ""} '
                f'({len(t)} characters)' for t in (x, y))
    return x, y


def md(s):
    s = str(s).replace('\\', '\\\\').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return re.sub(r'\s*[\r\n]+\s*', ' ', re.sub(r'([|*_`\[\]])', r'\\\1', s))


def md_table(head, rows):
    return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head),
            *('| ' + ' | '.join(md(c) for c in r) + ' |' for r in rows), '']


def cmd_compare(args):
    out = pathlib.Path(args.out)
    set_aside(out / 'report.md')         # an old verdict must not survive a failed run
    try:
        return compare(out, args.expected)
    except CannotRun as e:
        if out.is_dir():
            write_text(out / 'report.md', f'# Snapshot report\n\n**COULD NOT RUN.** {md(e)}\n\nThis is not a pass.\n')
        raise


def compare(out, expected_path):
    plan = load_plan(out)
    results = []
    for phase in ('before', 'after'):
        d = load_json(out / f'{phase}.json', f'No {phase} result in {out}. Run "collect --phase {phase}" first.')
        if d['plan'] != plan['plan']:
            raise CannotRun(f'The {phase} result belongs to a different plan. Run the query again and collect it.')
        results.append(d)
    b, a = results
    if a['first'] <= b['last']:
        raise CannotRun(f'The after query ran at {a["first"]} UTC, which is not later than the before query ({b["last"]} UTC). '
                        'The same result may have been collected twice, or the two swapped.')
    for slice_, members in b['cells'].items():
        gone = [m for m in members if m not in a['cells'][slice_]]
        new = [m for m in a['cells'][slice_] if m not in members]
        if gone or new:
            raise CannotRun(f'The members of {slice_} changed between the two runs (gone: {", ".join(gone[:5]) or "none"}; '
                            f'new: {", ".join(new[:5]) or "none"}). The data was probably refreshed. '
                            'Start again with both runs on the same data.')

    cells = {(m['name'], s, k): (row[m['name']], a['cells'][s][k][m['name']])
             for m in plan['measures'] for s, rows in b['cells'].items() for k, row in rows.items()}
    moved = [k for k, (x, y) in cells.items() if not same(x, y)]
    expected = read_expected(expected_path, plan, b['cells']) if expected_path else None

    covered, wrong, missed = set(), {}, {}
    for e in expected or []:
        for k in e['targets']:
            covered.add(k)
            x, y = cells[k]
            if same(x, y):
                missed[k] = e
            elif (e['before'] and not same(x, e['before'])) or (e['after'] and not same(y, e['after'])):
                wrong[k] = e
    surprise = [k for k in moved if k not in covered]

    code = PASS
    if expected is None:
        if moved:
            code = REVIEW
            reason = f'{len(moved)} of {len(cells)} figures moved, and no expected file was given. Explain every move.'
        else:
            reason = (f'none of {len(cells)} figures moved. No expected file was given: '
                      'if the change should move something, it did not.')
    elif surprise or wrong or missed:
        code = STOP
        parts = [f'{len(surprise)} moved that were not expected' if surprise else '',
                 f'{len(wrong)} moved from or to a different value than expected' if wrong else '',
                 f'{len(missed)} expected moves did not happen' if missed else '']
        reason = f'{len(moved)} of {len(cells)} figures moved. ' + '; '.join(p for p in parts if p) + '.'
    elif moved:
        reason = f'{len(moved)} of {len(cells)} figures moved, all as expected, and every expected move happened.'
    else:
        reason = f'none of {len(cells)} figures moved, and none was expected to.'
    verdict = {PASS: 'PASS', STOP: 'STOP', REVIEW: 'REVIEW'}[code]

    lines = ['# Snapshot report', '', f'**{verdict}**: {md(reason)}', '',
             '> **Was the data refreshed between the two runs?** If so, this comparison is not fair: a figure may have moved '
             'because of new data. This tool cannot tell. Run both queries again on the same data.', '',
             f'- Before: {b["first"]} UTC. After: {a["first"]} UTC.',
             f'- Model: {md(plan["model"])}. Plan {plan["plan"]}.',
             f'- Slices: {md(", ".join(b["cells"]))}.',
             f'- Blank and zero count as different. Text, dates and true or false must match exactly. Two numbers match if they '
             f'differ by no more than {ABS_TOL:g}, or by no more than {REL_TOL:g} times the larger one. '
             'This allows for floating-point rounding.', '']

    def count(keys, name):
        return sum(k[0] == name for k in keys)

    problems = set(surprise) | set(wrong) | set(missed)
    head = ['Measure', 'Link to the change', 'Figures'] + (['Expected to move'] if expected is not None else []) + ['Moved']
    table = [[m['name'], m['link'], count(cells, m['name'])] + ([count(covered, m['name'])] if expected is not None else [])
             + [count(moved, m['name'])] for m in plan['measures']]
    if expected is not None:
        head.append('Problems')
        for row in table:
            row.append(count(problems, row[0]))
    lines += ['## By measure', '', *md_table(head, table)]

    def section(title, keys, wanted=None):
        keys = [k for k in cells if k in keys]          # keep the order of the plan
        if keys:
            extra = ['Expected'] if wanted else []
            rows = [[*k, *show_pair(*cells[k])] + ([f'{show(wanted[k]["before"])} to {show(wanted[k]["after"])}'] if wanted else [])
                    for k in keys]
            lines.extend([f'## {title}', '', *md_table(['Measure', 'Slice', 'Member', 'Before', 'After'] + extra, rows)])

    if expected is None:
        section('Every move', set(moved))
    else:
        section('Moved, but not expected', set(surprise))
        section('Moved, but not as expected', set(wrong), wrong)
        section('Expected, but did not move', set(missed), missed)
        section('Moved as expected', set(moved) & covered - set(wrong))
    notes = list(plan['warnings'])
    if any(m['link'] == 'not linked' and count(moved, m['name']) for m in plan['measures']):
        notes.append('A measure with no link to the change moved. Suspect a data refresh, a second change, '
                     'or a link this tool cannot see.')
    still = [m['name'] for m in plan['measures'] if m['link'] == 'changed' and not count(moved, m['name'])]
    if still:
        notes.append(f'No figure moved for the changed measure {", ".join(still)}. That is right after an undo or a tidy-up. '
                     'Otherwise check that the change is in the model.')
    if notes:
        lines += ['## Notes', '', *('- ' + md(n[0].upper() + n[1:]) for n in notes), '']
    write_text(out / 'report.md', '\n'.join(lines))
    print(f'{verdict}: {reason}')
    print('If the data was refreshed between the two runs, this comparison is not fair.')
    print(f'Report: {out / "report.md"}')
    return code


# ---------------------------------------------------------------- command line

class Parser(argparse.ArgumentParser):
    def error(self, message):            # argparse would exit with 2, which here means REVIEW
        self.print_usage(sys.stderr)
        raise CannotRun(message)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    parser = Parser(prog='snapshot.py', description='Before-and-after snapshot for a Power BI model change. '
                    'Exit codes: 0 PASS, 1 STOP, 2 REVIEW, 3 could not run.')
    sub = parser.add_subparsers(dest='command', required=True, parser_class=Parser)
    p = sub.add_parser('depends', help='list what uses a measure, and what it uses')
    p.add_argument('--model', required=True)
    p.add_argument('--measure', required=True)
    p.set_defaults(run=cmd_depends)
    p = sub.add_parser('plan', help='write before.dax, after.dax and plan.json')
    p.add_argument('--model', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--changed', required=True, action='append')
    p.add_argument('--by', required=True, action='append')
    p.add_argument('--all', action='store_true', help='include every measure in the model')
    p.set_defaults(run=cmd_plan)
    p = sub.add_parser('collect', help='check and store one result')
    p.add_argument('--out', required=True)
    p.add_argument('--phase', required=True, choices=['before', 'after'])
    p.add_argument('--results', required=True)
    p.set_defaults(run=cmd_collect)
    p = sub.add_parser('compare', help='write report.md and print the verdict')
    p.add_argument('--out', required=True)
    p.add_argument('--expected')
    p.set_defaults(run=cmd_compare)
    try:
        args = parser.parse_args(argv)
        return args.run(args)
    except CannotRun as e:
        print(f'COULD NOT RUN: {e}', file=sys.stderr)
    except Exception as e:               # a fault in this tool must never look like a verdict
        print(f'COULD NOT RUN: unexpected {type(e).__name__}: {e}', file=sys.stderr)
    return CANNOT


if __name__ == '__main__':
    sys.exit(main())
