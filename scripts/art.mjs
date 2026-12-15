// Pixel art original "Serra", gerada sem rede, fontes ou bibliotecas externas.
// Execute com Node >= 22 a partir de qualquer diretório.
import { deflateSync, crc32 } from 'node:zlib'
import { writeFileSync, readFileSync } from 'node:fs'
const output = new URL('../archiso/airootfs/usr/local/share/creeper/', import.meta.url)
const word = n => { const b = Buffer.alloc(4); b.writeUInt32BE(n); return b }
function chunk(name, data) {
    const body = Buffer.concat([Buffer.from(name), data])
    return Buffer.concat([word(data.length), body, word(crc32(body))])
}
function save(name, scale) {
    const rows = []
    for (const row of grid) {
        const pixels = [0]
        for (const c of row) for (let i=0;i<scale;i++) pixels.push(c>>16, c>>8 & 255, c & 255)
        for (let i=0;i<scale;i++) rows.push(Buffer.from(pixels))
    }
    writeFileSync(new URL(name+'.png', output), Buffer.concat([
        Buffer.from('89504e470d0a1a0a','hex'),
        chunk('IHDR',Buffer.concat([word(grid[0].length*scale),word(rows.length),Buffer.from([8,2,0,0,0])])),
        chunk('IDAT',deflateSync(Buffer.concat(rows),{level:9})),chunk('IEND',Buffer.alloc(0))
    ]))
}
let seed = 1729
const rand = n => Math.floor(n*((seed=Math.imul(seed,1664525)+1013904223 >>>0)/4294967296))
let grid = Array.from({length:270},()=>Array(480).fill(0))
function box(x,y,w,h,c) {
    for(let j=Math.max(0,y);j<Math.min(y+h,grid.length);j++)
        grid[j].fill(c,Math.max(x,0),Math.max(x+w,0))
}
function blend(a,b,t) {
    return [16,8,0].reduce((v,n)=>v | (Math.round((a>>n&255)*(1-t)+(b>>n&255)*t)<<n),0)
}
for (let y=0;y<190;y++) {
    const t=Math.floor(y/6)*6/190
    box(0,y,480,1,blend(0x091327,0x51c594,t**1.7))
}
for(let i=0;i<270;i++) {
    const x=rand(480),y=rand(125),c=blend(grid[y][x],0xe1f8ca,rand(9)/10)
    box(x,y,1,1,c)
    if(rand(23)===1) {box(x-1,y,3,1,c); box(x,y-1,1,3,c)}
}
for (let s=44;s>=14;s-=5) {
    const c=s===14?0xeaffbd:blend(0x163944,0x82e8b5,((44-s)/35)**3)
    box(283-s,82-s,2*s,2*s,c)
}
box(270,103,65,2,0x3e827d)
box(294,96,29,2,0x448982)
for(let i=0;i<24;i++) {
    let x=rand(480),y=50+rand(74)
    if(Math.abs(x-282)<68)continue
    box(x,y,14+rand(30),2,blend(grid[y][x],0x8de5a6,.16))
}
function pine(x,y,h,c) {
    box(x-1,y-h,2,h,c)
    for(let i=1;i<=5;i++){
        const w=Math.ceil(h*i/25)
        box(x-w,y-h+Math.floor((i-1)*h/6),2*w,Math.ceil(h/6),c)
    }
}
for(const [n,c] of [0x246563,0x154b50,0x13363f,0x0e2933].entries()){
    let noise=0
    for(let x=0;x<480;x+=4){
        noise=Math.max(-9,Math.min(9,noise+rand(7)-3))
        const y=2*Math.floor((143+15*n-Math.abs(x-267)*.21+14*Math.sin(x*.046+3*n)+noise)/2)
        box(x,y,4,195-y,c)
        if(n>0 && rand(3))pine(x,y+3,5+rand(4*n),c)
    }
}
for(let y=187;y<270;y++){
    const d=y-187
    const line=grid[186-d+rand(2)]
    for(let x=0;x<480;x++)grid[y][x]=blend(line[Math.min(479,Math.max(0,x+rand(7)-3))],0x0b2432,.24+d/160)
    for(let i=0;i<10;i++){
        const x=rand(480)
        box(x,y,rand(22),1,blend(grid[y][x],0x56ceb0,.16))
    }
    if(d<68 && rand(3))box(278+rand(12+d)-Math.floor(d/2),y,3+rand(14),1,blend(0xacf6b0,0x1f5254,d/68))
}
for(const side of [0,1]){
    const X=x=>side?480-x:x
    const width=side?115:170
    for(let x=0;x<width;x+=8){
        const y=196+Math.floor((x/width)**2*7)*7+rand(3)*3
        const left=side?X(x)-8:x
        box(left,y,8,270-y,0x091922)
        box(left,y,8,3,rand(2)?0x2a8265:0x246455)
        box(left,y+3,8,4,0x184338)
        if(rand(2))pine(X(x),y,20+rand(40)+Math.floor((width-x)*.6),0x091922)
    }
    for(let i=0;i<45;i++){
        const x=X(rand(width)),y=139+rand(112)
        box(x,y,3,3,0x24584a); box(x+1,y+1,1,1,rand(2)?0xe2ff9c:0x84fbb2)
    }
}
// Logotipo desenhado na própria grade. Continua centralizado mesmo em 4:3.
const glyph = {
  W:[17,17,21,21,10], E:[31,16,30,16,31], L:[16,16,16,16,31],
  C:[15,16,16,16,15], O:[14,17,17,17,14], M:[17,27,21,17,17],
  T:[31,4,4,4,4], R:[30,17,30,18,17], P:[30,17,30,16,16],
  S:[15,16,14,1,30], ' ':[0,0,0,0,0]
}
function type(text, top, scale, color) {
    const left = 240 - Math.floor((text.length*6-1)*scale/2)
    for (const [i,letter] of [...text].entries()) {
        glyph[letter].forEach((row,y)=>{
            for (let x=0;x<5;x++) if (row & (16>>x))
                box(left+(i*6+x)*scale,top+y*scale,scale,scale,color)
        })
    }
}
type('WELCOME TO',13,1,0x99d6be)
type('CREEPER OS',24,2,0x22494a)
type('CREEPER OS',22,2,0xb2f9a5)
save('serra',4)
grid=Array.from({length:16},()=>Array(16).fill(0x111f20))
for(let i=0;i<6;i++) {
    box(7-i,1+i,2+i*2,2,0xb9ffad)
    box(2+i,8+i,6-i,2,0x61d888)
    box(8,8+i,6-i,2,0x2e9069)
}
box(6,5,4,4,0x111f20)
save('cristal',4)
writeFileSync(new URL('../../../share/pixmaps/creeper-os.png', output), readFileSync(new URL('cristal.png', output)))
