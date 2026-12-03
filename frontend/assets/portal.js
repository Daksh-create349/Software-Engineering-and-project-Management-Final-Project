
import {t,lang,setLanguage} from "./locale.js";
const $ = s=>document.querySelector(s);
const esc = x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const a = (url,label,cls="")=>'<a class="'+cls+'" href="#'+url+'">'+esc(t(label))+'</a>';
const button = (label,attrs="",cls="primary")=>'<button class="'+cls+'" '+attrs+'>'+esc(t(label))+'</button>';
const input = (id,label,type="text",value="",attrs="required")=>'<label for="'+id+'">'+esc(t(label))+'</label><input id="'+id+'" name="'+id+'" type="'+type+'" value="'+esc(value)+'" '+attrs+'>';
const check = (id,label,value=false)=>'<label><input type="checkbox" name="'+id+'" '+(value?"checked":"")+'> '+esc(t(label))+'</label>';
const panel = (title,body,cls="")=>'<section class="panel '+cls+'"><h2 class="section-title">'+esc(t(title))+'</h2>'+body+'</section>';
const msg='<p id="message" role="status" aria-live="polite"></p>';
const nav=[["home","Home"],["about","About"],["services","Online Services"],["documents","Required Documents"],["procedure","How to Apply"],["track","Track Application"],["verify","Verify Certificate"],["centres","Service Centres"],["contact","Contact Us"]];
const kinds=["domicile","income"];
const titleOf=k=>k==="domicile"?"Domicile Certificate":"Income Certificate";
const format=s=>s?s.slice(0,10):"—";
let session=JSON.parse(sessionStorage.getItem("session")||"null");
let policy={fee:30,minResidence:5,maxResidence:120,maxIncome:999999999};
let draft;
function report(text,bad=false){
  if($("#message")){$("#message").textContent=text;$("#message").className=bad?"error":"result";}
}
async function api(path,method="GET",data,download=false){
  const headers={};
  if(session)headers.Authorization="Bearer "+session.token;
  if(data&&!(data instanceof FormData))headers["Content-Type"]="application/json";
  const result=await fetch("/api"+path,{method,headers,body:data instanceof FormData?data:data?JSON.stringify(data):undefined});
  if(!result.ok){
    const value=(await result.json().catch(()=>({}))).detail;
    const error=typeof value==="string"?t(value):value?.code==="missing_documents"?t("Missing required documents")+" · "+value.items.map(t).join(", "):t("Check the highlighted fields");
    throw new Error(error);
  }
  if(!download)return result.json();
  const href=URL.createObjectURL(await result.blob());
  const el=document.createElement("a");el.href=href;
  el.download=result.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1]||"download";
  el.click();setTimeout(()=>URL.revokeObjectURL(href),1500);
}
const table=(headers,rows)=>'<div class="table"><table><thead><tr>'+headers.map(x=>'<th scope="col">'+esc(t(x))+'</th>').join("")+'</tr></thead><tbody>'+
  (rows.length?rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join("")+'</tr>').join(""):'<tr><td colspan="'+headers.length+'">No records to display.</td></tr>')+'</tbody></table></div>';
