const $ = s => document.querySelector(s);
let markers = [], entries = [], ocrCandidates = [];
const fa = n => new Intl.NumberFormat('fa-IR').format(n);
function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),2800)}
async function loadMarkers(){try{markers=await (await fetch("/api/markers")).json();$("#markerSelect").innerHTML='<option value="">انتخاب شاخص...</option>'+markers.map(m=>`<option value="${m.code}">${m.name} (${m.code})</option>`).join("");}catch{toast("ارتباط با سرور برقرار نشد.")}}
$("#markerSelect").addEventListener("change",()=>{const m=markers.find(x=>x.code===$("#markerSelect").value);$("#markerUnit").value=m?.unit||"";$("#markerLow").placeholder=m?m.low:"پیش‌فرض نمونه";$("#markerHigh").placeholder=m?m.high:"پیش‌فرض نمونه"});
function renderEntries(){window.healthLabReport=[];$("#results").hidden=true;const body=$("#entries");if(!entries.length){body.innerHTML='<tr class="empty"><td colspan="5">هنوز شاخصی اضافه نشده است.</td></tr>'}else{body.innerHTML=entries.map((e,i)=>{const m=markers.find(x=>x.code===e.code);return `<tr><td>${m?.name||e.code} <small>(${e.code})</small></td><td>${e.value}</td><td>${e.unit||m?.unit||"—"}</td><td>${e.low??m?.low} تا ${e.high??m?.high}</td><td><button class="remove" data-remove="${i}">حذف</button></td></tr>`}).join("")}$("#entryCount").textContent=fa(entries.length)+" شاخص ثبت شده";body.querySelectorAll("[data-remove]").forEach(b=>b.onclick=()=>{entries.splice(+b.dataset.remove,1);renderEntries()})}
$("#addBtn").onclick=()=>{const code=$("#markerSelect").value,value=$("#markerValue").value;if(!code||value===""){toast("شاخص و مقدار نتیجه را وارد کن.");return}const m=markers.find(x=>x.code===code);if(entries.some(e=>e.code===code)){toast("این شاخص قبلاً اضافه شده است.");return}const low=$("#markerLow").value,high=$("#markerHigh").value;if((low==="")!==(high==="")){toast("هر دو حد بازه را وارد کن یا هر دو را خالی بگذار.");return}if((low!==""&&high!==""&&+low>=+high)){toast("حد پایین باید کمتر از حد بالا باشد.");return}entries.push({code,value:+value,unit:$("#markerUnit").value, ...(low!==""?{low:+low}:{}),...(high!==""?{high:+high}:{})});$("#markerValue").value="";$("#markerLow").value="";$("#markerHigh").value="";$("#markerSelect").value="";$("#markerUnit").value="";renderEntries()};
async function analyzeValues(values,btn,source){
  if(!values.length){toast("ابتدا حداقل یک شاخص انتخاب کن.");return;}
  window.healthLabReport=[];
  const original=btn.innerHTML;
  btn.disabled=true;btn.textContent="در حال بررسی...";
  $("#results").hidden=true;
  try{
    const r=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({values})});
    const data=await r.json();
    if(!r.ok)throw Error(typeof data.detail==="string"?data.detail:"خطا در تحلیل");
    showResults(data,source);
  }catch(e){toast(e.message||"ارتباط با سرور برقرار نشد.");}
  finally{btn.innerHTML=original;btn.disabled=source==="ocr"?!$("#ocrConfirm").checked:false;}
}
$("#analyzeBtn").onclick=()=>analyzeValues(entries,$("#analyzeBtn"),"manual");
function showResults(data,source){window.healthLabReport=data.results;$("#results").hidden=false;$("#summary").textContent=(source==="ocr"?"تحلیل تصویر • ":"تحلیل ورود دستی • ")+data.summary;$("#resultList").innerHTML=data.results.map(r=>`<article class="result-card"><div class="result-card-top"><h4>${r.name} <small>(${r.code})</small></h4><span class="status ${r.status}">${r.label}</span></div><div class="value-line"><b>${r.value}</b><span>${r.unit}</span></div><div class="range">بازه ${r.range_source==="lab"?"واردشده از برگه":"نمونه آموزشی"}: ${r.low} تا ${r.high} ${r.unit}</div><p>${r.tip}</p></article>`).join("");$("#results").scrollIntoView({behavior:"smooth",block:"start"})}
$("#clearResults").onclick=()=>{window.healthLabReport=[];$("#results").hidden=true;entries=[];renderEntries()};
document.querySelectorAll(".tab").forEach(t=>t.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===t));$("#manualPanel").classList.toggle("active",t.dataset.tab==="manual");$("#uploadPanel").classList.toggle("active",t.dataset.tab==="upload")});
$("#chooseFile").onclick=()=>$("#imageInput").click();
function invalidateOcr(){
  window.healthLabReport=[];
  $("#ocrConfirm").checked=false;
  $("#useOcr").disabled=true;
  $("#results").hidden=true;
}
function renderOcr(){
  const target=$("#ocrCandidates");target.replaceChildren();
  if(!ocrCandidates.length){
    const warning=document.createElement("div");warning.className="ocr-empty";
    warning.textContent="شاخص قابل تحلیل پیدا نشد. تصویر واضح‌تر بارگذاری کن یا از ورود دستی استفاده کن.";
    target.append(warning);$("#ocrConfirm").disabled=true;return;
  }
  $("#ocrConfirm").disabled=false;
  ocrCandidates.forEach((c,i)=>{
    const m=markers.find(x=>x.code===c.code);
    if(!m)return;
    const row=document.createElement("article");row.className="ocr-review-row";
    // Only the known database fields and numeric OCR data enter HTML.
    row.innerHTML=`<label class="ocr-review-title"><input type="checkbox" checked data-ocr="${i}"><span>${m.name} (${m.code})</span></label>
      <div class="ocr-fields">
      <div class="field"><label for="ocr-v-${i}">مقدار نتیجه</label><input id="ocr-v-${i}" type="number" min="0" step="any" value="${c.value}"></div>
      <div class="field"><label for="ocr-u-${i}">واحد مورد انتظار</label><input id="ocr-u-${i}" value="${m.unit}" readonly></div>
      <div class="field"><label for="ocr-l-${i}">حد پایین برگه</label><input id="ocr-l-${i}" type="number" min="0" step="any" value="${c.low??""}" placeholder="نمونه: ${m.low}"></div>
      <div class="field"><label for="ocr-h-${i}">حد بالای برگه</label><input id="ocr-h-${i}" type="number" min="0" step="any" value="${c.high??""}" placeholder="نمونه: ${m.high}"></div></div>`;
    const raw=document.createElement("small");raw.className="ocr-raw";raw.textContent=c.line||"";row.append(raw);
    target.append(row);
  });
}
$("#ocrCandidates").addEventListener("input",invalidateOcr);
$("#ocrConfirm").onchange=()=>{$("#useOcr").disabled=!$("#ocrConfirm").checked;};
async function prepareImageForUpload(file){
  if(!("createImageBitmap" in window))return file;
  const bitmap=await createImageBitmap(file,{imageOrientation:"from-image"});
  const maxEdge=2200;
  const scale=Math.min(1,maxEdge/Math.max(bitmap.width,bitmap.height));
  if(file.size<=1.8*1024*1024&&scale===1){bitmap.close?.();return file;}
  const width=Math.max(1,Math.round(bitmap.width*scale));
  const height=Math.max(1,Math.round(bitmap.height*scale));
  const canvas=document.createElement("canvas");canvas.width=width;canvas.height=height;
  const ctx=canvas.getContext("2d",{alpha:false});
  ctx.fillStyle="#fff";ctx.fillRect(0,0,width,height);ctx.drawImage(bitmap,0,0,width,height);bitmap.close?.();
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",0.92));
  if(!blob)return file;
  return new File([blob],file.name.replace(/\.[^.]+$/,"" )+".jpg",{type:"image/jpeg",lastModified:Date.now()});
}
function uploadOcrImage(file){
  return new Promise((resolve,reject)=>{
    const fd=new FormData();fd.append("file",file,file.name);
    const xhr=new XMLHttpRequest();xhr.open("POST","/api/ocr");xhr.responseType="json";
    xhr.upload.onprogress=e=>{if(e.lengthComputable){const pct=Math.round(e.loaded/e.total*100);$("#chooseFile").textContent=pct>=100?"تصویر ارسال شد؛ در حال خواندن...":`در حال ارسال تصویر ${pct}٪`;}};
    xhr.onload=()=>{const data=xhr.response||{};if(xhr.status>=200&&xhr.status<300)resolve(data);else reject(Error(data.detail||"آپلود یا خواندن تصویر ناموفق بود."));};
    xhr.onerror=()=>reject(Error("ارتباط با سرور برقرار نشد."));
    xhr.ontimeout=()=>reject(Error("زمان انتظار برای خواندن تصویر تمام شد."));xhr.timeout=45000;xhr.send(fd);
  });
}
$("#imageInput").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  invalidateOcr();$("#ocrResult").hidden=true;ocrCandidates=[];$("#ocrText").textContent="";$("#ocrCandidates").replaceChildren();
  if(!f.type.startsWith("image/")){toast("لطفاً یک فایل تصویری انتخاب کن.");e.target.value="";return;}
  if(f.size>8*1024*1024){toast("حجم تصویر بیشتر از ۸ مگابایت است.");e.target.value="";return;}
  $("#fileName").textContent=f.name;$("#chooseFile").disabled=true;$("#chooseFile").textContent="در حال آماده‌سازی تصویر...";
  try{
    if(!markers.length)await loadMarkers();if(!markers.length)throw Error("فهرست شاخص‌ها دریافت نشد.");
    const uploadFile=await prepareImageForUpload(f);
    const savedPct=Math.max(0,Math.round((1-uploadFile.size/f.size)*100));
    $("#chooseFile").textContent=uploadFile.size<f.size?`در حال ارسال تصویر (٪${savedPct} کاهش حجم)...`:"در حال ارسال تصویر...";
    const data=await uploadOcrImage(uploadFile);
    $("#ocrResult").hidden=false;$("#ocrText").textContent=data.text||"متنی استخراج نشد.";
    ocrCandidates=(data.candidates||[]).filter(c=>markers.some(m=>m.code===c.code));
    renderOcr();toast(ocrCandidates.length?"تصویر خوانده شد؛ مقادیر را تأیید و تحلیل کن.":"متن خوانده شد اما شاخص قابل تحلیل پیدا نشد.");
  }catch(err){toast(err.message||"OCR در دسترس نیست.");}
  finally{$("#chooseFile").disabled=false;$("#chooseFile").textContent="انتخاب تصویر";e.target.value="";}
};

