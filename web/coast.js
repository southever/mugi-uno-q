import {seedRand,rand,randInt} from 'kontra'
import {canvas,paint,int,clamp,wave,shade} from './pixels.js'

const themes = {
  day:{
    sky:['#59adcf','#86d5e2','#e2f3d9','#fff6c1'], cloud:['#fffdeb','#fff1d5','#c7e5df'],
    sun:'#fffbc7', hills:['#a3d6cd','#76b8b6','#52989b','#3e807c'],
    sea:['#56b6c1','#64cdd0','#90ded0'],foam:'#e5fff0',rock:['#697b84','#82989a','#bfbaa0'],
    field:['#34756a','#529357','#7fb652','#abc952','#dfe578'], dark:'#21555a',
    leaf:['#1e5755','#237367','#459451','#75b349','#b9d957'], glint:'#fffcc1'
  },
  dusk:{
    sky:['#866aa8','#eb8a91','#ffc18b','#ffdf9c'],cloud:['#ffe9bf','#ffb487','#c58294'],
    sun:'#fff5c7',hills:['#d68d86','#ad7690','#826986','#655a78'],
    sea:['#ae728a','#d47f89','#f7ae85'],foam:'#ffdcc2',rock:['#67516a','#8b7081','#c09783'],
    field:['#514665','#80615b','#ab7c52','#d49c5c','#ffcc69'],dark:'#473655',
    leaf:['#3f334e','#584567','#796061','#b36a55','#f1a357'],glint:'#ffecad'
  },
  night:{
    sky:['#171d4c','#283a74','#5c74ae','#bb9cbc'],cloud:['#696fa6','#515f97','#454e83'],
    sun:'#fff9cc',hills:['#656da0','#4a5f91','#38497c','#313b69'],
    sea:['#344a85','#36578b','#417399'],foam:'#8dccdf',rock:['#293256','#364470','#627491'],
    field:['#1a3457','#225265','#286672','#378473','#68aba0'],dark:'#131f44',
    leaf:['#101f41','#172c56','#17435e','#24686b','#3b927d'],glint:'#fff49f'
  }
}

function wash(p,y,a,b,start,end,w){
  for (let i=start;i<end;i++) p.box(0,y+i,w,1,shade(a,b,(i-start)/(end-start)))
}
function cloud(p,x,y,s,pal) {
  const {local,box,ellipse,c}=p
  local(x,y,()=>{
    c.save()
    c.beginPath()
    c.rect(-60*s,-50,120*s,55)
    c.clip()
    for (const [offset,col] of [[4,pal[2]],[2,pal[1]],[0,pal[0]]]) {
      box(-30*s,-2*s+offset,60*s,3*s,col)
      for(const [cx,r,h] of [[-23,6,4],[-15,8,7],[-6,11,11],[1,10,15],[10,9,10],[19,7,6],[26,5,3]])
        ellipse(cx*s,offset-2*s,r*s,h*s*.68,col)
    }
    c.restore()
    box(-37*s,5,75*s,2*s,pal[2])
    box(-40*s,4,77*s,2*s,pal[1])
    box(-30*s,2,20*s,2,pal[0])
    box(28*s,8,14*s,1,pal[1])
    box(-47*s,6,10*s,1,pal[2])
  })
}
function shrub(p,x,y,r,pal,deep=0){
  const {ellipse,box}=p
  ellipse(x,y,r,r*.69,pal[deep])
  for(let i=-1;i<=1;i++) {
    const off=i===0?-r*.48:-r*.25
    ellipse(x+i*r*.53,y+off,r*.49,r*.47,pal[deep+1])
    ellipse(x-1+i*r*.53,y+off-r*.22,r*.40,r*.26,pal[deep+2])
    box(x-2+i*r*.53,y+off-r*.45,r*.3,1,pal[deep+3])
  }
}
function lighthouse(p,x,y,night,t) {
  const {local,poly,line,box,ellipse,star}=p
  const ink=night?'#2a305e':'#48626c', seam=night?'#4f557d':'#cea58d'
  const ivory=night?'#bab2c9':'#fff2cb',red=night?'#a4536b':'#ca5751'
  const light=night?'#ffca71':'#96daca'
  local(x,y,()=>{
    poly([[-8,0],[-5,-34],[5,-34],[8,0]],ink)
    poly([[-7,0],[-4,-33],[4,-33],[7,0]],ivory)
    poly([[3,-32],[4,-32],[7,0],[3,0]],seam)
    for (const a of [-28,-14]){
      let w=a===-28 ? 5:6
      box(-w,a,2*w+1,6,red);box(w-2,a,3,6,night?'#783f60':'#914249')
    }
    for(let i=-30;i<-3;i+=12) box(-2,i,2,3,ink)
    box(-2,-6,4,6,ink);box(-1,-6,2,1,seam)
    box(-8,-35,17,2,ink)
    box(-5,-43,11,9,ink);box(-4,-42,9,7,ivory)
    box(-3,-41,7,5,light)
    for(let i=-4;i<=4;i+=4)box(i,-41,1,6,ink)
    box(-6,-44,13,2,ink)
    poly([[-6,-44],[0,-49],[6,-44]],red)
    line(0,-49,0,-54,ink)
    box(-1,-52,3,1,ink)
    for(let i=-8;i<=8;i+=4)box(i,-37,1,3,ink)
    box(-8,-38,17,1,ink)
    if(night && wave(t,6)>.5)star(0,-40,'#ffe499',3)
    local(-13,0,()=>{
      box(-10,-10,16,10,ivory)
      box(2,-9,5,9,seam); box(-11,-3,18,3,ink)
      poly([[-13,-10],[-8,-16],[3,-16],[8,-10]],red)
      box(-13,-10,22,2,ink);box(-5,-6,3,3,light);box(1,-6,3,3,ink)
      box(-7,-19,3,4,ink)
    })
  })
}

