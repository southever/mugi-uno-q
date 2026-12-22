import {init,GameLoop} from 'kontra'
import {createIcons,createElement,Sun,Sunset,Moon,VolumeX,Volume2,Camera,CameraOff,Settings,Minimize2,Maximize2,X,ChevronRight} from 'lucide'
import {paint,int,clamp} from './pixels.js'
import {Coast} from './coast.js'
import {cat} from './mugi.js'
import {drawIcons} from './symbols.js'
import {drawPanel,bulbs} from './matrix.js'
import {Preview} from './preview.js'
import {Chime} from './audio.js'
import {moves,lines,names,actions} from './motions.js'

const $=id=>document.getElementById(id)
const native=document.body.dataset.mode==='native'
const preview=native?null:new Preview()
const clock=()=>performance.now()/1000
const audio=new Chime()
const timeText=s=>[Math.floor(s/60),s%60].map(v=>String(v).padStart(2,'0')).join(':')
const show=(id,v)=>{$(id).hidden=!v}
const label=(id,str)=>{if($(id).textContent!==str)$(id).textContent=str}
const title=(id,str)=>{$(id).title=str;$(id).setAttribute('aria-label',str)}
const swapIcon=(id,icon)=>$(id).querySelector('svg').replaceWith(createElement(icon,{'aria-hidden':'true'}))
const choice=(id,v)=>$(id).setAttribute('aria-checked',String(v))
const healthy=s=>s.connected&&s.mcu?.online
const onBoard=()=>native&&healthy(data)
let data={connected:false},active=null,busy=false,last=clock(),seen=null,small=false
let showing=false,reading=false,revision=0,epoch=0,toastId,connectedAt=0
let theme='day',preference='auto',coast,p,point=[.5,.5],lastSceneCheck=-120
const {canvas,context}=init('world')
const actor=paint($('actor').getContext('2d'))
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
const panel=$('panel')
const speech=$('speech')

drawIcons()
createIcons({icons:{Sun,VolumeX,Camera,Settings,Minimize2,X,ChevronRight},attrs:{'aria-hidden':'true'}})
for(const [key,what,reaction,pose,icon] of moves) {
  const b=document.createElement('button')
  b.dataset.act=pose
  b.dataset.gesture=key
  b.className='tile'
  b.innerHTML='<span><b>'+what+'</b><small>'+reaction+'</small></span>'
  b.prepend(createElement(icon,{'aria-hidden':'true'}))
  $('moves').append(b)
}

