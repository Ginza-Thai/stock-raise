// App con chạy trong khung của Stock raise: nhận ngôn ngữ từ trang ngoài
if(window.parent!==window){let f=()=>{};addEventListener('message',e=>{if(e.origin===location.origin&&e.data?.srLang)f({lang:e.data.srLang})});
window.claude={use:async()=>({input:()=>{let l='vi';try{l=localStorage.getItem('lang')||'vi'}catch{}return{lang:l}},onInput:g=>f=g})}}