function backdrop(w,mode) {
  const bg=canvas(w,240),p=paint(bg.getContext('2d'))
  const {box,dot,line,ellipse,poly}=p
  const a=themes[mode], night=mode==='night'
  const sunX=int(w*.29),sunY=night?42:mode==='day'?53:77
  seedRand('mugi-skies')
  wash(p,0,a.sky[0],a.sky[1],0,48,w)
  wash(p,0,a.sky[1],a.sky[2],48,91,w)
  wash(p,0,a.sky[2],a.sky[3],91,115,w)
  if(night)for(let i=0;i<w*.24;i++)dot(randInt(0,w),randInt(0,90),rand()>.7?a.sun:'#9ba3d6')
  for(let r=32;r>13;r-=4)ellipse(sunX,sunY,r,r,night?'#dadbff09':'#fffab70c')
  ellipse(sunX,sunY,13,13,a.sun)
  if(night) {
    ellipse(sunX+4,sunY-6,12,12,a.sky[1])
    ellipse(sunX+3,sunY-7,12,12,a.sky[1])
  }
  for(let [u,y,s] of [[-.04,55,1.8],[.14,65,1.18],[.85,43,1.35],[1.03,44,1.8],
                     [.59,76,.82],[.39,84,.45],[.005,84,.88],[.97,75,1.1]])
    cloud(p,w*u,y,s,a.cloud)
  for (let i=0;i<w/4;i++) {
    const x=randInt(0,w-1),y=randInt(70,100)
    box(x,y,randInt(2,15),1,rand()>.4?'#fff5ca40':'#c4daea38')
  }
  // Separate depth layers, with the channel opening under the cat.
  for(let j=0;j<3;j++) {
    let noise=0
    for(let x=0;x<w;x++) {
      noise=clamp(noise+rand()-.5,-1.5,1.5)
      let y=int(88+j*9 + 9*Math.sin(x/27+j*3)+4*Math.sin(x/8+j)+noise)
      if (j===2) y+=int(15*Math.sin(x/w*Math.PI)**2)
      if(y<113) {
        box(x,y,1,114-y,a.hills[j])
        if(j===1&&rand()>.55)box(x,y-1,1,randInt(1,4),a.hills[1])
        if(j>0&&rand()>.81&&y<109)box(x,y+1,1,2,a.hills[j-1])
      }
    }
  }
  wash(p,0,a.sea[0],a.sea[1],113,136,w)
  wash(p,0,a.sea[1],a.sea[2],136,166,w)
  box(0,113,w,1,a.foam)
  for(let i=0;i<w*1.1;i++) {
    let x=randInt(0,w),y=randInt(114,161)
    box(x,y,randInt(1,13),1,rand()>.44?a.foam+'5a':a.hills[3]+'4d')
  }
  for(let i=0;i<48;i++) {
    let y=randInt(114,158)
    box(sunX+randInt(-16,11),y,randInt(3,14),1,a.sun+'a6')
  }
  return bg
}
function island(p,w,a,night,t) {
  const {local,box,poly,line}=p
  local(w*.79,119,()=>{
    box(-45,0,89,2,a.foam)
    box(-34,2,61,1,a.hills[1])
    poly([[-44,1],[-35,-4],[-21,-8],[-3,-15],[22,-11],[33,-5],[44,1]],a.rock[0])
    for(let x=-35;x<34;x+=5) {
      const h=int(9-Math.abs(x)*.19)+randInt(0,3)
      poly([[x-5,0],[x,-h],[x+5,-h],[x+8,0]],a.rock[1])
      line(x-2,-h+2,x+2,-h+1,a.rock[2],2)
      box(x+1,-3,3,3,a.rock[0])
    }
    poly([[-36,-3],[-20,-12],[5,-15],[31,-8],[37,-4],[0,-9]],a.field[1])
    shrub(p,-21,-9,6,a.leaf)
    shrub(p,17,-11,10,a.leaf)
    shrub(p,24,-7,7,a.leaf)
    lighthouse(p,3,-12,night,t)
    for(let i=-8;i<=8;i+=4)shrub(p,i+6,-10,4,a.leaf,1)
    for(let i=0;i<8;i++)box(randInt(-36,36),randInt(-2,1),3,1,a.hills[3])
  })
}
function field(w,mode) {
  const a=themes[mode]
  const fg=canvas(w,240),p=paint(fg.getContext('2d'))
  const {box,ellipse,line,dot,poly}=p
  const top=x=>int(143+9*Math.sin(x/w*Math.PI)+3*wave(x,134))
  seedRand('coast')
  // Near grass and the sunlit flat clearing.
  for(let x=0;x<w;x++){
    const y=top(x)+randInt(-2,2)
    box(x,y,1,240-y,a.field[3])
    box(x,y,1,randInt(1,4),a.field[4])
  }
  for(let i=0;i<w*3.6;i++) {
    let x=randInt(0,w),y=randInt(148,239)
    if(y<top(x))continue
    const mid=clamp(1-Math.abs(x-w/2)/(w*.47))
    const size=randInt(1,12)
    if(y<190 && rand()<mid*.78){
      box(x,y,size,randInt(1,2),a.field[4]+'a0')
    }else{
      box(x,y,size,randInt(1,4),rand()>.3?a.field[2]:a.field[1]+'ad')
    }
  }
  for(let i=0;i<60;i++) {
    const x=randInt(0,w)
    if(Math.abs(x-w*.5)<w*.19)continue
    shrub(p,x,top(x)+randInt(2,10),randInt(4,13),a.leaf,randInt(0,1))
  }
  for(let i=0;i<w*1.9;i++) {
    const x=randInt(0,w),y=randInt(152,234)
    const edge=1-2*Math.abs(x-w/2)/w
    if(y<top(x)+6||rand()<edge*.68)continue
    const col=rand()>.4?a.field[1]:a.field[2]
    line(x,y,x-2,y-3,col)
    line(x,y,x+2,y-2,col)
    line(x,y,x+1,y-4,a.field[4])
  }
  for(let side of [0,1]){
    p.local(side?w-1:0,0,()=>{
      for(let i=0;i<12;i++) {
        const x=randInt(-7,24), y=randInt(132,174)
        shrub(p,x,y,randInt(7,18),a.leaf,randInt(0,1))
      }
      for(let x=-2;x<w*.29;x+=8)shrub(p,x,191+int(8*wave(x,86)),randInt(9,17),a.leaf,1)
      for(let x=0;x<w*.34;x+=5) {
        const y=193+int(x*.28+wave(x,70)*6)
        box(x,y,6,240-y,a.leaf[1])
      }
    },!!side)
  }
  for(let x=-8;x<w+18;x+=9) {
    const y=int(204+6*wave(x,140)+12*wave(x+20,260))
    shrub(p,x,y,randInt(8,20),a.leaf,0)
    box(x-9,y+2,18,48,a.leaf[0])
  }
  for(let i=0;i<w*.58;i++) {
    const x=randInt(0,w), h=randInt(6,25), y=randInt(213,248), k=randInt(3,8)
    const dark=rand()>.45
    poly([[x-k,y-h],[x+3,y-6],[x+1,y+3],[x-4,y-6]],dark?a.leaf[0]:a.leaf[1])
    poly([[x+k,y-h-3],[x+k-2,y-6],[x,y],[x-1,y-8]],dark?a.leaf[1]:a.leaf[2])
    line(x+1,y-9,x+k-1,y-h,a.leaf[3])
  }
  // Wild daises have shadows and stems. Leave the character's silhouette clear.
  for(let i=0;i<w*.48;i++) {
    const x=randInt(0,w),y=randInt(154,240)
    if(Math.abs(x-w*.5)<50 && y<190)continue
    const s=y>190 ? 2:1, col=randInt(0,3)
    const petal=mode==='night'?['#7991bd','#d287a5','#fff0af','#a68cc8'][col]:
      ['#fffdec','#ff9c72','#ffde67','#fff5cf'][col]
    box(x,y,s,4*s,a.leaf[1]);line(x-2*s,y+2*s,x,y+3*s,a.leaf[1],s)
    dot(x-2*s,y+2*s,a.field[4])
    for(let [dx,dy] of [[0,-1],[0,1],[-1,0],[1,0]])box(x+dx*s,y+dy*s,s,s,petal)
    box(x,y,s,s,col%2?'#f17d48':'#faaa32')
  }
  return fg
}

