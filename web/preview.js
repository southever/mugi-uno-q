// Used only by the standalone HTML. There is no simulated success path in native mode.
const frames=MUGI_SAMPLES
const order=['idle','look','sleep','wave','curl','proud','chase','hop','fish','bubble','love','focus','party','privacy','pet','yarn']
const durations={pet:2.4,fish:2.08,yarn:4.65,wave:2.35,curl:4.1,proud:2.6,chase:3,hop:2.5,bubble:3.1,love:3.05,party:5}
const now=()=>performance.now()/1000
function nextStar(last=[]){
  let x,y
  do{
    x=1+Math.floor(Math.random()*11);y=1+Math.floor(Math.random()*6)
  }while((y>4&&Math.abs(x-6)<3)||Math.hypot(x-last[0],y-last[1])<4)
  return [x,y]
}
function starFrame([x,y],age){
  const k=y*13+x,grid=Array(104).fill(0)
  grid[k]=7
  for(const i of [-13,-1,1,13])grid[k+i]=Math.floor(age/.26)%2?2:6
  return (age<.3?'33':'00')+grid.join('')
}
export class Preview {
  constructor(){
    this.pet={vision:false,color:true,brightness:5,bond:0,sessions:0,minutes:0,game:null,best:0,last_score:0,
      pose:'idle',event:0,source:'demo',action:'idle',gesture:null,age:0,focus:0,duration:0,gaze:[.5,.5],history:[]}
    this.start=now()
    this.past=-10
    this.until=0
    this.end=0
    this.gameEnd=0
  }
  move(name,t) {
    const p=this.pet
    p.action=name;p.source='demo'
    p.event++
    p.history.unshift({motion:name,origin:'demo'})
    p.history.length=Math.min(p.history.length,8)
    this.start=t;this.until=t+durations[name]
    if(t-this.past>=8&&name!=='party'){p.bond++;this.past=t}
  }
  command(name,value){
    this.state()
    const t=now(), p=this.pet
    if(name==='color'||name==='brightness')p[name]=value
    else if(name==='game'&&!p.game&&!this.end){
      this.start=t;this.gameEnd=t+30;this.until=0
      p.game={score:0,left:30,target:nextStar(),ticket:++p.event}
    }else if(name==='point'&&p.game){
      const g=p.game
      if(value[0]===g.ticket&&Math.hypot(value[1]-g.target[0],value[2]-g.target[1])<=1.25){
        this.start=t
        p.game={...g,target:nextStar(g.target),ticket:++p.event,score:g.score+1}
      }
    }else if(name==='leave'&&p.game){this.start=t;p.game=null;p.event++}
    else if(p.game)return this.state()
    else if(name==='cancel'){this.start=t;this.end=0;p.event++}
    else if(name==='focus'&&!this.end){
      this.start=t;this.end=t+value;this.until=0;p.duration=value;p.event++
    }else if(!this.end&&durations[name])this.move(name,t)
    return this.state()
  }
  state(){
    const p=this.pet, t=now()
    if(p.game){
      p.game.left=Math.ceil(this.gameEnd-t)
      if(p.game.left<=0){
        p.last_score=p.game.score
        if(p.last_score)p.bond++
        p.best=Math.max(p.best,p.last_score)
        p.game=null;this.move('party',t);p.source='stars'
        p.history[0].origin='stars'
      }
    }
    if(this.end&&t>=this.end){
      this.end=0
      if(p.duration>=60){p.minutes+=Math.floor(p.duration/60);p.sessions++;p.bond+=3}
      this.move('party',t)
    }
    p.age=Math.max(0,t-this.start)
    p.focus=Math.ceil(Math.max(0,this.end-t))
    p.pose=p.game?'stars':p.focus?'focus':t<this.until?p.action:p.age>=45?'sleep':'idle'
    const result=p.pose==='party'&&p.source==='stars'&&p.age>=1.82
    const raw=result?frames[16][Math.min(99,p.last_score)]:
      p.game?starFrame(p.game.target,p.age):frames[order.indexOf(p.pose)][Math.floor(p.age/.13)%64]
    const leds=p.color?[Number(raw[0]),Number(raw[1])]:[0,0]
    let pixels=raw.slice(2).replace(/\d/g,v=>Math.floor((v*p.brightness+5)/7))
    if(p.focus)pixels=pixels.slice(0,91)+Array.from({length:13},(_,i)=>i<13*(1-p.focus/p.duration)?p.brightness:1).join('')
    return {pet:{...p},mcu:{pixels,leds,online:false},vision:{state:'demo'},connected:false}
  }
}
