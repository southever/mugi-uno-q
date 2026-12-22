// Used only by the standalone HTML. There is no simulated success path in native mode.
const frames=MUGI_SAMPLES
const order=['idle','look','sleep','wave','curl','proud','chase','hop','fish','bubble','love','focus','party','privacy','pet','yarn']
const durations={pet:2.4,fish:2.08,yarn:4.65,wave:2.35,curl:4.1,proud:2.6,chase:3,hop:2.5,bubble:3.1,love:3.05,party:5}
const now=()=>performance.now()/1000
export class Preview {
  constructor(){
    this.pet={vision:false,color:true,brightness:5,bond:0,sessions:0,minutes:0,
      pose:'idle',event:0,source:'demo',action:'idle',gesture:null,age:0,focus:0,duration:0,gaze:[.5,.5],history:[]}
    this.start=now()
    this.past=-10
    this.until=0
    this.end=0
  }
  move(name,t) {
    const p=this.pet
    p.action=name
    p.event++
    p.history.unshift({motion:name,origin:'demo'})
    p.history.length=Math.min(p.history.length,8)
    this.start=t;this.until=t+durations[name]
    if(t-this.past>=8&&name!=='party'){p.bond++;this.past=t}
  }
  command(name,value){
    const t=now(), p=this.pet
    if(name==='color'||name==='brightness')p[name]=value
    else if(name==='cancel'){this.start=t;this.end=0;p.event++}
    else if(name==='focus'&&!this.end){
      this.start=t;this.end=t+value;this.until=0;p.duration=value;p.event++
    }else if(!this.end&&durations[name])this.move(name,t)
    return this.state()
  }
  state(){
    const p=this.pet, t=now()
    if(this.end&&t>=this.end){
      this.end=0
      if(p.duration>=60){p.minutes+=Math.floor(p.duration/60);p.sessions++;p.bond+=3}
      this.move('party',t)
    }
    p.age=t-this.start
    p.focus=Math.ceil(Math.max(0,this.end-t))
    p.pose=p.focus?'focus':t<this.until?p.action:p.age>=45?'sleep':'idle'
    const raw=frames[order.indexOf(p.pose)][Math.floor(p.age/.13)%64]
    const leds=p.color?[Number(raw[0]),Number(raw[1])]:[0,0]
    let pixels=raw.slice(2).replace(/\d/g,v=>Math.floor((v*p.brightness+5)/7))
    if(p.focus)pixels=pixels.slice(0,91)+Array.from({length:13},(_,i)=>i<13*(1-p.focus/p.duration)?p.brightness:1).join('')
    return {pet:{...p},mcu:{pixels,leds,online:false},vision:{state:'demo'},connected:false}
  }
}
