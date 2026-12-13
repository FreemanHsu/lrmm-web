const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const node=()=>({textContent:'',children:[],append(...rows){this.children.push(...rows)},replaceChildren(...rows){this.children=rows}});
const detail=node(),context={window:{},document:{getElementById:()=>detail,createElement:node}};
vm.createContext(context);vm.runInContext(fs.readFileSync(__dirname+'/../../web/gameplay-ui.js','utf8'),context);
const ui=Object.create(context.window.GameplayUI.prototype);
Object.assign(ui,{selectedPet:'1:0',petIconNodes:[],name:()=>'<原名>',world:{pets:{'1:0':{
 resource:208,name:'<script>原宠物名</script>',level:17,hp:3,max_hp:4,
 experience:'9007199254741003',base_experience:'9007199254740995',next_experience:'18446744073709551615'}}}});
ui.petDetail();assert.match(detail.children[0].textContent,/Lv\.17/);
assert.equal(detail.children[1].textContent,'累计经验：9007199254741003 · 本级基线：9007199254740995 · 下级阈值：18446744073709551615');
assert.match(detail.children[0].textContent,/<script>原宠物名<\/script>/);
delete ui.world.pets['1:0'].experience;ui.petDetail();assert.match(detail.children[1].textContent,/累计经验：待同步/);
context.GAME_CATALOG={items:{3306:{name:'精确护镜(1阶)'},3709:{name:'祝福银星徽章'}}};
const pet=ui.world.pets['1:0'];
pet.equipment_items=[3306,0,0];pet.equipment_durations=[53617,0,0];ui.petDetail();
assert.equal(detail.children[2].textContent,'装备槽 0 · 精确护镜(1阶) · 时长记录 53617');
pet.equipment_items=[0,3709,0];pet.equipment_durations=[0,36000,0];ui.petDetail();
assert.equal(detail.children[2].textContent,'装备槽 1 · 祝福银星徽章 · 时长记录 36000');
pet.equipment_durations[1]=false;ui.petDetail();assert.match(detail.children[2].textContent,/时长记录 待同步/);
pet.equipment_items=[0,0,0];pet.equipment_durations=[0,0,0];ui.petDetail();assert.equal(detail.children.length,2);
ui.world.pets={};ui.petDetail();assert.equal(detail.textContent,'点击口袋中的核心查看。');
console.log('Pet growth UI: exact u64 strings, current level, literal name, unknown and cleared state passed');
