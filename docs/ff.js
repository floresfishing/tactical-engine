/* Small helpers every page shares. */
(()=>{
  if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));
  /* the address is put together on the tap, so the bots that collect addresses don't get it */
  const mail=e=>{const a=e.target.closest&&e.target.closest("[data-partner]");if(a)a.href="mailto:"+["floresfishing3","gmail.com"].join("@")+"?subject=FishFlores%20Local%20Sponsor"};
  addEventListener("pointerdown",mail,true);addEventListener("keydown",mail,true);
})();
