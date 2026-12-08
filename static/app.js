
(function(){
 document.addEventListener("click",function(e){
  if(e.target.closest(".chat-fab")){
   alert("Demo only: an AI help assistant is planned for a later stage.");
  }
 });

 var b=document.createElement("button");
 b.className="chat-fab";
 b.title="Help";
 b.textContent="💬";
 document.body.appendChild(b);
})();

/* Dark mode toggle (the button existed in the UI but had no handler) */
(function(){
 var root=document.documentElement;
 var saved=null;
 try{saved=localStorage.getItem("theme");}catch(e){}
 if(saved){root.setAttribute("data-bs-theme",saved);}
 var btn=document.getElementById("themeBtn");
 if(btn){btn.addEventListener("click",function(){
  var next=root.getAttribute("data-bs-theme")==="dark"?"light":"dark";
  root.setAttribute("data-bs-theme",next);
  try{localStorage.setItem("theme",next);}catch(e){}
 });}
})();

