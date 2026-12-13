"""SCT decoder and scoped battle art export; original files remain read-only.
SCT: client 0x446920, seed 123/mix TABLE[500]. Monster sprite column 2:
0x425a45 -> 0x8a269a, consumed by 0x411194. Item icon column 4:
0x425dd9 -> 0xd2e6cc; decimal action/step split at 0x419cc0.
"""
from pathlib import Path
import argparse
import sys,json,hashlib
from PIL import Image
from decode import ROOT,OUT,an
from ina import parse_ina,resolve,duration_ms
from review_frontier_art import actor_sources, registry, TRAVEL_EFFECTS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateway'))
from protocol import crypt,TABLE

LEGACY_ACTORS=(372,373,374,419,1318,2034,2035)
# Actual kind4 resources in T415 entry/latest_visible_entities and T419
# allocate/reentry visible entities; NPC383 uses the separate NPC namespace.
BEGINNER_ACTORS=(1,2,3,4,5,204,205,206)
# T558 original s_mob configuration for quest1 on map003; NOT live captures.
QUEST_ROUTE_ACTORS=(149,201,252)
QUEST_ROUTE_SOURCE='docs/evidence/t558-quest-entry-source.json (original configuration; not live observed)'
QUEST_ROUTE_VERIFIED={
 149: (44,'3c3ddc620fd84f619612ab325b09b2defe2818ffdc0af88d106f0647cf83aa80','b14d705fc8f667ad9249485bb070748437fd2d7c0398913fa47bef120767d32e'),
 201: (63,'002b7c18a3e022568913bcfb56fadf08b91380b92af89777c936a4b468393f1c','3896a59c85bd93cea50b20493bfb512d9149802537cd958ce79bd930444d664e'),
 252: (97,'d17736892ebbf81579abcf22cf7c5ebaa8d299157ed026178ed6f6f782c6b884','08aa9b71ebf32183c192d8a8f0e79582c4528c40ed420cf0016bb7a8907430e1'),
}
# T598 original map023 resource197 configuration; no live-spawn claim.
QUEST2_ROUTE_ACTORS=(197,)
QUEST2_ROUTE_SOURCE='docs/tasks/T598-next-quest-loop.md (original configuration; not live observed)'
QUEST_ROUTE_VERIFIED[197]=(59,'5708a6dc77784e04df26d0835508a8a374dfe0d6d203e1605578b33dc361fd4e','7e6a651080f362875957ec3a0f7e4d9e99addb4bab9f96af479a2bbed419acf4')
QUEST_MONSTER_SCT_SHA256='accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820'
# T612 before_normal_close and T613 entry_213: actual map023 kind4 resources.
MAP023_ACTORS=(198,215,247,256)
MAP023_SOURCE='docs/evidence/t612-quest2-leaf-route-live-02/report.json:before_normal_close; docs/evidence/t613-natural-leaf-actual01/report.json:entry_213 (actual map023 entries)'
MAP023_VERIFIED={
 256: (100,'9150963e51725ae6ed6d162ed9b8571b63207c2764270d04cb030e654cbaecf7','eade07587bcfe930b3835b2dad89a5b24113e08a49dd4a067fb42edfd82663ec'),
 198: (60,'9d5b576375e75fe9412ac4bd36c4bbf592c2873a6429680c30837a277906ed6a','d4859016161f37045e0f6596ce3a974df1a2a500fd3e8bb6092230c55248e06d'),
 215: (74,'1bcebb376d2618cf6b681b07220b4ce45643e276a2168e1478d14a9d30f2cc6f','e3c131317947a03039d5c8df393a3132af2b2ca208eb5359165a5c56e1fd890c'),
 247: (95,'b5b3e68dc263750a3f942babd9c708e7c4af06aa72980f51242ca106e61e294b','032e862de8d7579ddb426b9fafa997a75d0e31c001fc2a95bda008da97f7864e'),
}
# T655 original directed recipe partners; configuration, NOT live observations.
SYNTHESIS_PARTNER_ACTORS=(21,29,77,101,195,213,249,258,272)
SYNTHESIS_PARTNER_SOURCE='docs/evidence/t655-synthesis-partners-01.json (original recipe configuration; not live observed or visually accepted)'
SYNTHESIS_PARTNER_VERIFIED={
 21: (12,'1b5c62590978c0524808c4499457a251fdd7811fe44ef82c1c260f21ca24e333','13cacf8caba3aeeb2bcc401c3ec764feb0ec0fdd5b1463ddb7cc2d89c29cd771'),
 29: (14,'d2c21a72342d31c1270b39173acc1edbd59c5b210d99f06299635008dc557e35','41aac1619a8c6e71a6e33cb4541302053c7d8f4a6cb2e027045a7ec7920614ff'),
 77: (26,'bc4b9c3458602ea02bb1a07c2ab7b33e56906d2486976488912d5b0c230958e9','4dde796076d4182c96de255a204702ecb8c6b44d1401d8ea4b80175cfcae831a'),
 101: (32,'e4f7a3d9dbb991466e01d8212e6ccb730703b0b86fb4d053ae262e0fe3f3c6c2','76424992a06d54f09b4f14b190fe195e8102a61cd8bbb98522744f16b9f1a60a'),
 195: (57,'72c0eea86405a508b5e7b71ef246c71245ec6d46cbfb5fda002bcc87e1204a98','d559adb24ba3ba2a3ddad78696d681b079a7af58728ef45f98d17779a382430f'),
 213: (72,'00bd9d706aa2efee0dafb635231e919aa57cd3c16a9974a201f587d03ee6998a','a7e42c6e55a481b71c012c8cf1a136aa82f990ff84677d0a6a1f0f68d20d9d9d'),
 249: (96,'e5689996da7b8b21ecd4162de15fa398f54545021a531194757f6ec6464d09f4','e221fb10b8b988c7fd6cbde1fac8e1e5e396ba8f931c9efe793a3f862a820080'),
 258: (101,'7985e66792471da3dd8ebf77896d7cc7c13a1c8f8a285c8226bb494d58f4a43a','17c428333b977cff3cf02b344f20389c0d1b271e2c24f8ac293b752b0acfe0ea'),
 272: (219,'ef91368c58ddf58c9afa92bbdf33387eefe1783f3bcd4405139955dc8f5ca8da','583ce938d1c31ba7a6c6d369bc50a341d4e9c69946bfcfa83eddb9c2ab40f2b0'),
}
# T668 actual unique synthesis output, preserved by T670/T671 reentry/save.
SYNTHESIS_RESULT_ACTORS=(269,)
SYNTHESIS_RESULT_SOURCE='tests/fixtures/synthesis-269-success.json (actual T668 new67; display/movement acceptance separate)'
SYNTHESIS_RESULT_VERIFIED={269:(137,'a20c196f992cefcef274fb7fdfcc1e8f7218087a363c8de43e13528957e52b98','9ea0718af2424d6e1f4275625ddffeada6494e0f2bddef2a46b908435e04da1a')}
# T810 actual map113 kind4 entries; T841 independently observed resource421.
# Base AN/INA only: resource422 SCT effect810 is not exported by this builder.
FOREST_ACTORS=(381,421,422)
FOREST_SOURCE='docs/evidence/t810-map114-actual03/report.json (actual map113 kind4 entries; base AN/INA only)'
FOREST_VERIFIED={
 381:(525,'c8d06f7ebe9697835280750e6108cbf83a89d5fee758a5daf6937b27e322ba9c','8330362950b136dd7635403138b377ecb21b78630c810f15c346d3b11b02542e'),
 421:(542,'d8798e0767ba43cd534df5badac22ad1d2b0f72d973359610c0cb05c7ef98d47','7708b42478ca10790725acbaa1799c7e376543b09d6c4df99e1c76df0d59b225'),
 422:(175,'2a654fcf0dc46ad72e7c6e375723d03c78a3dfb50e8a06f11aac86f410426fc9','36672c4e29775ce3307d95f8165b0104dca49f5e5668d8abc59547c7b440c768'),
}
# T881 actual03 map114 kind4 entries. Base AN/INA only; resource385 has
# SCT effect810, whose rendering is separate and is not enabled by this builder.
MAP114_ACTORS=(385,386,418,423)
MAP114_SOURCE='docs/evidence/t881-area-damage-actual03/report.json (actual map114 kind4 entries; base AN/INA only)'
MAP114_VERIFIED={
 385:(523,'326d392f78558ffe88b58b9f6b858004c835da876d1f176ce6d9b5e8064822a2','659e1933b47cb95e8b30285a88265b67e4bc68da898ca6501e093ca3f02d38a4'),
 386:(517,'1a170849ad9787eb1a371bde2d91b0599f71c9632f13f5b6e135902fe36b0c2a','de72b3eff75252c78ec0f92761affeaf97b319a03971b548fe064c4c48a7bd43'),
 418:(522,'a9947349f173db863d3c970f78b4fd269ae77b6d637fec8aff61bed892cd2462','14568404d7aa95cbaa4b8929418976a7891cdc5fe0fb4e75c261f192583c8180'),
 423:(538,'e14af6314f97841c59e9fa2819e15cb1c3cfa327f60a50dc5a7bde10574f0f6f','334caf77d5f27049b7ca529e517eeb907e7168021df08880aa79ddf202aceb0e'),
}
# T904 fixed pet208 base art; presentation/live acceptance remain separate.
PET_TARGET_ACTORS=(208,)
PET_TARGET_SOURCE='docs/evidence/t904-pet20-presentation/source.json (original pet208 AN/INA; not live playback)'
PET_TARGET_VERIFIED={208:(67,'ffe7c0dc486c01d70be4e418a09541897f5b5063b795250f045af4d74704ec11','9d533ded9eaf5b58ae872dfc13e83b9de45f0277039736dd646f2ce50202bf8c')}
# T899 actual02 six owned pocket pets; base art only, not live playback.
CURRENT_PET_ACTORS=(341,327,278)
CURRENT_PET_SOURCE='docs/evidence/t899-pet20-root/actual02/report.json:initial_assets.pets (actual owned pocket pets; base AN/INA only)'
CURRENT_PET_VERIFIED={
 341:(180,'ce99b80a9925eaade6cde557b456f80453c8f4e025ad5e06764ff31570b16d55','e8f8fcb326c00156968d9cecfbd5354d7f0d5d7a1b3fec771c7e78cfd748ef03'),
 327:(160,'a11adb65f2e09ccc4dd8a10fbb9b54c372aa0e5bad0e96ef9d24e69953362e01','7000145219b8854f976321d63beec21c333ee432d8cd1df2977cc718a3378108'),
 278:(243,'213a89cb848b60a812efbe0e3946d6dbab2a49715bf5cae0fdf995cec959d84f','4cb3be9bbeabb9596fa97631e248075f70286254b9bea87cbf5ba219405ba075'),
}
# T944 actual02 map014 kind4 entries; original base AN/INA only.
MAP014_ACTORS=(199,202,219,220,225,226,228)
MAP014_SOURCE='docs/evidence/t944-map014-actual02/report.json.gz (actual map014 kind4 entries; base AN/INA only)'
MAP014_VERIFIED={
 199:(61,'0523201a4e05470f175758f793fc326f364fd0de1c21cc63ac5a38929d949fbd','1b50fb9a95c4e495a069d841bfe2e5a85781e545e2fc80ef8da4b97782dcd01e'),
 202:(65,'a8831cfcb3fc97ce86d6019eedae8614a0aebb40ad4f96bc373aa527ff08eb40','f140285ad04d1d8b1e53108955c05e3811be7b28674e043d09d283e7ffe65871'),
 219:(102,'841558ad0926f4a370401281e561397f03f928ef870db3005bb48d087ff4f5da','ec8c4478dce703ccac2e400c62bc4c46dff8b5b84fa14637e2b2b971df05ed26'),
 220:(78,'39cbf710d008c0888f860d97c2948311832294147b5bd25c75c671f7f2e0058d','9da501915ba5f85e3ae495f1c3993d893f5d6bf809d47cd25b04b640f90a0bcf'),
 225:(82,'0baafefa162dc72be7361b3266cbcb2111c5a4995d60ac7c7c66f91e767bf04b','e6558dbf97e98adf56fe8be68f6a6a9dd29206c0bb008f0a036b8885fefe29dc'),
 226:(104,'dc81e8eefd062c12d2e91006bd05be010b39d861d824d753aea11a03c4d69beb','0c3db491102a9f4d5aa3c9283c5cc53e5c4d2247f79d91110d5158fe1bb23d5b'),
 228:(83,'7da4e21b8243fcd3214e83bf2026d10b640b0cdc0551cc970ec15e9a56cabe79','4883d9231edc5734c3024ca764e987564373d5ee078da26e2db8a0540a4facc0'),
}
# Static s_mob rows from maps 017, 014, 002 and 025. Existing 29, 101 and
# 272 are already selected and verified as synthesis partners.
# Resources 247 and 256 on map 023 already have MAP023_ACTORS coverage.
HUNTING_MAP_SOURCES={
 53:'s_mob.MYD offset 15943, row 25, map 017 layer 4',
 93:'s_mob.MYD offset 16819, row 35, map 017 layer 2',
 203:'s_mob.MYD offset 13116, row 71, map 014 layer 1',
 214:'s_mob.MYD offset 604, row 83, map 002 layer 1',
 262:'s_mob.MYD offset 752, row 84, map 002 layer 1',
 65:'s_mob.MYD offset 896, row 88, map 002 layer 2',
 69:'s_mob.MYD offset 1332, row 96, map 002 layer 4',
 129:'s_mob.MYD offset 20784, row 81, map 025 layer 1',
 165:'s_mob.MYD offset 21080, row 86, map 025 layer 1',
 234:'s_mob.MYD offset 21228, row 87, map 025 layer 1',
 133:'s_mob.MYD offset 21376, row 90, map 025 layer 1',
 221:'s_mob.MYD offset 21524, row 93, map 025 layer 1',
 235:'s_mob.MYD offset 21672, row 94, map 025 layer 1',
 137:'s_mob.MYD offset 21820, row 97, map 025 layer 1',
 229:'s_mob.MYD offset 21968, row 98, map 025 layer 1',
 222:'s_mob.MYD offset 22116, row 99, map 025 layer 1',
 237:'s_mob.MYD offset 22263, row 100, map 025 layer 1',
}
HUNTING_MAP_ACTORS=tuple(HUNTING_MAP_SOURCES)
HUNTING_MAP_VERIFIED={
 53:(20,'c4984e0c50f7b9915e6aedfdbee2b4f1b2c5bbd44efb57588d202155649da0ed','a38acac9f93d7f0ad5508d4239b7022624f2693b3bfd774a11090e9ee4d0e28a'),
 93:(30,'2bbf57b2602f697bb52d4d8c4508516f823a84b2f9219a6c9e322cc513d46991','217f3cb104b5d3bea2a9cd3e856f99affaafa64d427ac12d26c961b286d2c887'),
 203:(64,'b73b9fb78c964c80889be0ba264b20359d9fc53340a2128b8471c5469c5dcae8','92abd0f03bb889fbeb14e3d588b0e852d0325fc9a85741bf809bedd218548c29'),
 214:(73,'2291ae9bf2610478e3944df5df8cbf05946cfff4ee18f045f8c61f65a0e99091','35581695081e98db803637b9250e0eada1678b31509a2ae5f4605da07549c26f'),
 262:(135,'9ceb0298b11cdd0cd17afbfbb1e60bf1cec120f76f17778385fcb56d42c6ed5e','f11f2144b3b1d45ee455253c4f96645a51ec1038905295255e2a569c0203f2e6'),
 65:(23,'f5b8311d98d3dabe334b2310ea88e2dc39f20f1cab2c2299981b041319faba29','1f843ac3ef7946515c2aa5e0caf7ae5a6b9dff33b81bc1f3c8bc93ddf6fe2906'),
 69:(24,'9ca102d3a0b17c4efd0aed44659e02ba2f359c3a6f359691c59879a8628e71dc','4ce6219be62c6184ee4f42682d4b8e8c2205514c4f701129322d33030adf54ae'),
 129:(39,'a50924a17aefde5fc0f04e24900738c9c5e679960e9dcebdd747372aec9ca66e','e7744c5c65418dbc3f94ac292d77084c62a622feb33fbfc86e1b55e8433f759b'),
 165:(48,'72dc0129db81d17ea978a48f848df7fbc3d08f1fda69d22f024fadab8565d538','f320ba869529481d177276d0a62f45c5f40ed2ac41464c3751557623340d94b1'),
 234:(109,'ab7b5597540d635b6e845be20ee573cc5f91b41a2045ee706ca20229de2bce1b','55fe641acfb6a5c33de29d14b0122a51e4e67f4648db0eea3545ae9b561ec1d3'),
 133:(40,'38b334a636ab1a3bcf39c943894e785c2ff5b5062bba31e7cf1b5f345066aa18','25a6a787b6f04784b4eaf4e33af92b6ecec2bc617cb4d5126fed40473043c398'),
 221:(79,'83c2204191009326a7a8f98efb6fe95c2bc84c1e85d496eb54175cc094292bc0','669960d03ab9ebeeafa2b5962588189f524b6fdf7e52efb395acbc5086da6f2e'),
 235:(110,'8dd67702053765f158a5158533ad6e14a7df6992bf19ababa61384d3a4fb2f5a','aa465ebdce68abaab20c376f3901085615d5e38cef6c9d1a013f4167bb1648a0'),
 137:(41,'01e740d1d925e043968023fd50434ba45537df093e5c712ff1346e5befe1750e','d31e9648684e34a1ec6e25129a2ff6f92c3f2550c24b6f5157c86be95297e645'),
 229:(106,'f23241fc5d0de2d634e819dfd6a50280b8284b02c5f866d0d0a5e45cd37d778f','119da1a3883dafaa41f6f58a18edc04b46d0acb45bf3b35623d3de07db7a2b8a'),
 222:(103,'75975c9b04478fa9da83b54993c9acb54f6677366b1ccf1e7ea2b520354cb68f','de9d4afdcd4c1fce35322a37547c7a9068902d5d2a0453ce51cf6137cf9ceede'),
 237:(87,'14baea0d761c5c3a8c4010e9c6f34d69e8bbb5fc290c3c4b13c9c36c5e77b8cd','294589cc025d4c8ab74765d010af07aa9d48d220d25e4a0b02eea7672ac22db0'),
}
BASE_ACTORS=LEGACY_ACTORS+BEGINNER_ACTORS+QUEST_ROUTE_ACTORS+QUEST2_ROUTE_ACTORS+MAP023_ACTORS+SYNTHESIS_PARTNER_ACTORS+SYNTHESIS_RESULT_ACTORS+MAP114_ACTORS+FOREST_ACTORS+PET_TARGET_ACTORS+CURRENT_PET_ACTORS+MAP014_ACTORS+HUNTING_MAP_ACTORS

