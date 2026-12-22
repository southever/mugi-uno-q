// Integer pixels throughout. No CSS scaling of individual character parts.
export const int = Math.round
export const clamp = (x, lo=0, hi=1) => Math.min(hi,Math.max(lo,x))
export const wave = (t, period=1) => Math.sin(2 * Math.PI * t / period)
export const mix = (a,b,f) => a+(b-a)*f
export function shade(a,b,f) {
  const color = [1,3,5].map(i=>int(mix(parseInt(a.slice(i,i+2),16),parseInt(b.slice(i,i+2),16),f)))
  return 'rgb('+color.join(',')+')'
}
export function canvas(w,h) {
  const el=document.createElement('canvas')
  el.width=w;el.height=h
  return el
}

export function paint(c) {
  c.imageSmoothingEnabled=false
  function box(x,y,w,h,col) {
    c.fillStyle=col
    c.fillRect(int(x),int(y),int(w),int(h))
  }
  function dot(x,y,col) {box(x,y,1,1,col)}
  function ellipse(x,y,rx,ry,col) {
    x=int(x);y=int(y);rx=int(rx);ry=int(ry)
    if (rx<0||ry<0) return
    for(let i=-ry;i<=ry;i++){
      const r=int(rx*Math.sqrt(1-(i/(ry+.12))**2))
      box(x-r,y+i,2*r+1,1,col)
    }
  }
  function line(x,y,X,Y,col,w=1) {
    const steps=Math.max(1,Math.abs(int(X)-int(x)),Math.abs(int(Y)-int(y)))
    for(let i=0;i<=steps;i++) box(mix(x,X,i/steps),mix(y,Y,i/steps),w,w,col)
  }
  function poly(points,col) {
    const p=points.map(([x,y])=>[int(x),int(y)])
    const ys=p.map(r=>r[1])
    const top=Math.min(...ys), bottom=Math.max(...ys)
    for(let y=top;y<bottom;y++){
      const crosses=[]
      for(let i=0;i<p.length;i++) {
        const [a,b]=p[i], [d,e]=p[(i+1)%p.length]
        if((b<=y && y<e) || (e<=y && y<b))
          crosses.push(int(mix(a,d,(y-b)/(e-b))))
      }
      crosses.sort((a,b)=>a-b)
      for(let i=0;i<crosses.length-1;i+=2)
        box(crosses[i],y,crosses[i+1]-crosses[i]+1,1,col)
    }
  }
  function art(x,y,str,palette,s=1) {
    const rows=str.split('/')
    rows.forEach((row,i)=>{
      for(let j=0;j<row.length;j++) {
        const color=palette[row[j]]
        if(color)box(x+j*s,y+i*s,s,s,color)
      }
    })
  }
  function local(x,y,fn,mirror=false,scale=1){
    c.save()
    c.translate(int(x),int(y))
    c.scale(mirror?-scale:scale,scale)
    fn()
    c.restore()
  }
  function star(x,y,col,size=2){
    box(x-size,y,size*2+1,1,col)
    box(x,y-size,1,2*size+1,col)
    if(size>2)box(x-1,y-1,3,3,col)
  }
  return {c,box,dot,ellipse,line,poly,art,local,star}
}
