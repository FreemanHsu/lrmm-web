/* Original pet skill15/21 at levels 3, 4 and 7.
 * Trusted live receipts and explicit 25ms phases; no gameplay or state writes.
 * Metadata pins below are derived from committed T920 source.json, not skill20. */
(function(root){
'use strict';
const Low=typeof module==='object'&&module.exports?require('./low-fireball-presentation.js'):root.LowFireballPresentation;
const {uint,sameArray,exactKeys,foot,direction,projected,drawFrame}=Low.helpers;
const PROFILE='pet15-21-levels3-7-original-v1',MAX_REQUESTS=256,MAX_SOUNDS=768;
const EVIDENCE='c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b';
const SOURCE_PINS={"MixMaster.exe":"666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a","data/script/skillinfo.sct":"ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899","data/script/monster.sct":"accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820","data/script/Sound.sct":"8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872","data/script/spl012.sct":"8cbe782e0920403ce6fc3c98212b110761080041579e4926ba04af5253bf1787","data/script/spl016.sct":"c3f34af5a704513ea2d8ec0cb96d78f500c4a57919272debc0a02291c466920a","data/script/spl072.sct":"776a2fcfb9346cad0f674876de175f1f33f51b115c3e898bd7501edcce88cd8b","data/script/spl076.sct":"6b01e812627a7f5955eb7c0a33dd693527e30974ea1a9bcea4160c20ea366a03","data/script/spl200.sct":"403b27f6fdc98ade8f67f7dfed13ca90dd95f50fd7c504f8029894d3b9ff049d","data/script/spl201.sct":"0d2b17da2363448f7c4d1c75eef33066d8d644ff55fe2465f83526f626c4226e","data/script/spl202.sct":"101535db90d1486c1bb0cf98bce20779cd048483c29653afad32e84bbb2fac61","data/script/spl203.sct":"8f813732c7bb82e6212f3638c321a383b5821fd24fccc5ef304ec51ddcf7f535","data/script/spl204.sct":"eb775e4bad8a77ef9d4cc03b392b3c20a77c200a94ca78d1f805b197de16339c","data/script/spl205.sct":"64019ada9873849bf00dfa95f5b1ec25b4f854de2abe62b5640cf386357ddd08","data/script/etcspl007.sct":"7a2d4f90b297984a337091d73b7a32e9af4f3e106ef67974766b053507ec1314","data/sprite/ef160.an":"780cb6413f8a912f02670cecdf45dfaf3a02bafd8598ca23deb5eb963dd7be0e","data/sprite/ef160.ina":"9c0516fd7ceb0b7f5aa0d167cccd1cfb1389c91b8e118f2196ad5e34261fb807","data/sprite/ef161.an":"01fc6002b7600c012d73862dc6d149122962d6214a89862e2975efcbb6b57904","data/sprite/ef161.ina":"7ed4b53b8e227b2e9b1e7858bce8714e032910643c95927c43a542d584e3aafa","data/sprite/ef170.an":"952a9dd6aab135e46f875457a3626f9cc517125f81d608c8eb7701cf14b90ddc","data/sprite/ef170.ina":"f9758e825e3f16c86cc1bcb887c1a1aff0947b13388ca5468947378795eb6654","data/sprite/ef171.an":"143dad9aa1f7168afd6c913fcb22a4e0527d900e38c3a9ff4d69639077f23614","data/sprite/ef171.ina":"2eeb88fa3b419e22b7210be675288136e0fd19c879908325405ccb3d00d85ad2","data/sprite/ef070.an":"3e13d0f3f0f76edcbb61cb3acfa1c88f5fe392381f9624154f18b57578538ed9","data/sprite/ef070.ina":"8d7d7180cde7e1301dba2c644ecc30bac48af03d8a068c9e69124d6b397216dc","data/sprite/ef080.an":"8c80f28310466f6041979efebbf009e06b4f04366829cab38a30d9b873d0081b","data/sprite/ef080.ina":"b3b808bea86639380e534bb2516c4afedff351b3eb627514e11255243a40ec2a","data/sprite/ef061.an":"55b1a9b4265133a776c40d5c978b5285652a91378e43d834f891d0dd2318a40e","data/sprite/ef061.ina":"d6fc401aa5014070268eb9230ed5ee7bda28e067bef9b1dd8fbc1f06924e12bb","data/sprite/ef062.an":"2de32dfcf8c60e0dfd20960905fb1462dd1d5c402c5157486feeb5a7b0e547ca","data/sprite/ef062.ina":"31c06f37431df845b4a3f4ba075e9ff94d7074021942cd7a31f0b32ad2e27c8e","data/sprite/ef063.an":"0e62c6cea7d69487b588105b2c4631553876b1fdd67cbf4af563cc1bb6c328e2","data/sprite/ef063.ina":"8609c468c01aaf7198522d61eacce03022e8e3e59ea0329412dd2c21b6ee82b2","data/sprite/ef071.an":"323ccc0fdce936f66e92df166220091e8af5a045f9290577335ba100c14b8970","data/sprite/ef071.ina":"9c1837a335aaff825097515eb3dfc17e3fd25d01ef5c76269f06b3ca2be623cd","data/sprite/ef072.an":"93e7f84b10d2f1cccda4ab6bb2a5a6653f0ed237c3518eb84ec24e1462570cb4","data/sprite/ef072.ina":"4d1de9f549aa05698dd85872787c2dd92b96c915a3260123420b940ac41b6ac5","data/sprite/ef073.an":"bd46e70feb6eff45bdafd9165265127157d7eba6510da3e337cdf26b0cb7d9c4","data/sprite/ef073.ina":"3a5981e289313216e08cf403ab3a581f5a7c9c414fdabc90e26c65a57f08c9fb","data/sprite/ef308.an":"dd3ea66a23b54145f9a312b10f96e5c61d499c732b5add4b37b6517aef8d9814","data/sprite/ef308.ina":"32f69516065f99a289a7bcd7a94a794443549931da44f423e482465bf5ba50ed","data/sprite/mh160.an":"7000145219b8854f976321d63beec21c333ee432d8cd1df2977cc718a3378108","data/sprite/mh160.ina":"a11adb65f2e09ccc4dd8a10fbb9b54c372aa0e5bad0e96ef9d24e69953362e01","data/sprite/mh180.an":"e8f8fcb326c00156968d9cecfbd5354d7f0d5d7a1b3fec771c7e78cfd748ef03","data/sprite/mh180.ina":"ce99b80a9925eaade6cde557b456f80453c8f4e025ad5e06764ff31570b16d55","data/sprite/mh735.an":"c6b3aeca5274c93b05ee5816f319339179ab0062455c76d382cf6f73f5abcd5c","data/sprite/mh735.ina":"e26b03ca2517dfd691d36745d9890dd4fda8be617ea3f66295a901da3f5bc5e4","data/sprite/mh731.an":"74a476a3ce3dcf6f1ca0a2c334b56ca1363b884a48e75e13c58b5abc845ebc40","data/sprite/mh731.ina":"f033f225747744863fea084c6ef52c9686ad7a582ddf61fb010d9a63da1fd905","data/effect/0092.wav":"1e708742211768dc9b736a8c2df5d33554655443cb529187fca6879436dc813c","data/effect/0093.wav":"c765c3a0166316afbd7fc0e725c257306462dd6688ed489251ead64b79fa77bd","data/effect/0098.wav":"9dc14bd9771359003a3ecc8281b5afff7be075f202e81a43c90ff9f768b610bd","data/effect/0189.wav":"5be1199d87884d63284f2b3772c183efe36341a2220c1eaf65e7fd17013f7546"};
const RESOURCE_DATA={"ef160":{"resource":"ef160","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":17,"frames":[[-45,-9,88,28],[-48,-17,94,38],[-49,-38,96,60],[-55,-59,104,83],[-58,-80,107,104],[-60,-98,109,122],[-60,-92,109,116],[-60,-94,109,118],[-60,-92,109,116],[-60,-92,122,116],[-74,-97,157,121],[-93,-111,195,135],[-60,-92,109,116],[-60,-92,109,116],[-60,-92,109,116],[-60,-92,109,116],[-60,-92,109,116],[-60,-92,108,116]],"steps":[[0,32],[1,32],[2,32],[3,32],[4,32],[5,32],[6,32],[7,32],[8,32],[9,32],[10,32],[11,32],[12,32],[13,32],[14,32],[15,32],[16,32],[17,32]]},"ef161":{"resource":"ef161","format":"marked_rgb565","action":1,"ticks_per_step":2,"completion_step":78,"frames":[[-34,-133,68,39],[-33,-133,66,39],[-31,-133,63,39],[-31,-134,61,41],[-31,-135,61,43],[-31,-135,61,43],[-31,-135,61,44],[-31,-135,61,43],[-31,-134,61,41],[-32,-133,63,39],[-34,-133,67,39]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[0,32],[0,32]]},"ef170":{"resource":"ef170","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":25,"frames":[[-34,-171,78,62],[-34,-179,78,72],[-42,-186,86,83],[-42,-220,97,126],[-42,-208,97,126],[-42,-209,97,142],[-43,-230,98,182],[-43,-208,98,181],[-43,-182,98,183],[-43,-154,98,172],[-58,-209,113,240],[-71,-173,137,209],[-53,-192,137,223],[-63,-158,127,193],[-78,-122,170,163],[-89,-135,200,151],[-98,-123,216,139],[-106,-107,230,123],[-56,-73,114,89],[-56,-68,116,84],[-56,-66,116,82],[-56,-66,116,82],[-56,-66,116,82],[-56,-66,116,82],[-56,-66,116,82],[-56,-66,116,82]],"steps":[[0,32],[1,32],[2,32],[3,32],[4,32],[5,32],[6,32],[7,32],[8,32],[9,32],[10,32],[11,32],[12,32],[13,32],[14,32],[15,32],[16,32],[17,32],[18,32],[19,32],[20,32],[21,32],[22,32],[23,32],[24,32],[25,32]]},"ef171":{"resource":"ef171","format":"marked_rgb565","action":1,"ticks_per_step":2,"completion_step":78,"frames":[[-30,-127,59,39],[-29,-126,58,38],[-28,-125,59,37],[-27,-126,59,38],[-26,-127,58,39],[-27,-128,59,39],[-28,-128,59,38],[-30,-128,59,39]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32]]},"ef070":{"resource":"ef070","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-37,-138,78,46],[-40,-139,88,53],[-46,-144,99,62],[-51,-148,109,69],[-55,-149,119,73],[-58,-151,127,78],[-62,-153,135,82],[-45,-154,105,70],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64],[-45,-148,101,64]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[18,32],[18,32],[19,32],[19,32],[20,32],[20,32],[21,32],[21,32],[22,32],[22,32],[23,32],[23,32]]},"ef080":{"resource":"ef080","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":51,"frames":[[-31,-144,71,50],[-56,-180,106,92],[-74,-186,142,101],[-85,-180,167,98],[-92,-180,183,100],[-93,-156,188,91],[-73,-157,148,82],[-52,-154,108,79],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64],[-45,-154,101,64]],"steps":[[0,32],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[13,32],[13,32],[14,32],[14,32],[15,32],[15,32],[16,32],[16,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32],[17,32]]},"ef061":{"resource":"ef061","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,66,18],[-56,-146,114,69],[-71,-156,141,100],[-33,-121,89,112],[-45,-121,107,118],[-55,-121,114,118],[-63,-121,126,143],[-68,-121,125,134],[-47,-121,109,111],[-54,-121,88,105],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef062":{"resource":"ef062","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,72,18],[-56,-146,114,71],[-71,-156,141,103],[-32,-121,88,112],[-45,-121,107,118],[-54,-121,118,127],[-58,-121,122,155],[-60,-121,131,145],[-50,-121,124,124],[-55,-121,89,119],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef063":{"resource":"ef063","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-121,18,18],[-32,-121,42,18],[-32,-121,66,18],[-56,-146,114,72],[-71,-156,141,102],[-33,-121,89,112],[-45,-121,107,118],[-57,-121,125,125],[-61,-121,132,154],[-59,-121,123,157],[-55,-121,120,130],[-57,-121,91,120],[-32,-121,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef071":{"resource":"ef071","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-124,18,18],[-32,-124,42,18],[-33,-125,68,52],[-56,-149,114,93],[-71,-159,141,121],[-46,-125,106,117],[-57,-125,127,123],[-71,-125,150,143],[-68,-125,141,165],[-63,-125,122,164],[-51,-125,108,140],[-51,-125,86,134],[-33,-125,68,20]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef072":{"resource":"ef072","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-124,18,18],[-32,-124,42,18],[-32,-124,66,51],[-56,-149,114,94],[-71,-159,141,121],[-43,-124,103,116],[-57,-124,128,122],[-68,-124,143,146],[-67,-124,142,163],[-61,-124,124,160],[-49,-124,107,140],[-48,-124,82,129],[-32,-124,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef073":{"resource":"ef073","format":"marked_rgb565","action":0,"ticks_per_step":2,"completion_step":47,"frames":[[-32,-124,18,18],[-32,-124,42,18],[-32,-124,66,52],[-56,-149,114,95],[-71,-159,141,123],[-47,-124,107,116],[-57,-124,127,122],[-72,-124,148,138],[-65,-124,134,160],[-59,-124,117,163],[-53,-124,111,135],[-51,-124,85,130],[-32,-124,66,18]],"steps":[[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0],[0,31],[0,63],[0,32],[1,32],[1,32],[2,32],[2,32],[3,32],[3,32],[4,32],[4,32],[5,32],[5,32],[6,32],[6,32],[7,32],[7,32],[8,32],[8,32],[9,32],[9,32],[10,32],[10,32],[11,32],[11,32],[12,32],[12,32],[12,32],[12,32]]},"ef308":{"resource":"ef308","format":"ordinary_rgb555","action":0,"ticks_per_step":2,"completion_step":29,"frames":[[-30,-100,0,0],[-29,-26,54,16],[-29,-37,54,16],[-29,-47,54,16],[-29,-57,54,16],[-29,-67,54,16],[-29,-77,54,16],[-29,-87,54,16],[-29,-97,54,16]],"steps":[[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[0,32],[1,32],[2,32],[3,32],[4,32],[5,32],[6,32],[7,32],[8,32],[8,32],[8,32],[8,32],[8,32],[8,32]]}};
const FAMILY_DATA={"15:3":{"skill":15,"level":3,"base":{"resource":"ef160","script":"spl012","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":17,"creation_sound":92,"successor_trigger":2},"successor":{"resource":"ef161","script":"spl012","slot":1,"trigger":2,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":1,"offset":[0,0],"ticks_per_step":2,"completion_step":78,"creation_sound":93,"successor_trigger":null},"random_extras":[],"resisted_extra":{"resource":"ef308","script":"etcspl007","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":29,"creation_sound":0,"successor_trigger":null}},"15:7":{"skill":15,"level":7,"base":{"resource":"ef170","script":"spl016","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":25,"creation_sound":92,"successor_trigger":2},"successor":{"resource":"ef171","script":"spl016","slot":1,"trigger":2,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":1,"offset":[0,0],"ticks_per_step":2,"completion_step":78,"creation_sound":93,"successor_trigger":null},"random_extras":[],"resisted_extra":{"resource":"ef308","script":"etcspl007","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":29,"creation_sound":0,"successor_trigger":null}},"21:3":{"skill":21,"level":3,"base":{"resource":"ef070","script":"spl072","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null},"successor":null,"random_extras":[{"resource":"ef071","script":"spl203","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null},{"resource":"ef072","script":"spl204","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null},{"resource":"ef073","script":"spl205","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null}],"resisted_extra":{"resource":"ef308","script":"etcspl007","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":29,"creation_sound":0,"successor_trigger":null}},"21:7":{"skill":21,"level":7,"base":{"resource":"ef080","script":"spl076","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":51,"creation_sound":98,"successor_trigger":null},"successor":null,"random_extras":[{"resource":"ef061","script":"spl200","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null},{"resource":"ef062","script":"spl201","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null},{"resource":"ef063","script":"spl202","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":47,"creation_sound":98,"successor_trigger":null}],"resisted_extra":{"resource":"ef308","script":"etcspl007","slot":0,"trigger":1,"active":1,"attach":2,"pass":1,"motion":0,"posture":1,"direction":0,"action":0,"offset":[0,0],"ticks_per_step":2,"completion_step":29,"creation_sound":0,"successor_trigger":null}}};
const ACTOR_DATA={"327":{"resource":327,"sprite":"mh160","layer":0,"action":3,"ticks_per_step":2,"step_count":10,"sound_events":[{"step":6,"id":189}],"direction_frames":[[[15,false],[15,false],[16,false],[16,false],[17,false],[17,false],[18,false],[18,false],[19,false],[19,false]],[[43,false],[43,false],[44,false],[44,false],[45,false],[45,false],[46,false],[46,false],[47,false],[47,false]],[[71,false],[71,false],[72,false],[72,false],[73,false],[73,false],[74,false],[74,false],[75,false],[75,false]],[[99,false],[99,false],[100,false],[100,false],[101,false],[101,false],[102,false],[102,false],[103,false],[103,false]],[[127,false],[127,false],[128,false],[128,false],[129,false],[129,false],[130,false],[130,false],[131,false],[131,false]],[[99,true],[99,true],[100,true],[100,true],[101,true],[101,true],[102,true],[102,true],[103,true],[103,true]],[[71,true],[71,true],[72,true],[72,true],[73,true],[73,true],[74,true],[74,true],[75,true],[75,true]],[[43,true],[43,true],[44,true],[44,true],[45,true],[45,true],[46,true],[46,true],[47,true],[47,true]]]},"341":{"resource":341,"sprite":"mh180","layer":0,"action":3,"ticks_per_step":2,"step_count":12,"sound_events":[],"direction_frames":[[[18,false],[18,false],[19,false],[19,false],[20,false],[20,false],[21,false],[21,false],[22,false],[22,false],[23,false],[23,false]],[[47,false],[47,false],[48,false],[48,false],[49,false],[49,false],[50,false],[50,false],[51,false],[51,false],[52,false],[52,false]],[[76,false],[76,false],[77,false],[77,false],[78,false],[78,false],[79,false],[79,false],[80,false],[80,false],[81,false],[81,false]],[[105,false],[105,false],[106,false],[106,false],[107,false],[107,false],[108,false],[108,false],[109,false],[109,false],[110,false],[110,false]],[[134,false],[134,false],[135,false],[135,false],[136,false],[136,false],[137,false],[137,false],[138,false],[138,false],[139,false],[139,false]],[[105,true],[105,true],[106,true],[106,true],[107,true],[107,true],[108,true],[108,true],[109,true],[109,true],[110,true],[110,true]],[[76,true],[76,true],[77,true],[77,true],[78,true],[78,true],[79,true],[79,true],[80,true],[80,true],[81,true],[81,true]],[[47,true],[47,true],[48,true],[48,true],[49,true],[49,true],[50,true],[50,true],[51,true],[51,true],[52,true],[52,true]]]},"2034":{"resource":2034,"sprite":"mh735","layer":0,"action":3,"ticks_per_step":2,"step_count":20,"sound_events":[],"direction_frames":[[[20,false],[20,false],[20,false],[20,false],[21,false],[21,false],[21,false],[21,false],[22,false],[22,false],[22,false],[22,false],[23,false],[23,false],[23,false],[23,false],[24,false],[24,false],[24,false],[24,false]],[[67,false],[67,false],[67,false],[67,false],[68,false],[68,false],[68,false],[68,false],[69,false],[69,false],[69,false],[69,false],[70,false],[70,false],[70,false],[70,false],[71,false],[71,false],[71,false],[71,false]],[[114,false],[114,false],[114,false],[114,false],[115,false],[115,false],[115,false],[115,false],[116,false],[116,false],[116,false],[116,false],[117,false],[117,false],[117,false],[117,false],[118,false],[118,false],[118,false],[118,false]],[[161,false],[161,false],[161,false],[161,false],[162,false],[162,false],[162,false],[162,false],[163,false],[163,false],[163,false],[163,false],[164,false],[164,false],[164,false],[164,false],[165,false],[165,false],[165,false],[165,false]],[[208,false],[208,false],[208,false],[208,false],[209,false],[209,false],[209,false],[209,false],[210,false],[210,false],[210,false],[210,false],[211,false],[211,false],[211,false],[211,false],[212,false],[212,false],[212,false],[212,false]],[[161,true],[161,true],[161,true],[161,true],[162,true],[162,true],[162,true],[162,true],[163,true],[163,true],[163,true],[163,true],[164,true],[164,true],[164,true],[164,true],[165,true],[165,true],[165,true],[165,true]],[[114,true],[114,true],[114,true],[114,true],[115,true],[115,true],[115,true],[115,true],[116,true],[116,true],[116,true],[116,true],[117,true],[117,true],[117,true],[117,true],[118,true],[118,true],[118,true],[118,true]],[[67,true],[67,true],[67,true],[67,true],[68,true],[68,true],[68,true],[68,true],[69,true],[69,true],[69,true],[69,true],[70,true],[70,true],[70,true],[70,true],[71,true],[71,true],[71,true],[71,true]]]},"2035":{"resource":2035,"sprite":"mh731","layer":0,"action":3,"ticks_per_step":2,"step_count":17,"sound_events":[],"direction_frames":[[[18,false],[18,false],[18,false],[19,false],[19,false],[19,false],[20,false],[20,false],[20,false],[20,false],[21,false],[21,false],[21,false],[21,false],[22,false],[22,false],[22,false]],[[62,false],[62,false],[62,false],[63,false],[63,false],[63,false],[64,false],[64,false],[64,false],[64,false],[65,false],[65,false],[65,false],[65,false],[66,false],[66,false],[66,false]],[[106,false],[106,false],[106,false],[107,false],[107,false],[107,false],[108,false],[108,false],[108,false],[108,false],[109,false],[109,false],[109,false],[109,false],[110,false],[110,false],[110,false]],[[150,false],[150,false],[150,false],[151,false],[151,false],[151,false],[152,false],[152,false],[152,false],[152,false],[153,false],[153,false],[153,false],[153,false],[154,false],[154,false],[154,false]],[[194,false],[194,false],[194,false],[195,false],[195,false],[195,false],[196,false],[196,false],[196,false],[196,false],[197,false],[197,false],[197,false],[197,false],[198,false],[198,false],[198,false]],[[150,true],[150,true],[150,true],[151,true],[151,true],[151,true],[152,true],[152,true],[152,true],[152,true],[153,true],[153,true],[153,true],[153,true],[154,true],[154,true],[154,true]],[[106,true],[106,true],[106,true],[107,true],[107,true],[107,true],[108,true],[108,true],[108,true],[108,true],[109,true],[109,true],[109,true],[109,true],[110,true],[110,true],[110,true]],[[62,true],[62,true],[62,true],[63,true],[63,true],[63,true],[64,true],[64,true],[64,true],[64,true],[65,true],[65,true],[65,true],[65,true],[66,true],[66,true],[66,true]]]}};
function casterProfile(c){
 if(!exactKeys(c,['slot','generation','resource','level'])||!uint(c.slot,2)||!uint(c.generation)||!c.generation)return null;
 if([327,341].includes(c.resource)&&uint(c.level,59)&&c.level>=38){
  return {skill:c.resource===327?15:21,level:c.level<45?3:4,cost:c.level<45?16:23};
 }
 if([2035,2034].includes(c.resource)&&c.level===200)return {skill:c.resource===2035?15:21,level:7,cost:50};
 return null;
}
// Exact metadata comparison excludes extra fields and preserves bool mirrors.
function sameData(value,spec){
 if(Array.isArray(spec))return Array.isArray(value)&&value.length===spec.length&&Array.from(value).every((v,i)=>sameData(v,spec[i]));
 if(spec&&typeof spec==='object')return exactKeys(value,Object.keys(spec))&&Object.keys(spec).every(k=>sameData(value[k],spec[k]));
 return value===spec;
}
function validPack(pack){
 if(!pack||pack.schema_version!==1||pack.profile!==PROFILE||pack.tick_ms!==25||pack.evidence_sha256!==EVIDENCE||
  !sameData(pack.source_sha256,SOURCE_PINS)||!exactKeys(pack.resources,Object.keys(RESOURCE_DATA))||
  !sameData(pack.families,FAMILY_DATA)||!sameData(pack.actors,ACTOR_DATA)||!exactKeys(pack.sounds,['92','93','98','189']))return false;
 for(const [key,data] of Object.entries(RESOURCE_DATA)){
  const r=pack.resources[key];
  if(!exactKeys(r,['resource','format','frames','steps','action','ticks_per_step','completion_step'])||
   !['resource','format','action','ticks_per_step','completion_step'].every(k=>r[k]===data[k])||
   !Array.isArray(r.steps)||r.steps.length!==data.steps.length||!Array.isArray(r.frames)||r.frames.length!==data.frames.length)return false;
  if(!Array.from(r.steps).every((step,i)=>exactKeys(step,['frame','flags','visible'])&&step.frame===data.steps[i][0]&&step.flags===data.steps[i][1]&&step.visible===!!(step.flags&32)))return false;
  if(!Array.from(r.frames).every((f,i)=>{
   if(!exactKeys(f,['x','y','width','height','pixels'])||!sameArray([f.x,f.y,f.width,f.height],data.frames[i])||!Array.isArray(f.pixels)||f.pixels.length>f.width*f.height)return false;
   let previous=-1;
   return Array.from(f.pixels).every(p=>{
    const marked=r.format==='marked_rgb565';
    if(!Array.isArray(p)||p.length!==(marked?4:3)||!Array.from(p).every(Number.isInteger))return false;
    const [x,y]=p,index=y*f.width+x,color=p[marked?3:2];
    if(!uint(x,f.width-1)||!uint(y,f.height-1)||!uint(color,marked?0x7fff:0xffff)||marked&&!uint(p[2],30)||index<=previous)return false;
    previous=index;return true;
   });
  }))return false;
 }
 return Object.entries({92:15126,93:19784,98:37703,189:9565}).every(([id,frames])=>{
  const snd=pack.sounds[id],file=id.padStart(4,'0')+'.wav';
  return exactKeys(snd,['id','file','sha256','sample_rate','channels','sample_width','sample_frames'])&&snd.id===Number(id)&&snd.file===file&&snd.sha256===SOURCE_PINS['data/effect/'+file]&&snd.sample_rate===22050&&snd.channels===2&&snd.sample_width===2&&snd.sample_frames===frames;
 });
}
// Ordinary AN is opaque RGB555 at sparse pixels, unlike marked RGB565 blending.
function drawOrdinary(ctx,frame,position,camera){
 if(!ctx?.canvas||!foot(position)||!camera||![camera.x,camera.y].every(Number.isFinite))return false;
 const x=Math.round(position.x-camera.x+frame.x),y=Math.round(position.y-camera.y+frame.y);
 const left=Math.max(0,x),top=Math.max(0,y),right=Math.min(ctx.canvas.width,x+frame.width),bottom=Math.min(ctx.canvas.height,y+frame.height);
 if(right<=left||bottom<=top)return false;
 const region=ctx.getImageData(left,top,right-left,bottom-top),data=region.data;
 for(const [px,py,color] of frame.pixels){
  const sx=x+px,sy=y+py;if(sx<left||sx>=right||sy<top||sy>=bottom)continue;
  const i=((sy-top)*region.width+sx-left)*4;
  data[i]=Math.floor(((color>>10)&31)*255/31);data[i+1]=Math.floor(((color>>5)&31)*255/31);data[i+2]=Math.floor((color&31)*255/31);data[i+3]=255;
 }
 ctx.putImageData(region,left,top);return true;
}
const validTarget=t=>exactKeys(t,['key','resource','entry_generation'])&&typeof t.key==='string'&&/^4:(0|[1-9][0-9]{0,3})$/.test(t.key)&&Number(t.key.slice(2))<=1023&&uint(t.resource,65535)&&t.resource>0&&uint(t.entry_generation)&&t.entry_generation>0;
const sameCaster=(a,b)=>!!a&&!!b&&['slot','generation','resource','level'].every(k=>a[k]===b[k]);
const sameTarget=(a,b)=>!!a&&!!b&&['key','resource','entry_generation'].every(k=>a[k]===b[k]);
function identity(b){
 return !!b&&!!casterProfile(b.caster)&&validTarget(b.target)&&!!b.casterActor&&!!b.targetActor&&b.casterActor!==b.targetActor&&
  foot(b.casterActor.pos)&&foot(b.targetActor.pos)&&uint(b.mapWidth,256)&&b.mapWidth>0&&uint(b.mapHeight,256)&&b.mapHeight>0&&uint(b.logicTick)&&
  uint(b.casterAction,5)&&uint(b.targetAction,5)&&typeof b.casterDead==='boolean'&&typeof b.targetDead==='boolean';
}
const bindingKey=b=>b.caster.slot+'/'+b.target.key;
const sameActors=(a,b)=>identity(b)&&sameCaster(a.caster,b.caster)&&sameTarget(a.target,b.target)&&['casterActor','targetActor','mapWidth','mapHeight'].every(k=>a[k]===b[k]);
function bindingMap(bindings){
 const map=new Map();if(Array.isArray(bindings))for(const b of bindings){
  if(!b?.caster||!b.target)continue;const key=bindingKey(b);
  map.set(key,map.has(key)?null:identity(b)?b:null);
 }return map;
}
const validContext=c=>!!c&&!!c.world&&typeof c.world==='object'&&uint(c.epoch)&&uint(c.generation);
const sameContext=(a,b)=>!!a&&!!b&&['world','epoch','generation'].every(k=>a[k]===b[k]);
function receipt(op,context){
 const profile=casterProfile(op?.caster);
 return !!profile&&op.kind==='pet_target'&&op.skill===profile.skill&&op.level===profile.level&&op.epoch===context.epoch&&
  ((op.status==='confirmed'&&op.raw_result===1)||(op.status==='resisted'&&op.raw_result===14))&&op.mp_observed===true&&op.result_observed===true&&
  !op.prior_session&&!op.snapshot&&!op.history&&!['http','snapshot','history','prior_session'].includes(op.source)&&
  exactKeys(op.target,['kind','id','generation','resource'])&&op.target.kind===4&&uint(op.target.id,1023)&&uint(op.target.generation)&&op.target.generation>0&&uint(op.target.resource,65535)&&op.target.resource>0&&
  exactKeys(op.expected,['mp','cost'])&&uint(op.expected.mp,65535)&&op.expected.mp>=profile.cost&&op.expected.cost===profile.cost&&
  typeof op.request_id==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(op.request_id);
}
const spectatorMode=Symbol('spectator');
class PetFamilyPresentation {
 constructor(pack,{now=()=>performance.now(),audioFactory=url=>new Audio(url),baseUrl='pet-family/',soundEnabled=false,volume=1,pickVariant=()=>Math.floor(Math.random()*3)}={},mode){
  this.observer=mode===spectatorMode;
  this.pack=this.observer||validPack(pack)?pack:null;this.now=now;this.audioFactory=audioFactory;this.baseUrl=baseUrl;this.pickVariant=pickVariant;
  this.context=null;this.contextIdentity=null;this.seenContext=null;this.seen=new Set();this.instances=[];this.soundStates=new Map();
  this.soundEnabled=soundEnabled===true;this.volume=1;this.setVolume(volume);this.destroyed=false;
  Object.defineProperty(this,'limitations',{value:Object.freeze(['target_action2_and_species_audio_unimplemented','windows_audio_and_same_tick_phase_unverified','windows_crt_random_state_not_reproduced','request_limit_256_per_context',...(!this.pack?['invalid_asset_pack']:[])]),enumerable:true});
 }
 reset(context){
  this.instances=[];this._stopSounds();this.context=!this.destroyed&&validContext(context)?context:null;
  this.contextIdentity=this.context?{world:context.world,epoch:context.epoch,generation:context.generation,map:context.world.map}:null;
  if(this.contextIdentity&&(!sameContext(this.seenContext,this.contextIdentity)||this.seenContext.map!==this.contextIdentity.map)){
   this.seen.clear();this.seenContext={...this.contextIdentity};
  }
 }
 _live(){
  if(this.destroyed||!this.context)return false;
  if(!sameContext(this.context,this.contextIdentity)||this.context.world.map!==this.contextIdentity.map){this.reset(null);return false}return true;
 }
 observe(operation,context,binding){
  if(this.observer||!this._live()||!this.pack||context!==this.context||!receipt(operation,context))return false;
  const id=operation.request_id;
  if(this.seen.has(id)||this.seen.size>=MAX_REQUESTS)return false;
  // Consume missing/currently incompatible bindings too: never backfill visuals.
  this.seen.add(id);
  const target={key:'4:'+operation.target.id,resource:operation.target.resource,entry_generation:operation.target.generation};
  if(!identity(binding)||!sameCaster(operation.caster,binding.caster)||!sameTarget(target,binding.target))return false;
  return this._begin(id,operation,binding);
 }
 // 9A identifies a visible cast only. No owner receipt, audio, MP or control state.
 spectator(event,context,binding){
  if(this.observer||this.destroyed||!this.pack||!validContext(context)||!identity(binding)||
     binding.casterDead||binding.targetDead||![1,14].includes(event?.raw_result))return null;
  const profile=casterProfile(binding.caster);
  if(![327,341].includes(binding.caster.resource)||event.skill!==profile.skill||event.level!==profile.level)return null;
  const visual=new PetFamilyPresentation(this.pack,{now:this.now},spectatorMode);
  visual.reset(context);
  return visual._begin(null,event,binding)?visual:null;
 }
 _begin(id,operation,binding){
  // spl013/073 have identical slots to spl012/072, including the same rank
  // 3/4 random branch for skill 21. Only the visual resources are shared.
  const artLevel=operation.level===4?3:operation.level;
  const family=this.pack.families[operation.skill+':'+artLevel];
  let variant=null;
  if(family.random_extras.length){
   try{variant=this.pickVariant()}catch(_){return false}
   if(!uint(variant,2))return false; // Consumed above: invalid selection never redraws.
  }
  const time=this.now();if(!Number.isFinite(time))return false;
  this._expirePendingSounds(time);
  for(const old of this.instances)if(old.actors.casterActor===binding.casterActor)this._cancelPose(old);
  const actors={caster:{...binding.caster},target:{...binding.target},casterActor:binding.casterActor,targetActor:binding.targetActor,mapWidth:binding.mapWidth,mapHeight:binding.mapHeight};
  const instance={requestId:id,actors,family,variant,allowSuccessor:operation.raw_result===1&&family.successor!==null,
   successorCreated:false,tick:0,lastLogicTick:binding.logicTick,direction:direction(projected(binding.casterActor.pos,binding),projected(binding.targetActor.pos,binding)),
   poseCancelled:binding.casterDead||binding.casterAction!==0,effects:[]};
  this.instances.push(instance);
  this._createEffect(instance,family.base,time);
  if(variant!==null)this._createEffect(instance,family.random_extras[variant],time);
  if(operation.raw_result===14)this._createEffect(instance,family.resisted_extra,time);
  return true;
 }
 _createEffect(instance,slot,time){
  const effect={spec:slot,resource:this.pack.resources[slot.resource],createdTick:instance.tick,step:0,timer:0,completed:false,removed:false};
  instance.effects.push(effect);
  if(slot.creation_sound)this._playSound(instance,slot.creation_sound,'creation',time,effect);
 }

