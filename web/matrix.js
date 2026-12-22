const light=['#1e3539','#ff6449','#64ef85','#ffd950','#71a6ff','#ff8bd7','#41f5db','#ffffff']
const led=['#324751','#906652','#bd8459','#f9a262','#ffbd68','#ffcf78','#fff298','#fffccd']
export function drawPanel(canvas,raw){
  const c=canvas.getContext('2d')
  if(canvas.dataset.grid===raw) return
  canvas.dataset.grid=raw
  c.fillStyle='#1a303a';c.fillRect(0,0,130,80)
  for(let i=0;i<104;i++){
    const v=Number(raw[i]||0)
    const x=i%13*10+2,y=Math.floor(i/13)*10+2
    c.fillStyle=led[v]
    c.fillRect(x,y,6,6)
    if(v>3){
      c.fillStyle='#ffc26124'
      c.fillRect(x-2,y-2,10,10)
      c.fillStyle='#fffbdc'
      c.fillRect(x+1,y+1,4,4)
    }
  }
}
export function bulbs(left,right,leds=[0,0]){
  for(const [i,el] of [left,right].entries()){
    el.style.backgroundColor=light[leds[i]]
    el.style.boxShadow=leds[i]?'0 0 6px '+light[leds[i]]:'none'
  }
}
