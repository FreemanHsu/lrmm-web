"""Read-only K20 material comparison. No game session, asset reservation or submit path."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]/'research/s0/c'
FILES = {
    'Production':'0394dcf3ba7215ae0d3ae3b0b29f98ee42a3f07086eced5db47f66c00ba78e19',
    'item':'b960e32a643feb359c72fdb83d26923e7d0cc9de758316a98afe3eb940d240f8',
}


# Raw s_Production and s_item labels differ after decoding on these references.
# Never infer a corrected string from a nearby ID.
CONFLICTS = {5003,5603,6210,5404,*range(8644,8650),8795,8796,8799,8800}


def rows(table, key):
    data = (ROOT/(table+'.csv')).read_bytes()
    if sha256(data).hexdigest()!=FILES[table]:
        raise ValueError('Unreviewed table')
    result = {}
    for row in csv.DictReader(StringIO(data.decode('utf8'))):
        k = int(row[key])
        if k in result:
            raise ValueError('Duplicate key')
        result[k] = row
    return result


def number(value, lower, upper):
    return type(value) is int and lower<=value<=upper


class Catalog:
    def __init__(self):
        self.items = rows('item','idx')
        self.books = rows('Production','doc_idx')

    def capacity(self,item):
        return max(1,int(self.items[item]['maxCnt']))

    def label(self,item):
        return None if item in CONFLICTS else self.items[item]['name']

    def describe(self,book):
        if type(book) is not int or book not in self.books:
            return {'status':'unlisted'}
        recipe = self.books[book]
        required = [(int(recipe[f'stuff_idx{i}']),int(recipe[f'stuff_count{i}'])) for i in range(1,6)]
        result = int(recipe['result_idx'])
        if (recipe['status']!='verified' or recipe['issues'] or
                any(self.items.get(i,{}).get('status')!='verified' for i in
                    (book,result,*(n for n,_ in required if n))) or
                any(bool(i)!=bool(n) for i,n in required)):
            return {'status':'incomplete','row':int(recipe['idx'])}
        # The two distinct 5409 rows on book 5191 must both count. Keep the display order.
        lines = [dict(position=k,item=i,name=self.label(i),quantity=n)
                 for k,(i,n) in enumerate(required,1) if i]
        return dict(status='reference',row=int(recipe['idx']),book=book,name=self.label(book),
                    disputed=sorted(CONFLICTS.intersection((book,result,*(n for n,_ in required)))),
                    book_level=int(self.items[book]['require_level']),materials=lines,
                    listed_gold=int(recipe['money']),result=result,result_name=self.label(result),
                    result_level=int(self.items[result]['require_level']),quantity=int(recipe['result_count']))

    def compare(self,pocket,selected,*,level,gold):
        """selected is an ordered list of (pocket slot, expected book). Empty clears the view."""
        if type(selected) is not list:
            return {'status':'invalid_selection'}
        if not selected:
            return {'status':'cleared'}
        if len(selected)!=1:
            return {'status':'multiple_books_unverified'}
        source = selected[0]
        if (type(source) is not tuple or len(source)!=2 or not number(source[0],0,79)
                or not number(source[1],1,65535)):
            return {'status':'invalid_selection'}
        if (type(pocket) is not dict or not number(level,1,1000) or not number(gold,0,4294967295)):
            return {'status':'incomplete_snapshot'}
        totals = Counter()
        for key,row in pocket.items():
            if (type(row) is not dict or not number(row.get('slot'),0,79) or str(row['slot'])!=key
                    or not number(row.get('item'),1,65535) or row['item'] not in self.items
                    or not number(row.get('count'),1,self.capacity(row['item']))):
                return {'status':'incomplete_snapshot'}
            totals[row['item']] += row['count']
        slot,book = source
        if pocket.get(str(slot),{}).get('item')!=book:
            return {'status':'source_changed'}
        details = self.describe(book)
        if details['status']!='reference':
            return details
        need = Counter()
        for line in details['materials']:
            need[line['item']] += line['quantity']
        # A full pocket is ambiguous. Never forecast a free slot by consuming a book first.
        return dict(details,held_books=totals[book],free_slots=80-len(pocket),
                    below_book_level=level<details['book_level'],gold_shortfall=max(0,details['listed_gold']-gold),
                    totals=[dict(item=i,name=self.label(i),held=totals[i],listed=n,
                                 shortfall=max(0,n-totals[i])) for i,n in need.items()])


def summary(catalog):
    entries = [catalog.describe(i) for i in catalog.books]
    known = [r for r in entries if r['status']=='reference']
    return dict(rows=len(entries),references=len(known),unresolved=len(entries)-len(known),
                disputed_names=sum(bool(r['disputed']) for r in known),
                distinct_outputs=len({r['result'] for r in known}),
                material_rows=Counter(len(r['materials']) for r in known),
                repeated_materials=[r['row'] for r in known
                    if len({x['item'] for x in r['materials']})!=len(r['materials'])])


if __name__=='__main__':
    print(json.dumps(summary(Catalog())))
