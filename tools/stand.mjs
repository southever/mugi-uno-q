import {build} from 'esbuild'
import {readFileSync,writeFileSync} from 'node:fs'
const base='dist/支架/'
const data=JSON.parse(readFileSync('.local/cad/preview.json','utf8'))
data.face=readFileSync(base+'face.stl','base64')
data.foot=readFileSync(base+'base.stl','base64')
data.chip=readFileSync('.local/cad/outline.stl','base64')
data.ink=readFileSync(base+'face.svg','base64')
data.samples=JSON.parse(readFileSync('verification/matrix-samples.json','utf8'))
for(const pose of ['idle','wave','curl','proud','chase','hop','fish','bubble','love']){
  const frames=data.samples[pose]
  if(!frames||frames.length<10||frames.some(([t,n,r],i)=>r.length!==106||!/^[0-6]+$/.test(r)||(i>0&&t<=frames[i-1][0])))throw Error(pose)
}
const js=await build({entryPoints:['enclosure/preview.js'],bundle:true,write:false,minify:true,format:'iife',
  charset:'utf8',target:'chrome110',define:{STAND_DATA:JSON.stringify(data)}})
const html=readFileSync('enclosure/preview.html','utf8')
  .replace('{{SCRIPT}}',()=>js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('{{LICENSE}}',()=>readFileSync('node_modules/three/LICENSE','utf8'))
writeFileSync(base+'装配预览.html',html)
console.log(Math.round(Buffer.byteLength(html)/1024)+' KiB')