function toast(msg) {
  label('toast',msg);show('toast',true);clearTimeout(toastId)
  toastId=setTimeout(()=>show('toast',false),3100)
}
function resize() {
  const h=Math.max(240,Math.ceil(166*innerHeight/innerWidth))
  canvas.width=int(innerWidth/innerHeight*h)
  canvas.height=h
  p=paint(context)
  coast=new Coast(canvas.width,theme)
}
function setScene(mode) {
  preference=mode
  $('sceneChoice').value=mode
  const hour=new Date().getHours()
  const chosen=mode==='auto'?(hour<6||hour>=20?'night':hour>=17?'dusk':'day'):mode
  if(coast&&chosen===theme)return
  theme=chosen
  document.body.dataset.scene=theme
  swapIcon('scene',{day:Sun,dusk:Sunset,night:Moon}[theme])
  title('scene','切换海岸时光 · '+{day:'晴日',dusk:'黄昏',night:'星夜'}[theme])
  resize()
}
function pin(){
  if(!native||!window.pywebview?.api)return
  if(panel.open)panel.close()
  small=!small
  window.pywebview.api.compact(small).catch(()=>{small=!small;toast('暂时无法调节窗口')})
  swapIcon('compact',small?Maximize2:Minimize2)
  const text=small?'还原窗口':'置顶小窗'
  title('compact',text)
  $('smallChoice').querySelector('span').textContent=text
}
setScene('auto')
addEventListener('resize',resize)
addEventListener('pointermove',e=>{point=[clamp(e.clientX/innerWidth),clamp(e.clientY/innerHeight)]})
const fallback={pose:'idle',gaze:[.5,.5],age:0}
const starPos=([x,y])=>[.1+.8*x/12,innerHeight<470?.29+.39*y/7:.247+.433*y/7]
let shine=null
function gameScene(pet,t,scale){
  const {cursor,target}=pet.game
  const [x,y]=starPos(target)
  const [cx,cy]=cursor||target
  cat(actor,83,181,reduced?1.8:t,{...pet,pose:'look',gaze:[cx/12,cy/7]})
  if(!reduced){
    for(let i=0;i<4;i++){
      const a=t*1.9+i*Math.PI*.5
      const r=scale*(14+Math.sin(4*t+i)*2)
      p.star(x*canvas.width+Math.sin(a)*r,y*canvas.height+Math.cos(a)*r,i%2?'#fffeda':'#ffe85b',1+i%2)
    }
    if(shine&&t-shine.t<.52){
      const f=(t-shine.t)/.52
      for(let i=0;i<12;i++){
        const a=i*Math.PI/6,r=scale*(9+f*(i%2?20:33))
        p.star(shine.x*canvas.width+Math.sin(a)*r,shine.y*canvas.height+Math.cos(a)*r+f*f*11,
          ['#ffdf5e','#ff8876','#fffde0'][i%3],int((1-f)*3))
      }
    }
  }
}
function render(){
  const t=clock()
  if(t-lastSceneCheck>30){lastSceneCheck=t;if(preference==='auto')setScene('auto')}
  let pet=(!native||onBoard())&&data.pet?{...data.pet}:fallback
  if(pet!==fallback){
    pet.age+=clamp(t-last,0,.5)
    if(!native&&pet.pose==='chase')pet.gaze=point
  }
  context.save()
  if(canvas.height!==240)context.scale(1,canvas.height/240)
  coast.paint(p,reduced?3:t)
  context.restore()
  const scale=Math.max(1,canvas.height/240)
  actor.c.clearRect(0,0,166,240)
  if(pet.game)gameScene(pet,t,scale)
  else cat(actor,83,181,reduced?1.8:t,pet)
}