# Static display scope. A server entity or authoritative pet is still required.
FRONTIER=registry()
FRONTIER_VERIFIED=actor_sources(FRONTIER)
FRONTIER_ACTORS=tuple(sorted(set(FRONTIER_VERIFIED)-set(BASE_ACTORS)))
# Append older areas after the original frontier export so existing shared
# banks retain their owner and URL.
RETURN_ROUTES=registry(routes=True)
RETURN_VERIFIED=actor_sources(RETURN_ROUTES)
VERIFIED_ACTORS=(QUEST_ROUTE_VERIFIED | MAP023_VERIFIED | SYNTHESIS_PARTNER_VERIFIED | SYNTHESIS_RESULT_VERIFIED |
                 FOREST_VERIFIED | MAP114_VERIFIED | PET_TARGET_VERIFIED | CURRENT_PET_VERIFIED |
                 MAP014_VERIFIED | HUNTING_MAP_VERIFIED | FRONTIER_VERIFIED)
if (RETURN_ROUTES['monster_sct']!=QUEST_MONSTER_SCT_SHA256 or
    any(v!=VERIFIED_ACTORS[r] for r,v in RETURN_VERIFIED.items() if r in VERIFIED_ACTORS)):
 raise ValueError('Conflicting original monster mappings')
# Keep art2 ordering intact. The recipe source is only a display selection.
RECIPE_ACTORS=tuple(row[1] for row in RETURN_ROUTES['recipe_mobs'])
if RECIPE_ACTORS!=(245,) or RETURN_VERIFIED[245][0]!=112:
 raise ValueError('Unexpected recipe material sprite')
