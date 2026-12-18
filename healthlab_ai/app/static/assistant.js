(() => {
    const byId = id => document.getElementById(id);
    const panel = byId("assistant-window"), toggle = byId("assistant-toggle");
    const input = byId("assistant-input"), messages = byId("assistant-messages");
    const send = byId("assistant-send"), form = byId("assistant-form");
    let busy = false, previousTopic = "";
    const welcome = "سلام! من دستیار HealthLab هستم. درباره شاخص‌های آزمایش خون از من سؤال کن.";
    function open(value) {
        panel.hidden = !value;
        toggle.setAttribute("aria-expanded", String(value));
        if (value) input.focus();
        else toggle.focus();
    }
    toggle.onclick = () => open(panel.hidden);
    byId("assistant-close").onclick = () => open(false);
    panel.addEventListener("keydown", e => { if (e.key === "Escape") open(false); });
    function addMessage(text, type, source="") {
        const node = document.createElement("div");
        node.className = "assistant-message " + type;
        node.textContent = text;
        if (source.startsWith("https://medlineplus.gov/")) {
            const link = document.createElement("a");
            link.href=source; link.target="_blank"; link.rel="noopener noreferrer";
            link.textContent="مشاهده منبع علمی ↗";
            node.append(link);
        }
        messages.append(node);
        messages.scrollTop=messages.scrollHeight;
        return node;
    }
    function setBusy(value) {
        busy=value; send.disabled=value; byId("assistant-reset").disabled=value;
        panel.querySelectorAll(".assistant-suggestions button").forEach(b=>b.disabled=value);
    }
    async function sendMessage(text) {
        text=text.trim();
        if (!text || busy) return;
        setBusy(true); addMessage(text,"user"); input.value="";
        const loading=addMessage("در حال بررسی سؤال شما…","bot");
        try {
            const response=await fetch("/api/chat",{
                method:"POST", headers:{"Content-Type":"application/json"},
                body:JSON.stringify({message:text,previous_topic:previousTopic})
            });
            if (!response.ok) throw Error("Chat request failed");
            const data=await response.json();
            loading.remove();
            previousTopic= ["unknown","urgent","greeting"].includes(data.topic) ? "" : data.topic;
            addMessage(data.answer,"bot",data.source||"");
        } catch(e) {
            loading.remove();
            addMessage("ارتباط با دستیار برقرار نشد. دوباره تلاش کن.","bot");
        } finally {setBusy(false);if(!panel.hidden)input.focus();}
    }
    form.addEventListener("submit", e=>{e.preventDefault();sendMessage(input.value);});
    panel.querySelectorAll("[data-question]").forEach(b=>b.onclick=()=>sendMessage(b.dataset.question));
    byId("assistant-reset").onclick=()=>{if(busy)return;previousTopic="";messages.replaceChildren();addMessage(welcome,"bot");input.value="";input.focus();};
    byId("assistant-report").onclick=()=>{
        if (busy) return;
        addMessage("خلاصه آخرین گزارش من","user");
        const report=window.healthLabReport;
        if(!Array.isArray(report)||!report.length){
            addMessage("هنوز گزارش تأییدشده‌ای در این صفحه وجود ندارد. ابتدا آزمایش را تحلیل کن.","bot");
            return;
        }
        const abnormal=report.filter(r=>r.status==="high"||r.status==="low");
        let answer="در آخرین گزارش "+report.length+" شاخص بررسی شد؛ "+abnormal.length+" مورد خارج از بازه مورد استفاده است.\n\n";
        for(const r of abnormal){
            answer+=r.name+" ("+r.code+"): "+r.value+" "+r.unit+" — "+(r.status==="high"?"بالا":"پایین")+"\n";
        }
        if(report.some(r=>r.range_source!=="lab"))answer+="\nحداقل یک بازه نمونه آموزشی است؛ بازه واقعی آزمایشگاه را بررسی کن.";
        answer+="\nاین نتیجه تشخیص بیماری نیست و در محدوده بودن نیز سلامت را تضمین نمی‌کند.";
        addMessage(answer,"bot","https://medlineplus.gov/lab-tests/how-to-understand-your-lab-results/");
    };
    addMessage(welcome,"bot");
})();
