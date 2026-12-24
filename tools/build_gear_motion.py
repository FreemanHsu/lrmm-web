"""Generate additional cosmetic banks, without changing item or save identities."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from build_avatar import WEAPON_BANKS, build_avatar, _catalog
from characters import HEADS, collect_catalog

ITEM_SHA = '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323'


def assignments(client):
    # As in build_avatar._equipment: weapon bank = column 6, visible body
    # bank 0 for type 0. Require the whole approved table before aliasing.
    table = client/'data/script/item.sct'
    if hashlib.sha256(table.read_bytes()).hexdigest()!=ITEM_SHA:
        raise ValueError('Unverified equipment mapping')
    original = _catalog(table)
    items = json.loads((Path(__file__).resolve().parents[1]/'server/content/v010.json').read_text())['catalog']['market']['items']
    weapons, armor = {}, []
    for key,item in items.items():
        if item['part'] not in ('weapon','armor'):
            continue
        row = original[int(key)]
        kind,bank = row['item_type'],row['image_number']
        if item['part']=='armor':
            if (kind,bank)!=(0,0):
                raise ValueError('Unknown body mapping '+key)
            armor.append(int(key))
            continue
        template = int(item['template'])
        if template not in range(4) or kind not in (0,1) or bank not in (1,*WEAPON_BANKS):
            raise ValueError('Unknown weapon mapping '+key)
        weapons[key] = [template,bank]
    return dict(weapons=weapons,armor=sorted(armor))


def build(client, output):
    data=assignments(client)
    packs={}
    (output/'appearance').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as directory:
        folder=Path(directory)
        for bank,representatives in WEAPON_BANKS.items():
            for template,weapon in enumerate(representatives):
                if data['weapons'][str(weapon)]!=[template,bank]:
                    raise ValueError('Invalid assignment')
                target=folder/f'{template}-{bank}'
                build_avatar(client,target,template,weapon,0,HEADS[template],bank=bank)
        for actor in collect_catalog(folder).values():
            template=actor['character_type']
            bank=actor['equipment']['weapon']['image_number']
            stem=f'{template}-{bank}'
            actor['atlas']=f'appearance/gear-{stem}.png'
            shutil.copyfile(folder/stem/'atlas.png',output/actor['atlas'])
            packs[stem]=actor
    if len(packs)!=len(WEAPON_BANKS)*4:
        raise ValueError('Incomplete weapon bank')
    (output/'gear-motion.js').write_text('window.GEAR_MOTION='+json.dumps(dict(data,packs=packs),separators=(',',':'))+';\n')