RETURN_ACTORS=tuple(sorted(set(RETURN_VERIFIED)-set(BASE_ACTORS)-set(FRONTIER_ACTORS)-set(RECIPE_ACTORS)))
FRONTIER_ACTORS+=RETURN_ACTORS+RECIPE_ACTORS
VERIFIED_ACTORS.update(RETURN_VERIFIED)
TRAVEL=registry(travel=True)
TRAVEL_VERIFIED=actor_sources(TRAVEL)
if any(v!=VERIFIED_ACTORS[r] for r,v in TRAVEL_VERIFIED.items() if r in VERIFIED_ACTORS):
 raise ValueError('Conflicting travel monster mapping')
TRAVEL_ACTORS=tuple(sorted(set(TRAVEL_VERIFIED)-set(BASE_ACTORS)-set(FRONTIER_ACTORS)))
FRONTIER_ACTORS+=TRAVEL_ACTORS
VERIFIED_ACTORS.update(TRAVEL_VERIFIED)
DEFAULT_ACTORS=BASE_ACTORS+FRONTIER_ACTORS


def rows(name):
 b=(ROOT/'script'/f'{name}.sct').read_bytes()
 return [r.split('\t')for r in crypt(b,123,TABLE[500]).decode('gb18030',errors='replace').splitlines()if r.split('\t')[0].isdigit()]