const pill=x=>'<span class="status '+(x==="Issued"?"success":x==="Rejected"?"rejected":"")+'">'+esc(t(x))+'</span>';
const timeline=rows=>'<ol class="timeline">'+rows.map(x=>'<li>'+pill(x.state)+' <small>'+esc(format(x.stamp))+'</small> '+esc(x.note)+'</li>').join("")+'</ol>';
function show(body,title=""){
  $("#main").innerHTML='<div class="wrap">'+(title?'<p class="crumb">'+a("home","Home")+' / '+esc(t(title))+'</p><h1>'+esc(t(title))+'</h1>':"")+body+'</div>';
}
function layout(page){
  $("#shell").innerHTML='<div class="utility"><div class="wrap"><strong>Academic Demonstration Portal — Not an Official Government Website.</strong><div class="flex"><a href="#main" id="skip">Skip to Main Content</a>'+
    a("access","Screen Reader Access")+button("A−",'id="smaller" aria-label="Decrease text size"',"")+button("A",'id="normal" aria-label="Reset text size"',"")+button("A+",'id="larger" aria-label="Increase text size"',"")+
    button("High contrast",'id="contrast" aria-pressed="'+document.documentElement.classList.contains("high")+'"',"")+
    '<select aria-label="Portal language" id="language"><option value="en">English</option><option value="mr">मराठी</option><option value="hi">हिन्दी</option></select></div></div></div>'+
    '<header class="branding"><div class="wrap"><a href="#home" aria-label="CertiSeva home"><img src="/assets/mark.svg" alt=""></a><div><strong>CertiSeva <span lang="mr">प्रमाणपत्र सेवा</span></strong><div>Online Domicile &amp; Income Certificate Services</div><small>Tehsil Office – Citizen Service Portal</small></div><div class="support flex">'+
    a("contact","Help and Support")+(session?a("dashboard","Dashboard","button")+button("Sign out",'id="logout"',""):"")+'</div></div></header>'+
    '<nav class="nav" aria-label="Main navigation"><div class="wrap">'+nav.map(([x,y])=>'<a href="#'+x+'"'+(x===page?' aria-current="page"':"")+'>'+esc(t(y))+'</a>').join("")+'</div></nav>';
  $("#footer").innerHTML='<div class="wrap"><nav class="flex" aria-label="Footer">'+[["about","About"],["policies","Privacy, Terms and Website Policies"],["access","Accessibility Statement"],["faq","Frequently Asked Questions"],["sitemap","Sitemap"],["contact","Contact Us"]].map(x=>a(...x)).join("")+
    '</nav><p>CertiSeva is an academic project developed for Software Engineering &amp; Project Management.</p><p>Last updated 03 December 2026</p></div>';
  $("#skip").onclick=e=>{e.preventDefault();$("#main").focus();$("#main").scrollIntoView();};
  $("#language").value=lang;
  $("#language").onchange=e=>{capture();setLanguage(e.target.value);if($("#wizard")&&draft){layout(page);wizard();}else render();};
  [["smaller","font-small"],["normal",""],["larger","font-large"]].forEach(([id,cls])=>$("#"+id).onclick=()=>{
    document.documentElement.classList.remove("font-small","font-large");if(cls)document.documentElement.classList.add(cls);
  });
  $("#contrast").onclick=e=>e.target.setAttribute("aria-pressed",document.documentElement.classList.toggle("high"));
  if($("#logout"))$("#logout").onclick=async()=>{try{await api("/logout","POST");}catch{}session=null;sessionStorage.removeItem("session");location.hash="home";};
}
const targets='<div class="targets"><div><strong>5,500</strong>Monthly demand</div><div><strong>6,160</strong>Monthly capacity</div><div><strong>7 working days</strong>Issuance target</div><div><strong>≤ 1 visit</strong>Physical visit target</div></div>';
const process='<ol><li>Register or sign in.</li><li>Select a certificate.</li><li>Enter applicant details.</li><li>Upload documents.</li><li>Complete simulated payment.</li><li>Talathi verification.</li><li>Tehsildar decision.</li><li>Download your issued PDF.</li></ol>';
const faq='<details><summary>Can a service centre apply for me?</summary><p>Yes. The operator records your consent and manages the application.</p></details><details><summary>Is any money collected?</summary><p>No. Payments are simulated.</p></details><details><summary>How do I verify a downloaded PDF?</summary><p>Enter the certificate number and upload the PDF in Verify Certificate.</p></details>';
const requirements=d=>["identity","address",d.kind==="domicile"?"residence":"income",...(d.kind==="income"&&d.self_employed?["declaration"]:[])];
const docs=k=>'<ul>'+requirements({kind:k,self_employed:true}).map(x=>'<li>'+esc(t(x))+(x==="declaration"?" (self-employed only)":"")+'</li>').join("")+'</ul>';
const descriptions={domicile:"Submit residence details and supporting evidence for tehsil review.",income:"Submit annual income details and supporting evidence for tehsil review."};
const services=()=>table(["Service","Description","Case-study target","Documents","Action"],kinds.map(k=>[a(k,titleOf(k)),descriptions[k],"7 working days",a("documents","Required Documents"),a("new/"+k,"Apply Online","button")]));
const login=()=>'<form id="auth">'+input("email","Email address","email","","required autocomplete=username")+input("password","Password","password","","required minlength=10 autocomplete=current-password")+
  '<div class="actions flex">'+button("Sign in")+a("recover","Forgot Password")+'</div>'+msg+'</form>';
