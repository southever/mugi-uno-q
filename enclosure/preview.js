import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {STLLoader} from 'three/addons/loaders/STLLoader.js'
const $=id=>document.getElementById(id)
const data=STAND_DATA
const canvas=document.querySelector('canvas')
let renderer
try{renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'low-power'})}
catch{ $('oops').hidden=false }
if(renderer)setup()
function setup(){
  const scene=new T.Scene(),camera=new T.OrthographicCamera(-120,120,100,-100,.1,1600)
  const controls=new OrbitControls(camera,canvas)
  controls.enableDamping=true
  controls.enablePan=false
  controls.minZoom=.5;controls.maxZoom=6
  controls.target.set(0,64,0)
  const home=new T.Vector3(-31,155,460)
  camera.position.copy(home)
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  scene.add(new T.HemisphereLight(0xfff6e7,0xc4d3d6,1.62))
  const key=new T.DirectionalLight(0xfff5e2,2.18)
  key.position.set(-145,280,184)
  key.target.position.set(0,55,0)
  key.castShadow=true
  key.shadow.mapSize.set(1536,1536)
  Object.assign(key.shadow.camera,{left:-200,right:200,top:170,bottom:-170,near:20,far:650})
  key.shadow.camera.updateProjectionMatrix()
  key.shadow.normalBias=.25
  key.shadow.bias=-.0003
  key.shadow.radius=3
  scene.add(key,key.target)
  const rim=new T.DirectionalLight(0xe4fffb,1.7)
  rim.position.set(220,90,-160);scene.add(rim)
  const ground=new T.Mesh(new T.PlaneGeometry(1200,1200),new T.ShadowMaterial({color:0x77583e,opacity:.18}))
  ground.rotation.x=-Math.PI/2;ground.position.y=-.03;ground.receiveShadow=true;scene.add(ground)
  const stl=new STLLoader()
  function part(parent,geom,mat,x=0,y=0,z=0,cast=true) {
    const obj=new T.Mesh(geom,mat)
    obj.castShadow=cast;obj.receiveShadow=true
    obj.position.set(x,y,z);parent.add(obj)
    return obj
  }
  function raw(s){
    const buf=Uint8Array.from(atob(s),t=>t.charCodeAt(0))
    return stl.parse(buf.buffer)
  }
  const plastic=(color,roughness=.76,metalness=.02)=>new T.MeshStandardMaterial({color,roughness,metalness})
  const box=(parent,w,h,d,mat,...at)=>part(parent,new T.BoxGeometry(w,h,d),mat,...at)
  const disk=(parent,upper,lower,h,n,m,x,y,z)=>{
    const tube=part(parent,new T.CylinderGeometry(upper,lower,h,n),m,x,y,z)
    tube.rotation.x=Math.PI/2;return tube
  }
  const dark=plastic('#142936'),silver=plastic('#b6bdbb',.43,.58),steel=plastic('#493d3f',.49,.38)
  const black=plastic('#202529'),green=plastic('#17796e')
  const base=part(scene,raw(data.foot),green);base.rotation.x=-Math.PI/2
  const panel=new T.Group();scene.add(panel)
  panel.rotation.x=-data.tilt*Math.PI/180
  const face=part(panel,raw(data.face),plastic('#ffa74b'))
  face.rotation.y=Math.PI
  const png=new Image()
  const sheet=document.createElement('canvas')
  sheet.width=sheet.height=1536
  const stickerTexture=new T.CanvasTexture(sheet)
  stickerTexture.colorSpace=T.SRGBColorSpace
  stickerTexture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy())
  const sticker=part(panel,new T.PlaneGeometry(116,116),new T.MeshBasicMaterial({map:stickerTexture,transparent:true,alphaTest:.36}),0,58,.045,false)
  png.onload=()=>{
    sheet.getContext('2d').drawImage(png,0,0,sheet.width,sheet.height)
    stickerTexture.needsUpdate=true;dirty=true
    document.body.dataset.skin='ready'
  }
  png.src='data:image/svg+xml;base64,'+data.ink
  const screws=new T.Group(),pcb=new T.Group(),nuts=new T.Group()
  panel.add(pcb,nuts,screws)
  part(pcb,raw(data.chip),plastic('#126490'))
  const lamps=[], indicators=[]
  for(let i=1;i<data.parts.length;i++){
    const [a,b,c,d,e,f]=data.parts[i], x=(a+d)/2,y=(b+e)/2,z=(c+f)/2
    if(i>=10&&i<=113){
      const index=Math.round((19.474-y)/2)*13+Math.round((x-32.26)/2.1)
      const v=box(pcb,1.25,1.25,.75,new T.MeshBasicMaterial({color:'#2f577b'}),x,y,z,false)
      v.rotation.z=Math.PI/4;lamps[index]=v
    }else if(i>=116&&i<=119){
      const led=box(pcb,1.03,1.03,.5,new T.MeshBasicMaterial({color:'#415a51'}),x,y,z,false)
      if(i===117||i===119)indicators.push(led)
    }else{
      const mat=[124,122,123].includes(i)?silver:[3,4,114,115,125,126].includes(i)?black:dark
      box(pcb,d-a,e-b,f-c,mat,x,y,z)
      if(i===124)box(pcb,.1,7,1.7,black,a-.03,y,z)
      if(i===125||i===126){
        const n=i===125?18:14
        for(let j=0;j<n;j++)box(pcb,1.25,1.25,.10,steel,a+1.27+2.54*j,y,f+.02,false)
      }
    }
  }
  for(const [x,y] of data.holes){
    disk(screws,2.05,2.22,1.4,24,silver,x,y,.82)
    disk(screws,.92,.92,20,20,silver,x,y,-9.95)
    for(let j=0;j<2;j++){
      const slot=box(screws,2.9,.48,.06,steel,x,y,1.54,false)
      slot.rotation.z=.4+Math.PI/2*j
    }
    disk(nuts,2.33,2.33,1.6,6,silver,x,y,-17.56)
    disk(nuts,2.35,2.35,.4,24,silver,x,y,-16.46)
  }
  // Contact shadow stays on the desk and never appears as an opaque plane from below.
  const buf=document.createElement('canvas')
  buf.width=buf.height=128
  const ctx=buf.getContext('2d'),grad=ctx.createRadialGradient(64,64,6,64,64,63)
  grad.addColorStop(0,'rgba(42,25,17,.42)');grad.addColorStop(.58,'rgba(58,32,20,.20)');grad.addColorStop(1,'rgba(75,52,32,0)')
  ctx.fillStyle=grad;ctx.fillRect(0,0,128,128)
  const patch=part(scene,new T.PlaneGeometry(184,112),new T.MeshBasicMaterial({map:new T.CanvasTexture(buf),transparent:true,depthWrite:false}),0,.02,0,false)
  patch.rotation.x=-Math.PI/2
  let split=false,light=true,phase=0,last=-1,dirty=true,clock=0
  const label={idle:'待机',wave:'张掌挥爪',curl:'握拳打盹',proud:'点赞眨眼',chase:'指尖追星',
    hop:'比 V 跳跃',fish:'三指喂鱼',bubble:'OK 泡泡',love:'单手比心'}
  const playlist=Object.keys(label)
  let position=0,started=0
  for(const name of playlist)$('sample').add(new Option(label[name],name))
  $('sample').onchange=()=>{
    position=Math.max(0,playlist.indexOf($('sample').value))
    started=clock;last=-1;dirty=true
    light=true;change('light',true)
  }
  function frame(t){
    const dt=Math.min(.06,(t-clock)/1000)
    clock=t
    const next=split?1:0
    if(next!==phase){
      phase+=(next-phase)*(1-Math.exp(-dt*7.5))
      if(Math.abs(next-phase)<.001)phase=next
      dirty=true
    }
    panel.position.set(0,data.anchor[2]+phase*22,-data.anchor[1]+phase*23)
    pcb.position.set(...data.offset);pcb.position.z-=60*phase
    screws.position.z=phase*31
    nuts.position.z=-phase*81
    controls.target.y=64+phase*13
    if(!started)started=t
    let name=playlist[position],frames=data.samples[name]
    if(t-started>frames.at(-1)[0]+145){
      if($('sample').value==='auto')position=(position+1)%playlist.length
      name=playlist[position];frames=data.samples[name]
      started=t;last=-1
    }
    const tick=frames.findLastIndex(([ms])=>ms<=t-started)
    if(last!==tick||dirty){
      last=tick
      $('played').textContent=light?'UNO Q 实机点阵回放 · '+label[name]:'UNO Q · 点阵关闭'
      const seq=frames[tick][2]
      document.body.dataset.frame=String(frames[tick][1])
      document.body.dataset.pose=name
      indicators.forEach((led,i)=>led.material.color.set(light?
        ['#455666','#ff4745','#64ff83','#ffbe4a','#369eff','#ff5ea1','#60ffd4'][Number(seq[i])]:'#bcc2cb'))
      for(let i=0;i<104;i++)lamps[i].material.color.set(light?
        ['#173856','#2266ae','#428bf7','#77aeff','#a1d8ff','#adf1ff','#ccfcff','#f8ffff'][Number(seq[i+2])]:'#b5c0be')
      dirty=true
    }
    if(controls.update()||dirty){renderer.render(scene,camera);dirty=false}
    requestAnimationFrame(frame)
  }
  function resize(){
    renderer.setSize(innerWidth,innerHeight,false)
    const aspect=innerWidth/innerHeight
    const top=Math.max(innerWidth<=745?126:96,(split?120:82)/aspect)
    Object.assign(camera,{left:-top*aspect,right:top*aspect,top,bottom:-top})
    camera.updateProjectionMatrix();dirty=true
  }
  function look(x,y,z,zoom=1){
    camera.position.set(x,y,z);camera.zoom=zoom;camera.updateProjectionMatrix()
    controls.update();dirty=true
  }
  function change(id,flag){$(id).setAttribute('aria-pressed',String(flag));dirty=true}
  $('split').onclick=()=>{
    split=!split;change('split',split)
    look(...(split?[330,220,300,.75]:home.toArray()))
    $('hint').textContent=split?'从前往后依次装入螺钉、面板、主板、垫片与螺母。':'拖动旋转，滚轮缩放。主板器件和发光颜色为示意。'
    resize()
  }
  $('front').onclick=()=>look(0,64+Math.tan(data.tilt*Math.PI/180)*440,440,split?.8:1)
  $('side').onclick=()=>look(-440,130,50,split?.8:1)
  $('back').onclick=()=>look(35,113,-450,split?.8:1)
  $('home').onclick=()=>{if(split)$('split').click();look(...home.toArray())}
  $('light').onclick=()=>{light=!light;change('light',light)}
  $('skin').onclick=()=>{sticker.visible=!sticker.visible;change('skin',sticker.visible)}
  addEventListener('resize',resize)
  resize();requestAnimationFrame(frame)
}