const states={missing:'等待相机',dark:'画面过暗',stalled:'画面停滞',off:'相机已关',live:'相机在线',error:'相机异常',loading:'准备中',demo:'离线预览'}
function statusText(s){
  if(!native)return '离线预览'
  if(!s.connected)return '等待连接'
  if(!healthy(s))return '点阵离线'
  if(s.relay==='disabled'&&s.vision.state==='missing')return '仅控制'
  if(s.vision.state==='live'&&s.vision.gain>=2.8)return '光线偏暗'
  if(s.vision.state==='missing'&&s.relay==='opening')return '开启相机'
  return states[s.vision.state]||'等待相机'
}
function message(s,t){
  if(native&&!s.connected)return t<5?'我在找开发板……':'连接 UNO Q 就能玩啦'
  if(native&&!healthy(s))return '在等点阵回应……'
  const pet=s.pet
  if(pet.pose==='party'&&pet.source==='stars')return pet.last_score?'摘到了 '+pet.last_score+' 颗星星！':'再来一局吧！'
  if(pet.pose==='look'&&pet.hand)return '你的手在这里！'
  if(lines[pet.pose])return lines[pet.pose]
  const prompts=['摸摸我的头吧','一起玩毛线球吗？','有点想吃小鱼……','海风好舒服呀']
  if(native&&s.vision.state==='live')prompts[1]='试试向我挥手'
  return prompts[Math.floor((t-connectedAt)/13)%prompts.length]||prompts[0]
}
function refresh(s){
  const t=clock(),pet=s.pet,mcu=s.mcu
  if(s.connected&&!data.connected)connectedAt=t
  const ok=!native||healthy(s)
  const working=ok&&pet.focus>0
  const game=ok&&pet.game
  const previous=data.pet?.game
  show('game',!!game)
  if(game){
    if(previous&&game.score>previous.score) {
      const [x,y]=starPos(previous.target)
      shine={x,y,t}
    }
    const [x,y]=starPos(game.target)
    show('pawCursor',!!game.cursor)
    if(game.cursor){
      const [a,b]=starPos(game.cursor)
      $('pawCursor').style.left=a*100+'%';$('pawCursor').style.top=b*100+'%'
    }
    $('target').style.left=x*100+'%';$('target').style.top=y*100+'%'
    label('caught',String(game.score))
    label('seconds',timeText(game.left))
    $('seconds').dataset.short=game.left<=5?'yes':'no'
    label('best',String(pet.best||0))
    show('playTip',game.score===0)
    label('playTip',s.vision.state==='live'?'移动手掌碰星星，或直接点它':'点星星，看 30 秒能摘几颗')
  }
  const tag=ok?pet.event:null
  if(seen!==null&&tag!==null&&tag!==seen&&pet.pose!=='idle')audio.play(pet.pose)
  const changed=tag!==seen
  data=s;last=t;seen=tag
  document.body.dataset.online=onBoard()?'yes':'no'
  document.body.dataset.focus=working?'yes':'no'
  document.body.dataset.pose=ok?pet.pose:'offline'
  const state=statusText(s)
  if($('cameraText').textContent!==state){
    label('cameraText',state)
    swapIcon('camera',!native||s.vision?.state==='off'?CameraOff:Camera)
    title('camera',state+' · 相机与隐私')
    $('camera').dataset.tone=state==='相机在线'?'live':['光线偏暗','画面过暗','相机异常','点阵离线'].includes(state)?'alert':''
  }
  if(ok){
    if(pet.store_error&&!document.body.dataset.fault){toast('存档写入遇到问题，请检查设备空间');document.body.dataset.fault='yes'}
    if(!pet.store_error)delete document.body.dataset.fault
  }
  label('bond',ok?String(pet.bond):'–')
  show('timer',working)
  show('speech',!working&&!game)
  if(working){
    $('timeLeft').querySelector('span').textContent=timeText(pet.focus)
    label('countdown',timeText(pet.focus))
  }else if(!game){
    const text=message(s,t)
    if(speech.textContent!==text||changed){
      label('speech',text)
      speech.classList.remove('pop');void speech.offsetWidth;speech.classList.add('pop')
    }
  }
  label('boardLabel',!native?'模拟':ok?'UNO Q':s.connected?'未响应':'未连接')
  drawPanel($('pixels'),ok?mcu.pixels:'')
  bulbs($('led1'),$('led2'),ok?mcu.leds:undefined)
  for(const b of document.querySelectorAll('nav [data-act],#moves [data-act],#cat'))b.disabled=!ok||working||!!game
  for(const b of document.querySelectorAll('#timerPanel [data-act]'))b.disabled=!ok||!!game
  if(active)drawDialog(s)
}
function cameraInfo(s){
  const v=s.vision,valid=native&&s.connected
  const enabled=valid&&s.pet.vision
  $('privacy').disabled=!valid
  choice('privacy',!!enabled)
  label('feedLabel',valid?(v.direct?'板端 USB 相机':'FF-Camera'):statusText(s))
  const hints={
    missing:s.relay==='disabled'?'本次启动已停用电脑相机转发。':s.relay==='opening'?'正在打开外接相机。':'请接入 FF-Camera，并关闭其他占用它的程序。不会打开电脑的内置相机。',
    dark:'画面接近全黑。请检查镜头盖和朝向，让光照到手掌正面。',
    stalled:'暂时收不到新画面，正在重试。',
    off:'已停止采集和识别。麦芽仍然接受触摸和专注计时。',
    loading:'正在开发板上加载模型，第一次可能需要稍等一会儿。',
    error:'画面或识别模块暂时不可用，设备会自动重试。',
    live:v?.gain>=2.8?'光线偏暗，已自动提亮。让手掌朝向光源，识别会更稳。':'把整只手放进画面，在镜头前保持手势约一秒。'
  }
  label('feedHint',!native?'当前是离线预览。打开 Mugi.exe 可以连接开发板和外接相机。':
    !s.connected?'请用 USB 数据线连接 UNO Q。':!healthy(s)?'点阵没有回应。请检查开发板，电脑已暂停相机转发。':hints[v.state]||'')
  const possible=enabled&&healthy(s)&&!v.direct&&s.relay==='open'
  $('viewer').dataset.hand=valid&&s.pet.hand?'yes':'no'
  if(!possible&&showing)stopFeed()
  show('showFeed',!!possible)
  show('privacy',native)
  label('privacyNote',!native?'此页面不会访问相机。':v?.direct?
    '图像由开发板直接采集，不回传给电脑。关闭视觉后会记住这个选择。':
    '图像只通过 USB 送到开发板，不保存、不上传。关闭窗口会停止电脑端采集。')
  let detail=''
  if(valid&&v.state==='live'){
    detail=(s.pet.hand?(names[s.pet.candidate]||'看见手掌'):s.pet.face?'看见正脸':'等待手势')+(v.fps?'  ·  '+v.fps.toFixed(1)+' 帧/秒':'')
    if(s.pet.card)detail='口袋卡 · '+s.pet.card
    else if(showing)detail+=s.pet.hand?'，保持一秒再放下。':'，靠近一点，让整只手放进框里。'
  }
  label('liveInfo',detail)
}
function drawDialog(s) {
  const p=s.pet,ok=!native||healthy(s)
  if(active==='guide'){
    label('guideHint',p?.game?'摘星时只跟随手掌，退出后可以试演手势。':!native?'点击一个手势试演动作。预览页不会访问相机。':
      !ok?'开发板还没有连接，稍后可以点按下方手势。':p.focus?'麦芽在陪你专注，结束计时后再试试。':
      s.vision.state!=='live'?'点击任一手势让麦芽试演。使用手势识别前，请检查相机。':'向镜头做个手势，停一秒再放下。也可以点击试演。')
  }else if(active==='timerPanel'){
    show('startOptions',!p?.focus);show('ongoing',!!p?.focus)
    label('timerHint',!native?'离线计时只在本页生效。关掉页面后会清空记录。':
      !ok?'请先连接开发板。':'选好时长就开始。关掉窗口，麦芽也会继续在板上陪你计时。')
  }else if(active==='cameraPanel'){
    cameraInfo(s)
  }else if(active==='boardPanel'){
    drawPanel($('largePixels'),ok?s.mcu.pixels:'')
    label('deviceTitle',!native?'模拟点阵':!ok?'等待设备':'UNO Q · 已连接')
    label('deviceText',!native?'示例动画取自固件\n当前未连接实机':
      ok?(actions[s.mcu.pose]+'\n'+s.mcu.acknowledgements+' 次回执  ·  '+s.mcu.errors+' 次异常'):
      s.connected?'已连接主板，点阵没有回应。':s.message||'请连接 UNO Q')
    label('boardNote',!native?'本页使用固件绘制的示例帧，不会向开发板发送指令。':
      ok?'这里显示单片机回传的点阵内容。打盹和关闭视觉时，点阵会自动调暗。':'保持 USB 数据线连接，窗口会自动重试。')
    if(ok){
      if(document.activeElement!==$('brightness')){
        $('brightness').value=p.brightness;label('level',String(p.brightness))
      }
      choice('color',p.color)
    }
    $('brightness').disabled=$('color').disabled=!ok
  }else if(active==='album'){
    label('nickname',!ok?'麦芽在等你':p.bond<10?'初次见面，叫我麦芽吧':p.bond<40?'熟悉的玩伴':p.bond<100?'海边好朋友':'形影不离的伙伴')
    label('points',ok?String(p.bond):'—')
    label('totalTime',ok?p.sessions+' 次 · '+p.minutes+' 分钟':'—')
    label('recordStars',ok?(p.best||0)+' 颗':'—')
    label('explain',!native?'离线预览的记录会在关掉页面后清空。':'和麦芽玩会增进感情，8 秒内只记一次。每完成一次正式专注，亲密度再加 3。')
    const log=$('recent'),key=ok?'ok'+p.event:'offline'
    if(log.dataset.key!==key){
      log.dataset.key=key;log.replaceChildren()
      if(!ok||!p.history.length)log.textContent=ok?'点点小猫，打个招呼吧。':'没有连接设备。'
      else for(const entry of p.history.slice(0,5)){
        const row=document.createElement('div')
        const a=document.createElement('span'),b=document.createElement('span')
        a.textContent=actions[entry.motion]
        b.textContent=({demo:'预览',timer:'计时结束',touch:'手动',hand:names[entry.gesture],stars:'摘星结束',card:'口袋卡'})[entry.origin]
        row.append(a,b);log.append(row)
      }
    }
  }
}