function auth(mode){
  $("#auth").onsubmit=async e=>{
    e.preventDefault();
    try{
      const data=await api("/"+mode,"POST",Object.fromEntries(new FormData(e.target)));
      if(mode==="login"){
        session=data;sessionStorage.setItem("session",JSON.stringify(data));
        const dest=sessionStorage.getItem("afterLogin"); sessionStorage.removeItem("afterLogin");location.hash=dest||"dashboard";
      }else{e.target.reset();report("Save this one-time recovery code privately — "+data.recovery);}
    }catch(error){report(error.message,true);}
  };
}
function home(){
  show('<aside class="notice"><strong>Important notices</strong><p>Domicile and income services are available for demonstration. Prepare synthetic documents and keep your application reference and tracking code.</p></aside>'+
    '<div class="cols"><section class="panel welcome"><h1>Welcome to CertiSeva</h1><p>Apply for a domicile or income certificate, submit supporting documents, and follow your application through verification and approval.</p><div class="service-links">'+
    kinds.map(k=>'<article><h3>'+a(k,titleOf(k))+'</h3><p>'+descriptions[k]+'</p>'+a("new/"+k,"Apply Online")+'</article>').join("")+
    '</div><div class="link-row flex">'+a("documents","Required Documents")+a("procedure","How to Apply")+a("centres","Service Centres")+'</div></section>'+
    panel(session?"Dashboard":"Citizen Login",session?a("dashboard","Dashboard","button"):login()+'<div class="link-row flex">'+a("register","New User Registration")+a("login/centre","Service Centre Login")+a("login/officer","Officer Login")+'</div>')+'</div>'+
    panel("Available online services",services())+panel("Quick access",'<div class="tiles">'+[["new/domicile","Apply Online"],["track","Track Application"],["verify","Verify Certificate"],["dashboard","Download Certificate"],["documents","Required Documents"],["centres","Service Centre Assistance"]].map(x=>a(...x,"tile")).join("")+'</div>')+
    '<div class="split">'+panel("How to Apply",process)+panel("Required Documents",kinds.map(k=>'<h3>'+esc(t(titleOf(k)))+'</h3>'+docs(k)).join(""))+'</div>'+panel("Case-study service targets",targets)+panel("Frequently asked questions",faq)+panel("Help and support",a("contact","Contact Us")));
  if(!session)auth("login");
}
function publicPage(page,sub){
  if(page==="login"){show(panel(sub==="officer"?"Officer Login":sub==="centre"?"Service Centre Login":"Citizen Login",login(),"compact"),"Sign in");return auth("login");}
  if(["register","recover"].includes(page)){
    const title=page==="register"?"New User Registration":"Forgot Password";
    show(panel(title,'<p>'+(page==="register"?"Use synthetic details. Save the recovery code shown after registration.":"Enter your one-time recovery code and new password.")+'</p><form id="auth">'+input("email","Email address","email")+
      input("password","Password","password","","required minlength=10")+(page==="recover"?input("code","Recovery code"):"")+'<div class="actions">'+button("Submit")+'</div>'+msg+'</form>',"compact"),title);return auth(page);
  }
  if(kinds.includes(page)){
    show(panel("Service overview",'<p>'+descriptions[page]+'</p><p>'+ (page==="domicile"?"Academic eligibility threshold: "+policy.minResidence+" completed residence years.":"Enter nonnegative whole rupees. A high income alone does not make the applicant ineligible.")+
      '</p><p>Simulated fee ₹'+policy.fee+'. Case-study target of seven working days. A Talathi verifies and the Tehsildar decides.</p>'+a("new/"+page,"Apply Online","button"))+panel("Required Documents",docs(page))+panel("How to Apply",process)+panel("Frequently asked questions",faq),titleOf(page));return;
  }
  if(page==="track"||page==="verify")return lookup(page);
  const [title,body]={
    services:["Online Services",services()],documents:["Required Documents",kinds.map(k=>'<h3>'+esc(t(titleOf(k)))+'</h3>'+docs(k)).join("")+"<p>Upload synthetic PDF, PNG or JPEG documents no larger than 5 MiB.</p>"],
    about:["About","<p>CertiSeva demonstrates online processing for Tehsil Office certificates in Case Study 138.</p>"+targets],
    procedure:["How to Apply",process],centres:["Service Centres","<p>Operators record consent, apply on behalf of an applicant and provide the acknowledgement and tracking code.</p>"+a("login/centre","Service Centre Login","button")],
    contact:["Contact Us","<p>For academic demonstration support, contact the presenter through your course channel.</p>"+a("faq","Frequently Asked Questions")],
    access:["Accessibility Statement","<p>Use Tab to move through controls, Enter to activate links, and the skip link to reach the main content. The utility bar provides text scaling, contrast and language options.</p>"],
    policies:["Website Policies","<p>Use synthetic data only. The local database retains submissions, evidence, payments and audit records. A browser session token expires after eight hours or on sign-out.</p>"],
    faq:["Frequently Asked Questions",faq],sitemap:["Sitemap","<ul>"+nav.map(x=>"<li>"+a(...x)+"</li>").join("")+"</ul>"]
  }[page]||["Page unavailable",a("home","Home")];
  show(panel(title,body),title);
}
function lookup(page){
  const verify=page==="verify",title=verify?"Verify Certificate":"Track Application";
  const cert=new URLSearchParams(location.search).get("certificate")||"";
  show(panel(title,'<form id="lookup">'+(verify?input("number","Certificate number","text",cert)+input("file","Original PDF for integrity check (optional)","file","","accept=.pdf"):
    input("ref","Application reference")+input("code","Tracking code"))+'<div class="actions">'+button(title)+'</div>'+msg+'</form><div id="results"></div>',"compact"),title);
  $("#lookup").onsubmit=async e=>{
    e.preventDefault();$("#results").replaceChildren();
    const data=new FormData(e.target);
    try{
      if(verify){
        const number=data.get("number").trim();data.delete("number");if(!data.get("file").size)data.delete("file");
        const result=await api("/verify/"+encodeURIComponent(number),"POST",data);
        report(result.valid?"Valid demonstration signature.":"Failed integrity verification.",!result.valid);
        $("#results").textContent=t(titleOf(result.kind))+" · "+format(result.issued)+" · "+(result.scope==="stored_pdf"?"Stored PDF checked":"Uploaded PDF checked");
      }else{
        const result=await api("/track","POST",Object.fromEntries(data));report(t(titleOf(result.kind))+" · "+t(result.state));
        $("#results").innerHTML='<p>Submitted '+esc(format(result.submitted))+' · Updated '+esc(format(result.updated))+'</p>'+
          '<p>'+(["Issued","Correction Required"].includes(result.state)?"Sign in or contact your service centre for the next action.":"Check this page for progress.")+'</p>'+timeline(result.timeline);
      }
    }catch(error){report(error.message,true);}
  };
}