$("#useOcr").onclick=async()=>{
  if(!$("#ocrConfirm").checked)return;
  const values=[];const seen=new Set();
  for(const ch of $("#ocrCandidates").querySelectorAll("[data-ocr]:checked")){
    const i=+ch.dataset.ocr,c=ocrCandidates[i],m=markers.find(x=>x.code===c.code);
    const v=$(`#ocr-v-${i}`).value,l=$(`#ocr-l-${i}`).value,h=$(`#ocr-h-${i}`).value;
    if(v===""||!Number.isFinite(+v)||+v<0){toast("مقدار "+c.code+" معتبر نیست.");return;}
    if((l==="")!==(h==="")){toast("هر دو حد بازه را وارد کن یا هر دو را خالی بگذار.");return;}
    if(l!==""&&(!Number.isFinite(+l)||!Number.isFinite(+h)||+l<0||+l>=+h)){toast("بازه مرجع "+c.code+" معتبر نیست.");return;}
    if(seen.has(c.code)){toast("برای "+c.code+" فقط یک ردیف انتخاب کن.");return;}
    seen.add(c.code);values.push({code:c.code,value:+v,unit:m.unit,...(l!==""?{low:+l,high:+h}:{})});
  }
  await analyzeValues(values,$("#useOcr"),"ocr");
};
const zone=$("#dropZone");zone.addEventListener("dragover",e=>{e.preventDefault();zone.style.background="#eaf8f4"});zone.addEventListener("dragleave",()=>zone.style.background="");zone.addEventListener("drop",e=>{e.preventDefault();zone.style.background="";const f=e.dataTransfer.files[0];if(f&&!$("#chooseFile").disabled){const dt=new DataTransfer();dt.items.add(f);$("#imageInput").files=dt.files;$("#imageInput").dispatchEvent(new Event("change"))}});
loadMarkers();renderEntries();