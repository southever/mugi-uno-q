import {build} from 'esbuild'
import {execFileSync} from 'node:child_process'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {resolve,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'

process.chdir(resolve(dirname(fileURLToPath(import.meta.url)),'..'))
mkdirSync('dist',{recursive:true})
mkdirSync('.local',{recursive:true})
const exe=resolve('.local/scenes'+(process.platform==='win32'?'.exe':''))
execFileSync(process.env.CXX || 'g++',['-std=c++17','-O2','tools/scenes.cpp','-o',exe])
const frames=JSON.parse(execFileSync(exe,[],{encoding:'utf8'}))
if(frames.length!==17||frames[0][0].length!==106||frames[16].length!==100) throw Error('Invalid matrix samples')
const {outputFiles}=await build({
  entryPoints:['web/index.js'],bundle:true,write:false,format:'iife',
  minify:true,legalComments:'inline',target:'chrome110',charset:'utf8',
  define:{MUGI_SAMPLES:JSON.stringify(frames)}
})
const font='fusion-pixel-12px-proportional-sc'
const url='node_modules/@fontsource/'+font+'/files/'+font+'-latin-400-normal.woff2'
const css=readFileSync('web/styles.css','utf8').replace('{{FONT}}',()=>readFileSync(url,'base64'))
const html=readFileSync('web/index.html','utf8')
  .replace('{{STYLE}}',()=>css)
  .replace('{{APP}}',()=>outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
const notices=['kontra','lucide','@fontsource/'+font].map(lib=>lib+'\n'+readFileSync('node_modules/'+lib+'/LICENSE','utf8')).join('\n')
writeFileSync('dist/Mugi.html',html+'\n<!--\n'+notices.replaceAll('--','- -')+'\n-->\n')
const icon=await build({
  stdin:{contents:`import {cat} from './web/mugi.js'
    import {paint} from './web/pixels.js'
    const canvas=document.getElementById('mark')
    const p=paint(canvas.getContext('2d'))
    cat(p,39,80,1.3,{pose:'idle',gaze:[.5,.5],age:0})`,resolveDir:process.cwd()},
  bundle:true,write:false,minify:true
})
writeFileSync('.local/mark.html','<!doctype html><style>body{margin:0}canvas{width:288px;image-rendering:pixelated}</style><canvas id=mark width=88 height=88></canvas><script>'+icon.outputFiles[0].text+'</script>')
console.log('dist/Mugi.html · '+Math.ceil(Buffer.byteLength(html)/1024)+' KiB')
