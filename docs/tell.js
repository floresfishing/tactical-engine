/* "Still dialing this in." Sends one note straight to Ernesto's inbox. No account, no login, nothing kept on this site.
   The mail service can take a minute to answer, so it sends in the background and says so. The page can be closed. */
(()=>{const TO="https://formsubmit.co/ajax/"+["efoutdoors3","gmail.com"].join("@"),FB="https://www.facebook.com/profile.php?id=61589792454767";
addEventListener("submit",async e=>{const f=e.target;if(!f.matches("form.tell"))return;e.preventDefault();
  const m=f.elements.message,w=f.elements.who.value.trim(),b=f.querySelector("button"),ok=f.querySelector(".ok"),t=m.value.trim();if(!t||b.disabled)return m.focus();
  if(!navigator.onLine){ok.textContent="No signal right now. Your note's still here, so try again when you've got a bar.";return}
  const d={_subject:"Flores Fishing: a note from the site",_template:"table",_honey:f.elements._honey.value,message:t,page:document.title+" "+location.pathname.replace("/tactical-engine","")+(location.search||"")};if(w)d[w.includes("@")?"email":"name"]=w;
  b.disabled=true;b.textContent="Sending";ok.textContent="On its way. You can keep going, it'll finish on its own.";
  try{const r=await fetch(TO,{method:"POST",keepalive:true,headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(d)}),j=await r.json();if(!r.ok||String(j.success)!=="true")throw 0;
    m.value="";ok.textContent="Got it. Thank you. It went straight to my inbox."}
  catch(_){ok.innerHTML='That one didn\'t go through. Try it again, or <a href="'+FB+'">message me on Facebook</a>.'}
  b.disabled=false;b.textContent="Send it"})})();