function stopFeed(){
  showing=false;epoch++
  show('viewer',false);show('feed',false);show('feedStatus',true)
  $('feed').removeAttribute('src')
  label('showFeed','查看实时画面')
}
async function readFrame(){
  if(!native||reading||!showing||active!=='cameraPanel')return
  const start=epoch
  reading=true
  try {
    const src=await window.pywebview.api.preview()
    if(!showing||epoch!==start)return
    if(src&&src.startsWith('data:image/jpeg;base64,')){
      $('feed').style.filter='brightness('+(data.vision.gain||1)+')'
      $('feed').src=src
      show('feed',true);show('feedStatus',false)
    }else{show('feed',false);$('feed').removeAttribute('src');show('feedStatus',true)}
  }catch{stopFeed()}finally{reading=false}
}
function openDialog(id){
  stopFeed()
  active=id
  const titles={album:'陪伴手记',boardPanel:'设备设置',cameraPanel:'相机与隐私',guide:'手势图鉴',timerPanel:'陪你专注'}
  for(const key in titles)show(key,key===id)
  label('panelTitle',titles[id])
  drawDialog(data)
  if(!panel.open)panel.showModal()
  panel.scrollTop=0
  $('close').focus({preventScroll:true})
}
panel.addEventListener('close',()=>{active=null;stopFeed()})
panel.addEventListener('click',e=>{if(e.target===panel)panel.close()})

