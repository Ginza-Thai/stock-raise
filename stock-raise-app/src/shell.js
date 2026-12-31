// Bản độc lập: hiện hai app trong khung cùng địa chỉ, không cần Claude
window.claude={use:async()=>({render:async(el,c)=>{const f=document.createElement('iframe');f.src=/WsmrpdwuC9TgUU2sMxnAQz/.test(c.input.slug)?'xoso/':'chungkhoan/';f.title=el.title;f.style.cssText='border:0;width:100%;height:100%;display:block';el.removeAttribute('title');el.replaceChildren(f);return{update:c=>f.contentWindow.postMessage({srLang:c.input.input.lang},location.origin)}}})};
if('serviceWorker'in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
