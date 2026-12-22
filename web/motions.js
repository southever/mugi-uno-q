import {Hand,HandFist,ThumbsUp,Pointer} from 'lucide'

const outline=d=>[['path',{d}]]
const peace=outline('M5.3 12.6 3.6 3.9c-.3-2 2.6-2.5 3.3-.8l3.5 7.6 2.2-8c.6-2 3.5-1.4 3.2.6L14.5 10c1.6-1.1 3.1-.5 3.6 1 1.8-.4 2.9.4 2.9 2.4v2.2a7.4 7.4 0 0 1-7.3 6.6h-2.5c-4.5 0-6.9-2.7-7.6-6.3-.6-2.5.4-3.7 2.3-3.6l4.7.6c2.4.4 1.9 3.1-.3 3.3H8m6.4-6.2-.8 4.1c-.3 2.1 2.9 2.5 3.5.7l1-3.8')
const three=outline('M4.7 12V5c0-2.4 3.5-2.5 3.5 0v5-7c0-2.5 3.6-2.5 3.6 0v7-6c0-2.4 3.5-2.4 3.5 0v7c.5-2.4 4.3-2.5 4.3.4v3.5c0 4.6-3.5 7.1-7 7.1h-2.1c-4 0-7.4-3.4-7.4-7.3 0-1.8.8-2.7 2.9-2.7h5.2c2.2 0 2.3 3.3.2 3.4H8m7.3-4.4v3c0 2.4 4.3 2.2 4.3-.3')
const ok=outline('M8 13c2.5-.5 2.2-3.5-.9-4H5.7c-2.1 0-2.3-3.1.3-3.2 2.6-.1 4.7.9 5.8 2.1l-.4-5c-.1-2 2.9-2.4 3.2-.2l.7 5.2 1.4-4.7c.8-2.1 3.3-1.3 2.9.6L18.5 10l1.9-2.8c1.1-1.5 3.5.1 2.4 1.8l-2.9 6.2c-1.6 3.8-3 6.8-8.7 6.8-4.1 0-7.8-3.3-8-7.4 0-1.4.8-1.9 2.4-1.9z')
const heart=outline('M8.2 12 5.1 5.4C4.2 3.7 6.5 2.1 8 3.9l5.3 6.3 4.5.2c2.2.1 3.5 1.4 3.2 3.9l-.5 2.5c-.6 3.3-2.7 5.1-6.3 5.1h-3.7c-3 0-5.3-1.8-6.1-4l-1.8-5.5c-.6-1.9.6-3.2 2.5-3.8l8.7-4.4c2.1-1 3.2 1.6 1.6 3l-3.2 2.4m4.5.8-.3 3.8m-3.2-4-.4 3.5')
export const moves=[
 ['palm','张掌','挥爪打招呼','wave',Hand],
 ['fist','握拳','蜷成一团','curl',HandFist],
 ['thumb','点赞','得意地眨眼','proud',ThumbsUp],
 ['one','伸食指','追着指尖看','chase',Pointer],
 ['two','比个 V','蹦起来','hop',peace],
 ['three','伸三指','吃小鱼','fish',three],
 ['ok','比 OK','吹泡泡','bubble',ok],
 ['heart','比心','送你爱心','love',heart]
]
export const names=Object.fromEntries(moves.map(([k,label])=>[k,label]))
export const actions={...Object.fromEntries(moves.map(([,,act,pose])=>[pose,act])),
  pet:'摸摸头',yarn:'扑毛线球',party:'放烟花',sleep:'睡着了',idle:'等你来玩',look:'看向你',focus:'安静读书',privacy:'休息中',stars:'摘星星'}
export const lines={
  wave:'嗨，看到你啦！',curl:'让我眯一小会儿',proud:'今天也很棒！',chase:'别动，我要扑啦！',
  hop:'再跳高一点！',fish:'好鲜的小鱼！',bubble:'咕噜，咕噜……',love:'也给你一颗心！',
  pet:'呼噜噜……',yarn:'哪里跑！',party:'休息一下吧！',sleep:'呼……  Z z z',privacy:'轻轻点我就好',
  look:'我在看你呀'
}
