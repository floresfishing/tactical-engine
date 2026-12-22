/* "Still dialing this in." Sends one note to Ernesto. It lands in a Google Form in his own account, which emails him that it's there.
   The person writing needs no account and no login, and nothing is kept on this site. */
(()=>{const TO="https://docs.google.com/forms/d/e/1FAIpQLSdDJ8_zerZGUayUtvRAv4qAaNv_2I5Va8frgKxMoI3hVfnl6w/formResponse",FB="https://www.facebook.com/profile.php?id=61589792454767";
addEventListener("submit",async e=>{const f=e.target;if(!f.matches("form.tell"))return;e.preventDefault();
  const m=f.elements.message,b=f.querySelector("button"),ok=f.querySelector(".ok"),t=m.value.trim();if(!t||b.disabled)return m.focus();
  if(!navigator.onLine){ok.textContent="No signal right now. Your note's still here, so try again when you've got a bar.";return}
  /* the numbers are the form's own names for: the note, the email or name, the page it came from */
  const d=new URLSearchParams({"entry.1737491918":t,"entry.1480165440":f.elements.who.value.trim(),"entry.920478583":document.title+" "+location.pathname.replace("/tactical-engine","")+location.search}),a=new AbortController,w=setTimeout(()=>a.abort(),25000);
  b.disabled=true;b.textContent="Sending";ok.textContent="";
  try{if(!f.elements._honey.value)await fetch(TO,{method:"POST",mode:"no-cors",body:d,signal:a.signal});
    m.value="";ok.textContent="Got it. Thank you. It came straight to me."}
  catch(_){ok.innerHTML='That one didn\'t go through. Try it again, or <a href="'+FB+'">message me on Facebook</a>.'}
  clearTimeout(w);b.disabled=false;b.textContent="Send it"})})();