async function command(name,value){
  const privacySwitch=name==='vision'
  if(busy)return
  if(native&&(!data.connected||!healthy(data)&&!privacySwitch)){toast('开发板暂时没有回应');return}
  if(privacySwitch&&!value)stopFeed()
  busy=true
  revision++
  try{
    const s=native?await window.pywebview.api.command(name,value??null):preview.command(name,value)
    if(s.error)throw Error(s.error)
    refresh(s)
    if(!['brightness','color','vision'].includes(name)&&panel.open)panel.close()
    if(native&&!healthy(s))toast('点阵没有回应，请检查设备')
    if(name==='brightness')$('brightness').blur()
  }catch(e){
    if(panel.open)panel.close()
    toast(e.message||'设备暂时没有回应')
  }finally{busy=false}
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button')
  if(!b||b.disabled)return
  if(b.dataset.dialog)openDialog(b.dataset.dialog)
  else if(b.dataset.act)command(b.dataset.act,b.dataset.time?Number(b.dataset.time):null)
  else if(b.hasAttribute('data-close'))panel.close()
})
$('privacy').onclick=()=>command('vision',!data.pet.vision)
$('target').onclick=()=>{
  const g=data.pet?.game
  if(g)command('point',[g.ticket,...g.target])
}
$('color').onclick=()=>command('color',!data.pet.color)
$('brightness').oninput=e=>label('level',e.target.value)
$('brightness').onchange=e=>command('brightness',Number(e.target.value))
$('showFeed').onclick=()=>{
  if(showing)stopFeed()
  else {showing=true;show('viewer',true);label('showFeed','收起实时画面');readFrame()}
}
$('sound').onclick=async()=>{
  try {await audio.toggle()}catch{toast('当前设备无法播放音效');return}
  swapIcon('sound',audio.on?Volume2:VolumeX)
  $('sound').setAttribute('aria-pressed',String(audio.on))
  title('sound',audio.on?'关闭音效':'开启音效')
}
$('compact').onclick=$('smallChoice').onclick=pin
$('scene').onclick=()=>setScene({day:'dusk',dusk:'night',night:'day'}[theme])
$('sceneChoice').onchange=e=>setScene(e.target.value)
document.addEventListener('keydown',e=>{
  if(e.repeat||panel.open||e.altKey||e.ctrlKey||e.metaKey)return
  if(data.pet?.game){
    if(e.key==='Escape')command('leave')
    return
  }
  if(e.key>='1'&&e.key<='6'){document.querySelectorAll('nav button')[Number(e.key)-1]?.click()}
  if(e.key==='Escape'&&small)pin()
})

let pending=false
async function poll(){
  if(pending||busy)return
  if(!native){refresh(preview.state());return}
  if(!window.pywebview?.api){return}
  const gen=revision
  pending=true
  try {
    const s=await window.pywebview.api.state()
    if(gen===revision)refresh(s)
  }catch{
    if(gen===revision)refresh({connected:false,message:'连接暂时中断'})
  }finally{pending=false}
}
if(native){
  refresh({connected:false,message:'正在连接麦芽'})
  addEventListener('pywebviewready',poll)
  setInterval(readFrame,130)
}
setInterval(poll,125)
poll()
render()
GameLoop({fps:reduced?10:30,blur:true,clearCanvas:false,render}).start()