def sha256(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()


def actor_ids(values):
 values=tuple(values)
 if not values or any(type(v)is not int or v<=0 for v in values):
  raise ValueError('actors must be nonempty positive integer resource IDs')
 return tuple(dict.fromkeys(values))


def positive_id(value):
 if not value.isascii() or not value.isdecimal() or int(value)<=0:
  raise argparse.ArgumentTypeError('actor resource ID must be a positive decimal integer')
 return int(value)


def load_actor(resource,meta):
 name=f"mh{meta['sprite']:03d}"
 if resource in VERIFIED_ACTORS:
  sprite,ina_sha,an_sha=VERIFIED_ACTORS[resource]
  if meta['sprite']!=sprite or sha256(ROOT/'script/monster.sct')!=QUEST_MONSTER_SCT_SHA256:
   raise ValueError(f'actor {resource}: changed quest Monster SCT mapping')
  for ext,expected in (('ina',ina_sha),('an',an_sha)):
   if sha256(ROOT/'sprite'/f'{name}.{ext}')!=expected:
    raise ValueError(f'actor {resource}: changed quest sprite {name}.{ext}')
 ina=parse_ina(ROOT/'sprite'/f'{name}.ina');imgs=an(name+'.an')
 enabled=[i for i,v in enumerate(ina['enabled'])if v]
 if resource==287:
  # mh264 is destination-dependent RGB565, not a second opaque PNG.
  # Export only the independent ordinary first layer of this pinned actor.
  if (enabled!=[0,1] or ina['names'][:2]!=['mh120','mh264']
      or sha256(ROOT/'sprite/mh264.an')!=FRONTIER['an']['mh264']):
   raise ValueError('Changed mixed-layer actor 287')
  enabled=[0]
 if resource in TRAVEL_ACTORS and name in TRAVEL_EFFECTS:
  # Only the independently decoded base layer is opaque sprite art.
  effect=TRAVEL_EFFECTS[name]
  if (enabled!=[0,1] or ina['names'][:2]!=[name,effect]
      or sha256(ROOT/'sprite'/f'{effect}.an')!=TRAVEL['an'][effect]):
   raise ValueError(f'Changed travel effect layer for {name}')
  enabled=[0]
 if len(enabled)!=1:
  raise ValueError(f'actor {resource} ({name}): unsupported enabled layers {enabled}')
 layer=enabled[0]
 # Existing exporter supports one original image layer, not guessed composites.
 if ina['names'][layer].lower()!=name:
  raise ValueError(f'actor {resource} ({name}): unexpected image layer source')
 for act in ina['actions']:
  if not 0<=act['id']<=5:continue
  for direction in range(ina['directions']):
   for step in act['steps']:
    idx,_=resolve(ina,act,step,layer,direction)
    if not 0<=idx<len(imgs):
     raise ValueError(f'actor {resource} ({name}): action {act["id"]} direction {direction} invalid AN frame {idx}')
 return name,ina,imgs,layer


def export_actor(resource,loaded,folder):
 name,ina,imgs,layer=loaded
 textures=[];unique={};clips={}
 for act in ina['actions']:
  if not 0<=act['id']<=5:continue
  for direction in range(ina['directions']):
   timeline=[]
   for i,step in enumerate(act['steps']):
    idx,flip=resolve(ina,act,step,layer,direction);key=(idx,flip)
    if key not in unique:
     f=imgs[idx]
     if f:
      dx,dy,im=f
      if flip:dx=-dx-im.width;im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
     else:dx=dy=0;im=Image.new('RGBA',(1,1))
     unique[key]=len(textures);textures.append({'dx':dx,'dy':dy,'im':im,'source_frame':idx,'flip':flip})
    timeline.append({'texture':unique[key],'ms':duration_ms('pet',i)})
   clips[f"{act['id']}:{direction}"]={'steps':timeline,'duration':sum(f['ms']for f in timeline)}
 if not textures:raise ValueError(f'actor {resource} ({name}): no actions 0..5')
 x=y=row=0
 for t in textures:
  im=t['im']
  if im.width>2048:raise ValueError(f'actor {resource}: frame wider than atlas')
  if x+im.width>2048:x=0;y+=row+2;row=0
  t.update(sx=x,sy=y,w=im.width,h=im.height);x+=im.width+2;row=max(row,im.height)
 atlas=Image.new('RGBA',(2048,y+row))
 for t in textures:atlas.alpha_composite(t.pop('im'),(t['sx'],t['sy']))
 atlas.save(folder/f'{resource}.png')
 pack={'source':name,'atlas':f'gameplay/{resource}.png','clips':clips,'textures':textures}
 coverage={'source':name,'layer':layer,'directions':ina['directions'],
           'source_frames':len(imgs),'textures':len(textures),'clips':len(clips),
           'step_references':sum(len(c['steps'])for c in clips.values()),
           'missing_actions':[a for a in range(6)if not any(c.startswith(f'{a}:')for c in clips)],
           'empty_source_frames':sorted({t['source_frame']for t in textures if imgs[t['source_frame']]is None}),
           'missing_frame_references':[]}
 return pack,coverage


def build(actors=None,output_dir=None):
 selected=actor_ids(DEFAULT_ACTORS if actors is None else actors)
 out=Path(output_dir)if output_dir is not None else OUT
 catalog={'items':{},'monsters':{}}
 for r in rows('monster'):catalog['monsters'][r[0]]={'name':r[1],'sprite':int(r[2]),'race':int(r[4])}
 for r in rows('item'):catalog['items'][r[0]]={'name':r[1],'icon_code':int(r[4]),'max_stack':int(r[7]),'type':int(r[9])}
 missing=[r for r in selected if str(r)not in catalog['monsters']]
 if missing:raise ValueError(f'unknown actor resource IDs: {missing}')
 # Reject missing source files, unsupported layers and invalid indices before writing.
 loaded={r:load_actor(r,catalog['monsters'][str(r)])for r in selected}
 folder=out/'gameplay';folder.mkdir(parents=True,exist_ok=True)
 ina=parse_ina(ROOT/'sprite/it000.ina');imgs=an('it000.an');unique={};icons=[]
 for item in catalog['items'].values():
  action,step=divmod(item['icon_code'],10000)
  try:
   act=next(a for a in ina['actions']if a['id']==action);idx=act['steps'][step]['layers'][0]['frame']+ina['strides'][0];flip=False # 0x45b835 always applies stride; icon call direction=1
   if not imgs[idx]:item['icon']=None;continue
   if idx not in unique:
    frame=imgs[idx];thumb=Image.new('RGBA',(40,40))
    if frame:
     im=frame[2].copy();im.thumbnail((36,36));thumb.alpha_composite(im,((40-im.width)//2,(40-im.height)//2))
    unique[idx]=len(icons);icons.append(thumb)
   item['icon']=unique[idx]
  except (IndexError,StopIteration):item['icon']=None
 atlas=Image.new('RGBA',(40*32,40*((len(icons)+31)//32)))
 for i,im in enumerate(icons):atlas.alpha_composite(im,(i%32*40,i//32*40))
 atlas.save(folder/'items.png')
 packs={};coverage={};by_source={}
 for resource,data in loaded.items():
  key=str(resource)
  # Keep historical artifact paths unchanged. Additional IDs with the exact
  # same AN/INA can point to an atlas already exported in this invocation.
  if resource in FRONTIER_ACTORS and data[0] in by_source:
   owner=by_source[data[0]]
   packs[key]=packs[owner]
   coverage[key]=dict(coverage[owner],atlas_resource=int(owner))
  else:
   packs[key],coverage[key]=export_actor(resource,data,folder)
   by_source.setdefault(data[0],key)
  if resource==287:
   coverage[key]['excluded_layer']='mh264.an: background-dependent marked layer, first layer only'
  print(resource,data[0],len(packs[str(resource)]['textures']),flush=True)
 (out/'game-catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 (out/'game-catalog.js').write_text('window.GAME_CATALOG='+json.dumps(catalog,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
 (out/'gameplay-assets.js').write_text('window.GAMEPLAY_ASSETS='+json.dumps(packs,separators=(',',':'))+';\n',encoding='utf-8')
 source_files=['sprite/it000.an','sprite/it000.ina']+sorted({f'sprite/{v[0]}.{ext}'for v in loaded.values()for ext in ['an','ina']})
 if 287 in selected:source_files.append('sprite/mh264.an')
 for r in selected:
  if r in TRAVEL_ACTORS and loaded[r][0] in TRAVEL_EFFECTS:
   source_files.append('sprite/'+TRAVEL_EFFECTS[loaded[r][0]]+'.an')
 output_files=['game-catalog.json','game-catalog.js','gameplay-assets.js','gameplay/items.png']+list(dict.fromkeys(p['atlas'] for p in packs.values()))
 report={'monsters':len(catalog['monsters']),'items':len(catalog['items']),'icon_textures':len(icons),'missing_icons':sum(i['icon']is None for i in catalog['items'].values()),
         'actors':{k:v['source']for k,v in packs.items()},'actor_coverage':coverage,
         'quest_route_selection_sources':{str(r):(QUEST2_ROUTE_SOURCE if r in QUEST2_ROUTE_ACTORS else QUEST_ROUTE_SOURCE) for r in selected if r in QUEST_ROUTE_ACTORS+QUEST2_ROUTE_ACTORS},
         'source_sha256':{n:sha256(ROOT/'script'/f'{n}.sct')for n in ['monster','item']},
         'sprite_source_sha256':{n:sha256(ROOT/n)for n in source_files},
         'output_sha256':{n:sha256(out/n)for n in output_files},
         'scope':'Selected SCT mappings and INA actions 0..5; default INA timing, no claim of full combat-effect/attack-speed fidelity'}
 if any(r in FRONTIER_ACTORS for r in selected):
  report['frontier_art']={
   'source':'tools/frontier-art.json, tools/return-route-art.json and tools/travel-art.json (original static records, no live presence claim)',
   'resources':[r for r in selected if r in FRONTIER_ACTORS],
   'attached_effects_exported':False,
  }
 if any(r in MAP023_ACTORS for r in selected):
  report['map023_selection_sources']={str(r):MAP023_SOURCE for r in selected if r in MAP023_ACTORS}
 if any(r in SYNTHESIS_PARTNER_ACTORS for r in selected):
  report['synthesis_partner_selection_sources']={str(r):SYNTHESIS_PARTNER_SOURCE for r in selected if r in SYNTHESIS_PARTNER_ACTORS}
 if any(r in SYNTHESIS_RESULT_ACTORS for r in selected):
  report['synthesis_result_selection_sources']={str(r):SYNTHESIS_RESULT_SOURCE for r in selected if r in SYNTHESIS_RESULT_ACTORS}
 if any(r in PET_TARGET_ACTORS for r in selected):
  report['pet_target_selection_sources']={str(r):PET_TARGET_SOURCE for r in selected if r in PET_TARGET_ACTORS}
 if any(r in CURRENT_PET_ACTORS for r in selected):
  report['current_pet_selection_sources']={str(r):CURRENT_PET_SOURCE for r in selected if r in CURRENT_PET_ACTORS}
  monster_rows={int(row[0]):row for row in rows('monster')}
  report['current_pet_base_scope']={str(r):{
   'sct_attached_effect':int(monster_rows[r][8]),
   'attached_effect_exported':False,
   'ina_events':[{'action':act['id'],'step':i,'events':step['events']}
                 for act in loaded[r][1]['actions'] for i,step in enumerate(act['steps'])
                 if step['events']!=[-1]*5],
   'events_played':False,'timing':'existing generic pet profile: 50ms per step; not original combat-speed validation'
  }for r in selected if r in CURRENT_PET_ACTORS}
 if any(r in FOREST_ACTORS for r in selected):
  report['forest_selection_sources']={str(r):FOREST_SOURCE for r in selected if r in FOREST_ACTORS}
 if any(r in MAP114_ACTORS for r in selected):
  report['map114_selection_sources']={str(r):MAP114_SOURCE for r in selected if r in MAP114_ACTORS}
  monster_rows={int(row[0]):row for row in rows('monster')}
  report['map114_base_scope']={str(r):{
   'sct_attached_effect':int(monster_rows[r][8]),
   'attached_effect_exported':False,
   'ina_events':[{'action':act['id'],'step':i,'events':step['events']}
                 for act in loaded[r][1]['actions'] for i,step in enumerate(act['steps'])
                 if step['events']!=[-1]*5],
   'events_played':False,'timing':'existing generic pet profile: 50ms per step; not original combat-speed validation'
  }for r in selected if r in MAP114_ACTORS}
 for family,sources in (('map014',dict.fromkeys(MAP014_ACTORS,MAP014_SOURCE)),
                        ('hunting_map',HUNTING_MAP_SOURCES)):
  group=[r for r in selected if r in sources]
  if not group:continue
  report[family+'_selection_sources']={str(r):sources[r] for r in group}
  monster_rows={int(row[0]):row for row in rows('monster')}
  report[family+'_base_scope']={str(r):{
   'sct_attached_effect':int(monster_rows[r][8]),
   'attached_effect_exported':False,
   'ina_events':[{'action':act['id'],'step':i,'events':step['events']}
                 for act in loaded[r][1]['actions'] for i,step in enumerate(act['steps'])
                 if step['events']!=[-1]*5],
   'events_played':False,'timing':'existing generic pet profile: 50ms per step; not original combat-speed validation'
  }for r in group}
 (out/'gameplay-assets-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(f'Exported {len(packs)} actors; validation: {out / "gameplay-assets-validation.json"}')
 return report


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 group=parser.add_mutually_exclusive_group()
 group.add_argument('--actors',type=positive_id,nargs='+',help='replace default actor selection with these SCT resource IDs')
 group.add_argument('--add-actors',type=positive_id,nargs='+',help='extend the default registered actor families')
 parser.add_argument('--output-dir',type=Path,default=OUT,help='generated cache directory (default: worktree web)')
 args=parser.parse_args()
 selected=args.actors if args.actors is not None else DEFAULT_ACTORS+tuple(args.add_actors or [])
 try:build(selected,args.output_dir)
 except (ValueError,FileNotFoundError)as exc:parser.error(str(exc))


if __name__=='__main__':main()
