import {paint} from './pixels.js'

// Small sprites shared by the action bar and on-stage props.
export const inks={k:'#472f37',o:'#e78237',y:'#ffc85b',p:'#ff8d88',r:'#e0545b',a:'#518792',
  b:'#66c5bc',d:'#32606b',w:'#fffae6',f:'#ffecae',t:'#c99560',u:'#9b6550',g:'#81be60',s:'#bfe876'}
export const icons={
  star:'.......kk......./......kyyk....../......kyyk....../.....kfwyyk...../.....kfyyyk...../.kkkkfwyyyykkkk./kffwfyyyyyyyyyyk/kfyyyyyyyyyyyook/.koyyyyyyyyyook./..koyyyyyyyook../...koyyyyyook.../...kyyyffyyyok.../..kyyfookfyyok../..kffokk.kfoook./..kook....kook../..kk........kk..',
  pet:'.....kk..kk...../....kppkkppk..../.kk.kppkkppk.kk./kppkkrrkkrrkkppk/kppk.kk..kk.kppk/krrk..kkkk..krrk/.kk..kwwwwk..kk./....kwwwwwwk..../...kwwwwwwwwk.../..kwwwppppwwwk../.kwwppppppppwwk./.kfwpwppppppwfk./.kfwwrrrrrrwwfk./..kfffwwwwfffk../...kkkffffkkk.../......kkkk......',
  fish:'........kkk...../.......kbbak..../....kkkbaakkk.../k..kwwbbbbbbak../kbkwwbbbbbbbbak./kbbbbbabbkbbbak./.kbbbaabbaabbwak/..kaaaaabbbwwwfk/.kaabaaaawwwwfk./kbbkkawwwffkkk../kak..kkfffkak.../kk.....kkkkk....',
  yarn:'.....kkkkk....../...kkpppppkk..../..kpppwppprrk.../.kpprppppkrrrk../.kppprppkprrrk../kppppprkppprrrk./kppprkkpppprrrk./krkkkppppprrkrk./krppppppprrkrkk./krrppppprrkrtrk./.krrpprrrkrrrk../.krrrkkkrrrrk.../..kkrrrrrkkk..../....kkkkk..kk..k/.............kk.',
  focus:'...k......kk..../..kwkk..kkwwkk../.kwwwwkkwwwwwk../kkwwwwwkwwfffkkk/kbkwuuwkwuufwkak/kbkwwwwkwwfffkak/kbkwuuwkwuufwkak/kbkwwwwkwwfffkak/kbkwwwwkwwfffkak/kakffwwkffkkkkaa/kbbkkffkkkbbbkd./kaabbkkkaaaddkk./.kkkkkddkkkkk.../......kk........',
  guide:'......kk......../...kkkykkk....../..kykkykkyk..../..kykkykkykkk../..kykkykkykyyk./..kykkykkykyyk./kkkkfyyfyykyyk./kffkffyyyyyyyk./kyykkfyyyyyyyk./.kyykfyyyoooyk./.kyyffyyoyyyok./..kyyyyyyyyok../...kyyyyyyook../....koooook..../.....kkkkk.....',
  heart:'.kk..kk./kppkkppk/kpwppppk/kppppppr/.kppppr./..krrr../...kk...',
  sprout:'kkk......kkk/ksskk..kkssk/.kgggkkgssk./..kkggggkk../....kkkk..../.....kk.....',
  clock:'.....kkkkk....../.....kyyyk....../......kkk......./....kkpppkk..k../...kpwwwwwkkrkk./..kpwwwkwwwkkk../.kpwwwwkwwwwk.../.kpwwwwkkkwwk.../.kpwwwwwwwwwk.../..krwwwwwwwrk.../...krrwwwrrk..../....kkkkkkk.....'
}
export const sprite=(p,name,x,y,s=1)=>p.art(x,y,icons[name],inks,s)
export function drawIcons(parent=document) {
  for(const el of parent.querySelectorAll('canvas[data-icon]')){
    const name=el.dataset.icon
    const rows=icons[name].split('/')
    el.width=el.height=16
    sprite(paint(el.getContext('2d')),name,(16-Math.max(...rows.map(s=>s.length)))/2,(16-rows.length)/2)
  }
}