const appPath=ref=>"/applications/"+encodeURIComponent(ref);
const actions=(ref,action,note="",checked=false)=>api(appPath(ref)+"/actions","POST",{action,note,checked});
const download=(path,label)=>button(label,'type="button" data-download="'+esc(path)+'"',"");
function downloads(){
  document.querySelectorAll("[data-download]").forEach(el=>el.onclick=async()=>{try{await api(el.dataset.download,"GET",null,true);}catch(e){report(e.message,true);}});
}
const steps=["Applicant Details","Address Details","Certificate Details","Supporting Documents","Declaration and Preview","Demonstration Payment","Acknowledgement"];
function capture(){
  if(!draft||!$("#wizard"))return;
  const data=new FormData($("#wizard"));
  ["name","address","village"].forEach(k=>{if(typeof data.get(k)==="string")draft.details[k]=data.get(k).trim();});
  ["residence","income"].forEach(k=>{if(typeof data.get(k)==="string")draft.details[k]=data.get(k)===""?null:Number(data.get(k));});
  ["self_employed","declaration","consent"].forEach(k=>{if($("#wizard").elements[k])draft.details[k]=data.has(k);});
}
function summary(d){
  return table(["Field","Value"],[["Full name",d.name],["Address",d.address],["Village or ward",d.village],
    [d.kind==="domicile"?"Completed residence years":"Annual income in whole rupees",d.kind==="domicile"?d.residence:d.income]].map(([k,v])=>[esc(t(k)),esc(v)]));
}
function codes(ref){
  const code=sessionStorage.getItem("tracking:"+session.email+":"+ref);
  return '<p><strong>'+esc(t("Application reference"))+'</strong> '+esc(ref)+'</p>'+
    (code?'<p><strong>'+esc(t("Tracking code"))+'</strong> <code>'+esc(code)+'</code></p><p>Keep the tracking code private.</p>':"");
}
async function save(){
  if(!draft.ref){
    const result=await api("/applications","POST",draft.details);
    draft.ref=result.ref;sessionStorage.setItem("tracking:"+session.email+":"+result.ref,result.trackingCode);
  }else await api(appPath(draft.ref),"PUT",draft.details);
}
function wizard(){
  const w=draft,d=w.details,i=w.step, path=appPath(w.ref||"");
  const range=n=>'required min=0 step=1 max='+n;
  const fields=[
    input("name","Full name","text",d.name,"required minlength=2 maxlength=160")+(session.role==="centre"?check("consent","Applicant consent recorded",d.consent):""),
    input("address","Address","text",d.address,"required minlength=2 maxlength=160")+input("village","Village or ward","text",d.village,"required minlength=2 maxlength=160"),
    d.kind==="domicile"?input("residence","Completed residence years","number",d.residence,range(policy.maxResidence)):input("income","Annual income in whole rupees","number",d.income,range(policy.maxIncome))+check("self_employed","Self-employed",d.self_employed),
    requirements(d).map(k=>input(k,k,"file","","accept=.pdf,.png,.jpg,.jpeg")+'<small>'+(w.docs.includes(k)?"Uploaded":"Choose a synthetic PDF, PNG or JPEG up to 5 MiB.")+'</small>').join(""),
    summary(d)+check("declaration","I declare these details are accurate",d.declaration),
    '<p>Simulated gateway. Demonstration fee ₹'+policy.fee+'.</p><label for="outcome">Simulated outcome</label><select id="outcome"><option value="success">Success</option><option value="pending">Pending</option><option value="failed">Failure</option></select>',
    '<p>Application submitted.</p>'+codes(w.ref)+download(path+"/receipt","Download acknowledgement")+a("dashboard","Dashboard","button")
  ];
  show('<ol class="stepper">'+steps.map((s,n)=>'<li'+(i===n?' aria-current="step"':"")+'>'+(n+1)+'. '+esc(t(s))+'</li>').join("")+'</ol>'+
    panel(steps[i],'<form id="wizard">'+fields[i]+'<div class="actions flex">'+(i>0&&i<5?button("Previous",'id="prev" type="button"',""):"")+
    (i<5?button("Save Draft",'id="save" type="button"',""):"")+(i<6?button(i>=4?"Submit":"Save and Continue"):"")+'</div>'+msg+'</form>'),titleOf(d.kind));
  if($("#prev"))$("#prev").onclick=()=>{capture();w.step--;wizard();};
  if($("#save"))$("#save").onclick=async()=>{capture();try{await save();report("Draft saved · "+w.ref);}catch(e){report(e.message,true);}};
  $("#wizard").onsubmit=async e=>{
    e.preventDefault();capture();
    try{
      if(i===5){
        const outcome=$("#outcome").value;
        if(w.payment?.outcome!==outcome)w.payment={outcome,key:crypto.randomUUID()};
        const result=await api(path+"/payments","POST",w.payment);
        if(result.outcome==="success"){w.step=6;return wizard();}
        w.payment=null;return report(result.outcome==="pending"?"Payment pending. Start another attempt when ready.":"Payment failed. You may retry.",result.outcome==="failed");
      }
      if(i===2)await save();
      if(i===3){
        await save();
        for(const k of requirements(d)){
          const file=e.target.elements[k].files[0];if(!file)continue;
          const form=new FormData();form.append("file",file);await api(appPath(w.ref)+"/documents/"+k,"PUT",form);
          if(!w.docs.includes(k))w.docs.push(k);
        }
      }
      if(i===4){await save();await actions(w.ref,w.correction?"resubmit":"begin_payment");if(w.correction){w.step=6;return wizard();}}
      w.step++;wizard();
    }catch(error){report(error.message,true);}
  };
  downloads();
}
const assign={
  talathi:{Submitted:[["start","Start verification"]],"Under Verification":[["verify","Verify eligibility"],["correct","Request correction"],["recommend_reject","Recommend rejection"]],Verified:[["forward","Forward to Tehsildar"]]},
  tehsildar:{"Pending Approval":[["approve","Approve"],["reject","Reject"]],Approved:[["issue","Sign and issue"]],"Signature Pending":[["issue","Retry signature"]]}
};
const roleNames={citizen:"Citizen",centre:"Service Centre",talathi:"Talathi",tehsildar:"Tehsildar",admin:"District Collector"};
const isApplicant=()=>["citizen","centre"].includes(session.role);
async function casePage(ref){
  const path=appPath(ref),r=await api(path);
  const edit=isApplicant()&&["Draft","Correction Required","Payment Pending"].includes(r.state);
  const allowed=(assign[session.role]?.[r.state]||[]).filter(([x])=>x!=="approve"||r.recommendation==="eligible");
  show('<div class="split">'+panel(titleOf(r.details.kind),codes(ref)+pill(r.state)+summary(r.details)+
    (r.comment?'<p>Latest remarks — '+esc(r.comment)+'</p>':"")+(r.recommendation?'<p>Talathi recommendation — '+esc(r.recommendation)+'</p>':"")+
    (edit?button(r.state==="Payment Pending"?"Resume payment":"Continue application",'id="continue"'):""))+
    panel("Supporting Documents",'<ul>'+r.required.map(x=>'<li>'+esc(t(x))+' '+(r.documents.some(y=>y.kind===x)?download(path+"/documents/"+x,"Download"):"Missing")+'</li>').join("")+'</ul>')+'</div>'+
    (allowed.length?panel("Officer action",'<form id="decision"><label for="note">Remarks or reason</label><textarea id="note" name="note" maxlength="800"></textarea>'+
      (r.state==="Under Verification"?check("checked","I reviewed the documents, details and eligibility"):"")+'<div class="actions flex">'+
      allowed.map(([x,y])=>button(y,'name="action" value="'+x+'"')).join("")+'</div></form>'):"")+panel("Application timeline",timeline(r.timeline))+
    (r.receipt?download(path+"/receipt","Download acknowledgement"):"")+(r.certificate?download(path+"/certificate","Download signed PDF"):"")+msg,"Application details");
  if(edit)$("#continue").onclick=()=>{draft={ref,details:r.details,step:r.state==="Payment Pending"?5:0,correction:r.state==="Correction Required",docs:r.documents.map(x=>x.kind)};wizard();};
  if(allowed.length)$("#decision").onsubmit=async e=>{
    e.preventDefault();const action=e.submitter.value;
    if(["approve","reject","issue"].includes(action)&&!confirm("Confirm "+e.submitter.textContent+"?"))return;
    const form=new FormData(e.target);
    try{await actions(ref,action,form.get("note"),form.has("checked"));await casePage(ref);}catch(error){report(error.message,true);}
  };
  downloads();
}
function adminPanels(info,rows){
  return panel("Demonstration operations",table(["Certificate type","Total"],kinds.map(k=>[esc(t(titleOf(k))),rows.filter(r=>r.kind===k).length]))+
    '<p>Beyond seven working days: '+info.overdue.length+'</p>'+download("/admin/report","Export operations CSV"))+
    panel("Verification workload",table(["Talathi","Assigned cases"],info.users.filter(x=>x.role==="talathi").map(x=>[esc(x.email),rows.filter(r=>r.assigned===x.id).length]))+
      '<h3>Case-study planning figures</h3>'+targets)+
    panel("User and role management",table(["Account","Role","Status","Action"],info.users.map(u=>[esc(u.email),esc(roleNames[u.role]),u.active?"Active":"Inactive",
      u.email===session.email?"Current account":button(u.active?"Deactivate":"Activate",'data-user="'+u.id+'" data-active="'+(u.active?0:1)+'"',"")]))+
      '<form id="staff">'+input("email","Email address","email")+input("password","Password","password","","required minlength=10")+
      '<label for="role">Role</label><select id="role" name="role">'+Object.entries(roleNames).filter(([k])=>k!=="citizen").map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join("")+
      '</select><div class="actions">'+button("Create staff account")+'</div></form>')+
    panel("Recent audit entries",table(["Time","Reference","Action","State"],info.audit.map(x=>[esc(x.stamp),esc(x.ref||"—"),esc(x.action),esc(x.state||"—")])));
}
async function dashboard(){
  const rows=await api("/applications"),info=session.role==="admin"?await api("/admin"):null;
  const states=[...new Set(rows.map(r=>r.state))];
  show(panel(roleNames[session.role]+" workspace",'<div class="actions flex">'+(isApplicant()?kinds.map(k=>a("new/"+k,"Apply for "+titleOf(k),"button")).join(""):"")+a("profile","My Profile")+'</div>'+
    '<div class="targets">'+[["Applications",rows.length],["Pending corrections",rows.filter(x=>x.state==="Correction Required").length],["Issued",rows.filter(x=>x.state==="Issued").length],["Rejected",rows.filter(x=>x.state==="Rejected").length]].map(([label,n])=>'<div><strong>'+n+'</strong>'+label+'</div>').join("")+'</div>')+
    panel("Application register",'<div class="inline"><label>Search<input id="filter" type="search" placeholder="Reference or applicant"></label><label>Status<select id="state"><option value="">All statuses</option>'+
    states.map(x=>'<option value="'+esc(x)+'">'+esc(t(x))+'</option>').join("")+'</select></label></div><div id="records"></div><div id="pages" class="actions flex"></div>')+
    (isApplicant()?panel("Notifications",'<ul>'+rows.filter(x=>["Correction Required","Rejected","Issued"].includes(x.state)).map(x=>'<li>'+a("case/"+x.ref,x.ref)+' · '+pill(x.state)+'</li>').join("")+
      (!rows.some(x=>["Correction Required","Rejected","Issued"].includes(x.state))?"<li>No notifications.</li>":"")+'</ul>'):"")+(info?adminPanels(info,rows):"")+msg,"Dashboard");
  let page=0;
  function records(reset=false){
    if(reset)page=0;
    const q=$("#filter").value.toLowerCase(),state=$("#state").value;
    const matches=rows.filter(r=>(r.ref+" "+r.name).toLowerCase().includes(q)&&(!state||r.state===state));
    $("#records").innerHTML=table(["Reference","Applicant","Certificate","Status","Submitted","Working days","Action"],matches.slice(page*10,page*10+10).map(x=>[
      esc(x.ref),esc(x.name),esc(t(titleOf(x.kind))),pill(x.state),esc(format(x.submitted)),esc(x.issued_days??x.age??"—"),a("case/"+x.ref,"Open")]));
    $("#pages").innerHTML=button("Previous",'id="back" '+(!page?"disabled":""),"")+'<span>Page '+(page+1)+' of '+Math.max(1,Math.ceil(matches.length/10))+'</span>'+button("Next",'id="next" '+((page+1)*10>=matches.length?"disabled":""),"");
    $("#back").onclick=()=>{page--;records();};$("#next").onclick=()=>{page++;records();};
  }
  $("#filter").oninput=()=>records(true);$("#state").onchange=()=>records(true);records();downloads();
  if(!info)return;
  $("#staff").onsubmit=async e=>{e.preventDefault();try{
    const result=await api("/admin/users","POST",Object.fromEntries(new FormData(e.target)));await dashboard();report("Save this staff recovery code privately — "+result.recovery);
  }catch(error){report(error.message,true);}};
  document.querySelectorAll("[data-user]").forEach(el=>el.onclick=async()=>{try{await api("/admin/users/"+el.dataset.user,"PATCH",{active:el.dataset.active==="1"});await dashboard();}catch(e){report(e.message,true);}});
}
async function render(){
  const [page,sub]=(location.hash.slice(1)||"home").split("/");
  layout(page);
  try{
    if(["dashboard","case","new","profile"].includes(page)&&!session){
      sessionStorage.setItem("afterLogin",location.hash.slice(1));return publicPage("login");
    }
    if(page==="home")return home();
    if(page==="dashboard")return await dashboard();
    if(page==="case")return await casePage(sub);
    if(page==="profile")return show(panel("My Profile","<p>"+esc(session.email)+"</p><p>"+esc(roleNames[session.role])+"</p>"+a("dashboard","Dashboard")),"My Profile");
    if(page==="new"){
      if(!isApplicant())return show(panel("Apply Online","<p>Use a citizen or service centre account.</p>"));
      if(!draft)draft={step:0,docs:[],details:{kind:sub==="income"?"income":"domicile",name:"",address:"",village:"",residence:null,income:null,self_employed:false,declaration:false,consent:false}};
      return wizard();
    }
    publicPage(page,sub);
  }catch(e){show(panel("Request unavailable",msg));report(e.message,true);}
}
window.addEventListener("hashchange",()=>{draft=null;render();});
api("/policy").then(value=>{policy=value;}).catch(()=>{}).finally(render);

