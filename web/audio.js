// A few quiet, short notes, enabled only by a deliberate click.
const notes={pet:[659,880],fish:[587,494,784],yarn:[392,494,587,494],hop:[523,784,1047],
  wave:[659,784],proud:[784,988,1175],curl:[523,392],love:[659,880,988],bubble:[988,1175,1319],
  chase:[784,1175],focus:[392,587],stars:[1047,1568],party:[523,659,784,1047,1319,1568]}
export class Chime {
  on=false
  async toggle(){
    if(!this.ctx)this.ctx=new AudioContext()
    if(this.on){this.on=false;await this.ctx.suspend();return}
    await this.ctx.resume();this.on=true;this.play('wave')
  }
  play(pose){
    if(!this.on||!notes[pose])return
    const ctx=this.ctx
    notes[pose].forEach((hz,i)=>{
      const start=ctx.currentTime+.018+i*.11
      const o=ctx.createOscillator(),g=ctx.createGain()
      o.type='triangle';o.frequency.setValueAtTime(hz,start)
      o.frequency.exponentialRampToValueAtTime(hz*1.019,start+.075)
      g.gain.setValueAtTime(.0001,start);g.gain.exponentialRampToValueAtTime(.052,start+.016)
      g.gain.exponentialRampToValueAtTime(.0001,start+.30)
      o.connect(g);g.connect(ctx.destination)
      o.start(start);o.stop(start+.32)
    })
  }
}
