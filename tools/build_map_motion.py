"""Build an optional motion atlas without changing a map or its collision grid."""
import hashlib
import json


from ina import parse_ina_bytes, resolve
from map_object_assets import decode_map_an


# Separate SHA256 pins for each local INA and its AN.
SOURCES = {
    'ob043': ('8009d45dc256f319b3c984c4cff5908447d38047fe400af8286cbac6a2be2b4a',
              '972e748c59121ae5a235c6901259a220a60229f899f436a4e6f4be497131fd91'),
    'ob049': ('acc883aa705102c95194ae5637705559f20b24148d1104a0c816209750ce6267',
              'd0eeeaf79953c7e5ab971d540c204a02905bdcab9efbcd35a2cbc7418e43572c'),
    'ob076': ('0e6de0c1df64702d899c92fb82d12c6909f0839cb7da90ea8d716751fdecdc92',
              '0bde1db81f4fcf32148bfcdb69e9911bae00d8e36d2e13d556044208d25f47c1'),
    'ob077': ('f3619e0dc67dfec01ecfc8aac60ef8169d78dd7a1bc95b1f1299501d00542b31',
              'fa0206fc03d480715a109a448a3af724d019957c823941c5885260f8296f0223'),
    'ob078': ('af115cd67980421289f5ede5bbec3c0563903ec787c14169b7e7e592805466ec',
              '1e5402f8ce8367c907b1083200c96b26dfa9fcdafb0c1b5770b77f0bac57dd42'),
    'ob079': ('f8e507bb46304e3da9b476cf62eaac3cc94dcec2fae25dc1b828bc71d65e84d8',
              '76a1cda022af6d86205f9a5c46188db8748b5b7b297452a9bd11045314625c13'),
}


def build(client, output):
    textures = {}
    clips = {}
    unique = {}
    for name, pins in SOURCES.items():
        files = [(client/'data/objects'/(name+'.'+ext)).read_bytes() for ext in ('ina','an')]
        if tuple(hashlib.sha256(blob).hexdigest() for blob in files) != pins:
            raise ValueError('Unverified motion source '+name)
        ina = parse_ina_bytes(files[0])
        images = decode_map_an(files[1])
        if ina['enabled'] != [1,0,0,0,0,0,0,0] or ina['names'][0] != name:
            raise ValueError('Unsupported motion layers '+name)
        for action in ina['actions']:
            if len(action['steps']) < 2:
                continue
            steps = []
            for step in action['steps']:
                index, flip = resolve(ina,action,step,0,0)
                if flip or not 0 <= index < len(images) or not isinstance(images[index],tuple):
                    raise ValueError('Missing ordinary direction-zero frame '+name)
                dx, dy, image = images[index]
                key = (name,index)
                if key not in unique:
                    unique[key] = len(textures)
                    textures[unique[key]] = dict(dx=dx,dy=dy,frame=index,w=image.width,h=image.height,image=image)
                steps.append(unique[key])
            clips[f"{name}:{action['id']}"] = steps
    width, x, y, height = 1024, 0, 0, 0
    for row in textures.values():
        if x+row['w'] > width:
            x,y,height = 0,y+height+2,0
        row.update(sx=x,sy=y)
        height=max(height,row['h'])
        x+=row['w']+2
    from PIL import Image
    atlas = Image.new('RGBA',(width,y+height))
    for row in textures.values():
        atlas.alpha_composite(row.pop('image'),(row['sx'],row['sy']))
    atlas.save(output/'map-motion.png')
    data = dict(version=1,width=width,height=y+height,clips=clips,frames=list(textures.values()))
    (output/'map-motion.js').write_text('window.MAP_MOTION='+json.dumps(data,separators=(',',':'))+';\n')
