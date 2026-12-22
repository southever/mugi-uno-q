import {int,wave,clamp} from './pixels.js'
import {sprite} from './symbols.js'

const ink='#49303b', shade='#c26639', fur='#ffb14d', mid='#f08a3c', sun='#ffd577',
      stripe='#d97432', rosy='#ff9181', cream='#fff4d7', light='#fffdeb', blush='#ffc39c',
      sand='#edbb8c', green='#22898b', mint='#60dfb5'

function sprout(p,t,slow) {
  const {line,poly,local,box}=p
  const sway=int(wave(t,slow?5.4:3.5)*1.65)
  local(0,-18,()=>{
    line(-1,3,sway,-4,ink,3)
    line(0,3,sway+1,-4,'#77b637')
    local(sway,-4,()=>{
      poly([[0,3],[-6,3],[-11,0],[-13,-6],[-7,-6],[-2,-4],[1,0]],ink)
      poly([[-1,1],[-6,1],[-10,-1],[-11,-5],[-7,-5],[-2,-2]],'#76bb39')
      line(-10,-4,-6,-3,'#c5ea68',2)
      poly([[0,2],[0,-3],[3,-7],[9,-9],[13,-9],[13,-4],[10,0],[6,2]],ink)
      poly([[2,0],[2,-3],[5,-6],[11,-7],[11,-4],[8,-1],[5,1]],'#81c73e')
      line(5,-5,9,-6,'#dcf67b',2)
      line(3,0,8,-3,'#4d9d40')
      box(1,1,3,1,'#6fb443')
    })
  })
}
function ear(p,flip,tilt) {
  const {poly,local,box,line}=p
  local(0,tilt,()=>{
    poly([[8,-14],[20,-26],[24,-27],[26,-25],[28,-14],[27,-3],[20,0]],ink)
    poly([[11,-14],[21,-24],[24,-25],[26,-14],[25,-4],[20,-3]],fur)
    line(15,-17,21,-23,sun,2)
    poly([[14,-12],[22,-21],[24,-20],[24,-7]],'#c76150')
    poly([[15,-11],[22,-19],[23,-18],[23,-7]],rosy)
    box(22,-17,1,5,'#ffc1a8')
    box(24,-8,2,3,cream)
  },flip)
}
function eye(p,side,mode,gx,gy) {
  const {box,line,ellipse,art,local,star}=p
  local(11*side,2,()=>{
    if(mode==='closed'||mode==='wink'&&side===1) {
      line(-5,-1,-3,1,ink,2);box(-2,1,6,2,ink);line(3,1,5,-1,ink,2)
    } else if(mode==='happy'){
      line(-5,2,-2,-1,ink,2);box(-2,-1,5,2,ink);line(2,-1,5,2,ink,2)
    } else if(mode==='squeeze'){
      line(-4*side,-1,3*side,-4,ink,2);line(-4*side,-1,3*side,2,ink,2)
    } else if(mode==='love') {
      sprite(p,'heart',-7,-6,2)
    } else {
      local(gx,gy,()=>{
        ellipse(0,-1,4,6,ink)
        box(-4,-4,8,7,ink)
        box(-3,-5,7,9,'#372539')
        box(-2,2,5,2,'#83413d')
        box(-1,3,4,1,'#d07b41')
        if(mode==='star')star(0,-1,'#ffe876',4)
        else {
          box(-2,-4,3,3,'#ffffff');box(-3,-3,3,2,'#ffffff')
          box(2,0,1,2,'#ffedca')
          box(1,2,2,1,'#ffe798')
        }
      })
    }
  })
}
function head(p,t,style,gx,gy,nap,chew) {
  const {ellipse,box,line,poly,local,art}=p
  const tilt=nap?3:0
  // The ear tips twitch at different moments from the blink cycle.
  ear(p,false,tilt+(t%6.7<.18 ? 2:0))
  ear(p,true,tilt+(t%8.2>7.9 ? 2:0))
  ellipse(0,0,29,21,ink)
  ellipse(0,5,31,17,ink)
  ellipse(0,0,27,19,fur)
  ellipse(0,5,29,15,mid)
  ellipse(0,1,28,18,fur)
  box(-26,-10,53,16,fur)
  ellipse(-7,-12,14,5,sun)
  ellipse(-6,-9,18,6,fur)
  for(const side of [-1,1]) {
    local(0,0,()=>{
      poly([[22,-10],[26,-9],[26,-5],[18,-6]],stripe)
      poly([[23,-2],[28,-3],[28,2],[21,1]],stripe)
      poly([[6,-18],[10,-17],[8,-11],[6,-10]],stripe)
      box(18,-11,2,2,sun)
    },side===1)
  }
  poly([[-3,-19],[3,-19],[2,-12],[0,-9],[-2,-12]],mid)
  line(-2,-19,2,-19,sun)
  // Cream blaze and muzzle are laid under the eyes.
  ellipse(0,10,25,10,sand)
  ellipse(0,9,26,10,cream)
  ellipse(-16,8,12,8,cream);ellipse(16,8,12,8,cream)
  poly([[-12,4],[-6,1],[-2,-5],[2,-5],[6,1],[13,5]],cream)
  box(-10,17,21,2,light)
  for(const side of [-1,1]) {
    local(0,0,()=>{
      ellipse(20,7,5,2,blush)
      box(17,6,7,2,rosy);box(18,5,5,1,rosy)
      line(18,7,19,6,'#ffd1ae')
      line(21,7,22,6,'#ffd1ae')
      line(26,7,33,6,ink);line(26,10,32,12,ink)
      box(10,-8,4,1,shade)
    },side===1)
  }
  eye(p,-1,style,gx,gy)
  eye(p,1,style,gx,gy)
  local(gx*.55,gy*.55,()=>{
    if(chew||style==='happy'||style==='love'||style==='star') {
      ellipse(0,10,3,3,ink);box(-2,9,5,3,'#a34b46');box(-1,11,3,2,rosy)
    }
    art(-5,5,'....kkk..../.....k...../.....k...../k...kkk...k/.kkk...kkk.',{k:ink})
    box(-1,5,3,1,'#9e4846')
  })
  sprout(p,t,nap)
}
function paw(p,x,y,pads=false) {
  const {local,ellipse,line,box}=p
  local(x,y,()=>{
    ellipse(0,0,7,6,ink)
    ellipse(0,0,5,5,sand);ellipse(0,-1,5,4,cream)
    if(pads) {
      ellipse(0,1,3,2,rosy)
      for(let j=-1;j<=1;j++)ellipse(j*3,-3+Math.abs(j),1,1,rosy)
    }else {
      line(-2,2,-2,4,'#d99572')
      line(2,2,2,4,'#d99572')
    }
  })
}