 _cancelPose(instance){
  instance.poseCancelled=true;
  for(const [sound,state] of this.soundStates)if(state.instance===instance&&state.kind==='actor')this._releaseSound(sound,true);
 }
 _remove(instance){
  this.instances=this.instances.filter(i=>i!==instance);
  for(const [sound,state] of this.soundStates)if(state.instance===instance)this._releaseSound(sound,true);
 }
 _retainOne(instance,b){
  if(!sameActors(instance.actors,b)){this._remove(instance);return false}
  if(b.casterDead||b.casterAction!==0)this._cancelPose(instance);
  return true;
 }
 retainActors(bindings){
  if(!this._live())return false;const current=bindingMap(bindings);
  for(const i of [...this.instances])this._retainOne(i,current.get(bindingKey(i.actors)));
  // Playing sounds may naturally outlive particles, but never their binding.
  for(const [sound,state] of this.soundStates){
   const b=current.get(bindingKey(state.instance.actors));
   if(!sameActors(state.instance.actors,b)||state.kind==='actor'&&(b.casterDead||b.casterAction!==0))this._releaseSound(sound,true);
  }
  this._expirePendingSounds();return this.instances.length>0;
 }
 step25ms(bindings){
  if(!this.retainActors(bindings))return false;const current=bindingMap(bindings),time=this.now();let advanced=false;
  for(const i of [...this.instances]){
   const b=current.get(bindingKey(i.actors));if(b.logicTick<=i.lastLogicTick)continue;
   i.lastLogicTick=b.logicTick;i.tick++;advanced=true;
   const actor=this.pack.actors[i.actors.caster.resource];
   if(!i.poseCancelled&&i.tick%2===0&&i.tick<=actor.step_count*2){
    const event=actor.sound_events.find(e=>e.step===i.tick/2-1);if(event)this._playSound(i,event.id,'actor',time);
   }
   for(const e of [...i.effects]){
    if(e.removed)continue;if(e.completed){e.removed=true;continue}
    if(++e.timer>=e.spec.ticks_per_step){e.timer=0;if(++e.step>=e.spec.completion_step){e.step=0;e.completed=true}}
   }
   // Both bindings were retained for this actual phase. Append after advancing
   // existing layers, so the successor begins at step0 on the completion tick.
   if(i.allowSuccessor&&!i.successorCreated&&i.effects[0].completed){
    i.successorCreated=true;this._createEffect(i,i.family.successor,time);
   }
   if(i.effects.every(e=>e.removed))this.instances=this.instances.filter(v=>v!==i);
  }
  this._expirePendingSounds(time);return advanced;
 }
 casterPose(binding){
  if(!this._live()||!identity(binding))return null;let pose=null;
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding)&&!i.poseCancelled&&i.tick<this.pack.actors[i.actors.caster.resource].step_count*2)
   pose={action:3,direction:i.direction,step:Math.floor(i.tick/2),pet_family_skill:true};
  return pose;
 }
 drawTargetAfterBody(ctx,binding,camera){
  if(!this._live()||!identity(binding))return false;let drawn=false;
  // Called in the target's normal Y queue, immediately after its body.
  for(const i of [...this.instances])if(bindingKey(i.actors)===bindingKey(binding)&&this._retainOne(i,binding))for(const e of [...i.effects]){
   const step=e.resource.steps[e.step];if(e.removed||!step.visible)continue;
   drawn=(e.resource.format==='marked_rgb565'?drawFrame:drawOrdinary)(ctx,e.resource.frames[step.frame],binding.targetActor.pos,camera)||drawn;
  }
  return drawn;
 }
 setSoundEnabled(enabled){this.soundEnabled=enabled===true;if(!this.soundEnabled)this._stopSounds()}
 setVolume(volume){
  if(typeof volume!=='number'||!Number.isFinite(volume))return false;
  this.volume=Math.max(0,Math.min(1,volume));for(const sound of this.soundStates.keys()){try{sound.volume=this.volume}catch(_){}}return true;
 }
 _releaseSound(sound,stop){
  this.soundStates.delete(sound);try{sound.onended=null;sound.onerror=null;sound.onplaying=null}catch(_){}
  if(stop){try{sound.pause()}catch(_){}try{sound.currentTime=0}catch(_){}}
 }
 _stopSounds(){for(const sound of [...this.soundStates.keys()])this._releaseSound(sound,true)}
 _soundExpired(state,time){
  const i=state.instance,actor=this.pack.actors[i.actors.caster.resource];
  return this.destroyed||state.context!==this.context||!sameContext(state.identity,this.context)||state.identity.map!==this.context?.world.map||
   (state.kind==='creation'?state.effect.completed||state.effect.removed:i.poseCancelled||i.tick>=actor.step_count*2)||
   Number.isFinite(time)&&time-state.started>=state.pendingLife;
 }
 _expirePendingSounds(time=this.now()){
  for(const [sound,state] of this.soundStates)if(!state.playing&&this._soundExpired(state,time))this._releaseSound(sound,true);
 }
 _markPlaying(sound,state){
  if(this.soundStates.get(sound)!==state){if(!this.soundStates.has(sound))this._releaseSound(sound,true);return}
  if(state.playing)return;if(this._soundExpired(state,this.now())){this._releaseSound(sound,true);return}state.playing=true;
 }
 _playSound(instance,id,kind,time,effect=null){
  if(this.observer||!this.soundEnabled||!Number.isFinite(time)||this.soundStates.size>=MAX_SOUNDS)return;let sound;
  try{
   const spec=this.pack.sounds[id];sound=this.audioFactory(this.baseUrl+spec.file);
   if(!sound||typeof sound.play!=='function'||typeof sound.pause!=='function')return;
   const state={instance,id,kind,effect,started:time,pendingLife:kind==='creation'?effect.spec.completion_step*50:spec.sample_frames/22050*1000,context:this.context,identity:{...this.contextIdentity},playing:false};
   this.soundStates.set(sound,state);sound.volume=this.volume;sound.loop=false;
   sound.onended=()=>this._releaseSound(sound,false);sound.onerror=()=>this._releaseSound(sound,true);sound.onplaying=()=>this._markPlaying(sound,state);
   const result=sound.play();if(result&&typeof result.then==='function')Promise.resolve(result).then(()=>this._markPlaying(sound,state),()=>this._releaseSound(sound,true));
  }catch(_){if(sound)this._releaseSound(sound,true)}
 }
 destroy(){this.destroyed=true;this.reset(null);this.seen.clear();this.seenContext=null}
}
PetFamilyPresentation.validPack=validPack;
root.PetFamilyPresentation=PetFamilyPresentation;
if(typeof module==='object'&&module.exports)module.exports=PetFamilyPresentation;
})(typeof window==='object'?window:globalThis);