export class Coast {
  constructor(w,mode) {
    this.mode=mode
    this.w=w
    this.bg=backdrop(w,mode)
    this.grass=field(w,mode)
    this.colors=themes[mode]
  }
  paint(p,t) {
    const {w,bg,grass,colors:a}=this,night=this.mode==='night'
    const {c,local,box,star,dot,poly,line}=p
    c.drawImage(bg,0,0)
    seedRand('rocks')
    island(p,w,a,night,t)
    // A fishing dinghy crossing the bay and its broken reflection.
    let boat=(w*.169+t*1.42)%(w+52)-5
    local(boat,129+wave(t,3.4),()=>{
      box(-10,0,21,1,a.dark)
      box(-8,1,16,1,night?'#685783':'#bc6741')
      box(-6,2,13,1,a.dark)
      box(-9,4,8,1,a.foam);box(-2,6,7,1,a.foam)
      box(0,-19,1,19,a.dark)
      if(night) {
        box(-4,-4,9,4,a.rock[0])
        star(1,-8,a.sun)
      } else {
        poly([[-9,-2],[-1,-18],[-1,-2]],'#fff7da')
        poly([[2,-15],[2,-2],[8,-2]],'#fffdf1')
        poly([[1,-20],[6,-19],[1,-17]],'#e86141')
      }
    })
    for(let i=0;i<30;i++){
      const x=randInt(2,w-2),y=randInt(116,151)
      const f=wave(t+i*.37,3.5)
      if(f>0)box(x+f*3,y,1+4*f,1,a.foam)
      if(f>.88 && i%3===0)star(x+4,y,a.glint)
    }
    if(!night) {
      for (let i=0;i<4;i++) {
        let x=(w*.37+8*t+i*11)%(w+80)-40
        let y=39+Math.abs(2-i)*5+3*wave(t*.4+i*.13,4)
        local(x,y,()=>{
          const g=i===0?1:2
          const flap=wave(t+i,1.2)>-.3
          line(-g-1,flap?-g:0,0,0,a.hills[3])
          line(0,0,g+1,flap?-g:g-1,a.hills[3])
        })
      }
    } else {
      for(let i=0;i<24;i++) {
        const x=randInt(0,w),y=randInt(4,76)
        if(wave(t+i*.7,4)>.45)star(x,y,a.sun,1+Number(i%4===0))
      }
    }
    c.drawImage(grass,0,0)
    for(let i=0;i<(night?34:10);i++) {
      const x=randInt(0,w)+wave(t+i,7)*6, y=randInt(141,218)+wave(t+i,5)*6
      if(wave(t+.8*i,3)>.3) {
        if(night)p.ellipse(x,y,4,4,'#e8ff5321')
        dot(x,y,a.glint)
        if(night||i%4===0)star(x,y,a.glint,1)
      }
    }
    for(let i=0;i<3;i++){
      let x=int(w*(i===1?.71:.19)+12*wave(t+i*1.1,9)+8*i)
      let y=int(148+i*8+7*wave(t+i*.35,5)+wave(t,1.7))
      const flap=wave(t+i,.37)>0
      const wings=night?'#98cfee':i%2?'#ffe385':'#fffbe7'
      box(x-1,y-2,flap?1:2,2,wings)
      box(x+1,y-1,flap?1:2,2,wings)
      dot(x,y,a.dark)
    }
  }
}