function tail(p,t,low) {
  const {ellipse}=p
  const w=wave(t,low?5:2.75)
  let q=[]
  for(let i=0;i<20;i++){
    const f=i/19
    const x=13+(low?18:24)*Math.sin(f*1.94)+f*f*3*w
    const y=-6+2*wave(f,1.45)-f*f*(low?3:17+5*w)
    q.push([x,y])
  }
  for(let [x,y] of q)ellipse(x,y,6,6,ink)
  q.forEach(([x,y],i)=>{
    const col=i>16?cream:(i===15||i===14||i===10||i===9)?shade:mid
    ellipse(x,y,4,4,col)
    if(col===mid)ellipse(x-1,y-1,3,3,fur)
  })
}
function body(p,t,nap,leap) {
  const {ellipse,box,poly,line}=p
  tail(p,t,nap)
  ellipse(0,-16,22,18,ink);ellipse(0,-17,20,17,mid)
  ellipse(-2,-17,16,15,fur)
  ellipse(0,-11,13,11,sand);ellipse(0,-12,13,11,cream)
  for(let side of [-1,1])paw(p,16*side,leap?-8:-4)
  // Mint kerchief, brass collar bell.
  poly([[-10,-20],[0,-26],[18,-17],[3,-7]],ink)
  poly([[-8,-20],[16,-17],[3,-9]],green)
  poly([[-6,-21],[11,-19],[2,-12]],mint)
  box(-16,-23,33,6,ink)
  box(-15,-22,31,4,green)
  box(-14,-22,29,2,mint)
  ellipse(0,-15,5,5,ink);ellipse(0,-15,4,4,'#e8922f')
  ellipse(-1,-16,3,3,'#ffd854')
  box(-2,-18,3,2,light);box(-3,-14,7,1,'#8b4d31');box(-1,-15,2,3,'#8b4d31')
}

function book(p,t,progress) {
  const {box,line,poly,local}=p
  for(let side of [-1,1])local(0,0,()=>{
    poly([[0,-1],[0,-15],[7,-18],[22,-17],[21,-3],[6,-3]],ink)
    poly([[1,-2],[1,-13],[7,-16],[20,-16],[20,-4],[6,-4]],green)
    poly([[1,-4],[1,-14],[7,-16],[18,-16],[18,-6],[7,-6]],cream)
    line(3,-12,6,-13,sand);box(6,-13,10,1,sand)
    box(6,-10,8,1,sand);box(4,-9,2,1,sand)
  },side>0)
  const turn=t%4
  if(turn<.66) {
    const w=16*Math.cos(turn/.66*Math.PI)
    poly([[0,-4],[0,-14],[w,-20],[w,-9]],light)
  }
  box(8,-8,3,6,'#e35e53')
  box(-17,1,35,3,ink);box(-16,2,33*progress,1,'#ffdb55')
}

