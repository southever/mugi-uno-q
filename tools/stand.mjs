import {build} from 'esbuild'
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
const base='dist/支架/'
const framePath=resolve('.local/scenes'+(process.platform==='win32'?'.exe':''))
const frames=JSON.parse(execFileSync(framePath,[],{encoding:'utf8'}))
const data=JSON.parse(readFileSync('.local/cad/preview.json','utf8'))
data.face=readFileSync(base+'face.stl','base64')
data.foot=readFileSync(base+'base.stl','base64')
data.chip=readFileSync('.local/cad/outline.stl','base64')
data.ink=readFileSync(base+'face.svg','base64')
data.samples=[frames[0],frames[3],frames[10],frames[8]]
const js=await build({entryPoints:['enclosure/preview.js'],bundle:true,write:false,minify:true,format:'iife',
  charset:'utf8',target:'chrome110',define:{STAND_DATA:JSON.stringify(data)}})
const html=readFileSync('enclosure/preview.html','utf8')
  .replace('{{SCRIPT}}',()=>js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('{{LICENSE}}',()=>readFileSync('node_modules/three/LICENSE','utf8'))
writeFileSync(base+'装配预览.html',html)
console.log(Math.round(Buffer.byteLength(html)/1024)+' KiB')
