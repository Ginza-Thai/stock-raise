// Lớp dịch Việt -> Anh dùng chung: mã app vẫn viết tiếng Việt, lớp này dịch chữ sau khi vẽ. File trước đó khai báo I18N_D (cụm từ) và I18N_R (mẫu câu).
{
const D=new Map(Object.entries(I18N_D)),R=I18N_R,AT=['title','aria-label','placeholder','data-l'],orig=new WeakMap(),subs=[];let lang='vi',forced=false;
const T=s=>{const k=s.trim();if(!k||!/\p{L}/u.test(k))return s;let v=D.get(k);if(v==null)for(const[r,f]of R){const m=k.match(r);if(m){v=typeof f=='string'?f.replace(/\$(\d)/g,(_,i)=>T(m[i]??'')):f(...m.slice(1));break}}return v==null?s:s.replace(k,()=>v)};
const get=(n,a)=>a?n.getAttribute(a):n.nodeValue,set=(n,a,v)=>a?n.setAttribute(a,v):n.nodeValue=v;
const one=(n,a)=>{const s=get(n,a);if(!s)return;const v=T(s);if(v!==s){const o=orig.get(n)||{};o[a||'_']=[s,v];orig.set(n,o);set(n,a,v)}};
const back=(n,a)=>{const o=orig.get(n)?.[a||'_'];if(o&&get(n,a)===o[1])set(n,a,o[0])};
const walk=(root,f)=>{const el=e=>{for(const a of AT)if(e.hasAttribute(a))f(e,a)};if(root.nodeType==3)return f(root);if(root.nodeType!=1||/^(SCRIPT|STYLE)$/.test(root.tagName))return;el(root);
 const w=document.createTreeWalker(root,5,{acceptNode:n=>/^(SCRIPT|STYLE)$/i.test(n.tagName||'')?2:1});while(w.nextNode()){const n=w.currentNode;n.nodeType==3?f(n):el(n)}};
const mo=new MutationObserver(l=>{if(lang=='en')for(const m of l){if(m.type=='childList')m.addedNodes.forEach(n=>walk(n,one));else if(m.type=='attributes')one(m.target,m.attributeName);else one(m.target)}});
mo.observe(document,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:AT});
const btn=()=>{const b=document.getElementById('lang');if(b){b.value=lang;b.hidden=forced}};
const go=l=>{l=l=='en'?'en':'vi';if(l==lang){btn();return}
 if(lang=='en')walk(document.documentElement,back);lang=l;document.documentElement.lang=l;btn();for(const f of subs)f();if(l=='en')walk(document.documentElement,one)};
const MO='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
window.I18N={get en(){return lang=='en'},get loc(){return lang=='en'?'en-US':'vi-VN'},on:f=>subs.push(f),date:s=>{const[y,m,d]=s.split('-');return lang=='en'?`${+d} ${MO[m-1]} ${y}`:`${d}/${m}/${y}`}};
let saved='vi';try{saved=localStorage.getItem('lang')||'vi'}catch{}
addEventListener('DOMContentLoaded',async()=>{go(saved);const b=document.getElementById('lang');if(b)b.onchange=()=>{const l=b.value;try{localStorage.setItem('lang',l)}catch{}go(l)};
 try{const e=await window.claude?.use?.('embed'),f=i=>{if(i?.lang=='en'||i?.lang=='vi'){forced=true;go(i.lang)}};if(e){f(await e.input?.());e.onInput?.(f)}}catch(x){console.warn(x)}});
}