export function cat(p,x,y,t,state,scale=1) {
  const {box,line,dot,local,ellipse,art,star}=p
  const {pose,gaze,age}=state
  const nap=['sleep','curl','privacy'].includes(pose)
  const read=pose==='focus',hop=pose==='hop'||pose==='party'
  const blink=t%5.4<.145||t%8.9>8.77
  const calm=pose==='idle'||pose==='look'
  const beat=Math.max(0,wave(age,.8))
  const jump=hop?int(beat*(pose==='party'?12:16)):0
  const bob=nap?int(wave(t,4)):int(wave(t,2.75))+(pose==='pet'?int(1.5*wave(t,1)):0)
  const lift=pose==='fish'&&age<1.65
  const look=pose==='look'||pose==='chase'
  const dx=look?int(6*(gaze[0]-.5)):calm?int(1.4*wave(t,8.2)):0
  const dy=look?int(3*(gaze[1]-.5)):read?2:0
  const sly=pose==='wave'||pose==='bubble'
  let style=nap||blink?'closed':pose==='love'?'love':pose==='proud'?'star':
    ['party','pet','hop'].includes(pose)?'happy':lift?'squeeze':sly?'wink':'normal'
  if(pose==='fish'&&!lift)style='happy'
  const yy=y-jump
  local(x,y,()=>{
    ellipse(1,0,34-jump/2,5,'#2554444f')
    ellipse(1,0,24-jump/2,3,'#18423f60')
  },false,scale)
  local(x,yy,()=>{
    if(!nap)body(p,t,false,jump>2)
    else {
      tail(p,t,true);ellipse(7,-10,24,11,ink);ellipse(7,-10,22,9,fur)
      paw(p,15,-3);paw(p,2,-3)
    }
    const headY=(nap?-26:-42)+bob+dy+(pose==='pet'?2:0)
    local(dx+(nap?-5:0),headY,()=>head(p,t,style,int(dx*.65),int(dy*.62),nap,lift&&beat>.2))
    if(!nap){
      if(pose==='wave'||pose==='proud') {
        const up=int(4*wave(age,.55))
        line(16,-10,26,-20+up,ink,8)
        line(17,-9,26,-19+up,fur,6)
        paw(p,30+int(2*wave(age,.45)),-19+up,true)
        if(up<2)star(39,-23+up,'#fff5a3',2)
      } else if(pose==='yarn'){
        sprite(p,'yarn',-38+27*wave(age,2),-16-Math.abs(wave(age,.62))*7,1)
        paw(p,-16+8*wave(age,2),-11)
      } else if(pose==='fish'&&lift){
        sprite(p,'fish',-14,-27+beat*2,2)
        paw(p,-16,-13);paw(p,16,-13)
      } else if(read) {
        book(p,t,1-state.focus/state.duration)
        paw(p,20,-7);paw(p,-20,-7)
      } else {
        paw(p,-9,hop?-12:-4);paw(p,9,hop?-12:-4)
      }
    }
    if(pose==='pet'||pose==='love'){
      for(let i=0;i<4;i++){
        const f=(age*.76+i*.25)%1
        const side=i%2?1:-1
        sprite(p,'heart',side*(29+wave(f)*3)-4,-42-f*46,i%3===0?2:1)
      }
    }
    if(pose==='chase'){
      const a=clamp(dx*14,-42,42),b=-76+dy*6+wave(t,1.6)*4
      star(a,b,'#d35c2a',6);star(a,b,'#ffe94e',5);star(a,b,'#fff9d8',2)
      star(a-6,b+6,'#ffe151',2)
    }
    if(pose==='bubble'){
      for(let i=0;i<6;i++) {
        const f=(age*.53+i/6)%1, r=int(2+f*6)
        const a=28+f*18+wave(f,1)*5,b=-25-66*f
        ellipse(a,b,r,r,'#fffce7b0')
        ellipse(a,b,r-1,r-1,'#62cedca0')
        box(a-2,b-r+2,3,1,'white')
      }
    }
    if(nap) {
      for(let i=0;i<2;i++){
        const f=(t*.4+i*.5)%1
        art(28+f*9,-43-f*22,'####/...#/..#./.#../####',{ '#':ink },i+1)
      }
    }
    if(pose==='party'){
      for(let i=0;i<42;i++){
        const f=(age*.5+i*.173)%1
        const a=wave(i,13)*(34+f*24), b=-122+f*115
        box(a,b,2,3,['#ffdf5e','#ff6870','#fbffe2','#37c3c4'][i%4])
      }
    }
  },false,scale)
}
