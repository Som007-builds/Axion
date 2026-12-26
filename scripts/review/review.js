"use strict";
const $ = id => document.getElementById(id);
const paper = JSON.parse($("paper").textContent);
const pages = paper.pages;
const fields = ["claim", "query", "context", "revision", "why", "next"];
const choices = [...document.querySelectorAll('[name="decision"]')];
const choice = () => choices.find(input => input.checked)?.value || "";
let current = 0, passage = null, zoom = 100, reading = false, pins = [], dirty = false;
let timer;
const mobile = () => matchMedia("(max-width:820px)").matches;
// Rejoin print line breaks in previews only. Keep exported evidence verbatim.
const tidy = value => value.replace(/(\p{Ll})-\n(?=\p{Ll})/gu, "$1").replace(/\s+/gu, " ").trim();
const shorten = (text, n) => text.length > n ? text.slice(0,n) + "…" : text;
const terms = text => text.normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
const skip = new Set("a an the of on is how did were in by at to for and what which with does this are".split(" "));
const same = ([p,i], page, index) => p === page && i === index;
const pinned = (page, index) => pins.some(pin => same(pin,page,index));

function notify(message) {
  $("message").textContent = message;
  $("message").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => $("message").hidden = true, 4200);
}

function button(text, click, parent) {
  const el = document.createElement("button");
  el.type = "button";
  el.textContent = text;
  el.onclick = click;
  parent.append(el);
  return el;
}

function step(decision) {
  $("searchPanel").hidden = decision;
  $("decisionPanel").hidden = !decision;
  $("find").setAttribute("aria-pressed", String(!decision));
  $("decide").setAttribute("aria-pressed", String(decision));
  $("validation").textContent = "";
  $("claim").closest("section").scrollTop = 0;
  if (mobile()) $("claim").scrollIntoView({block:"start"});
}

function updateButtons() {
  $("pin").textContent = pinned(current,passage) ? "Pinned" : passage === null ? "Pin page" : "Pin passage";
  $("pin").disabled = pinned(current,passage);
  $("pagePin").hidden = passage === null;
  $("pagePin").disabled = pinned(current,null);
  $("pagePin").textContent = pinned(current,null) ? "Page pinned" : "Pin whole page";
  $("review").textContent = pins.length ? "Review " + pins.length + " pinned" : "My decision";
  $("count").textContent = pins.length ? "(" + pins.length + ")" : "";
}

function draw() {
  const page = pages[current], reader = $("reader"), sheet = $("sheet");
  $("number").value = current+1;
  $("back").disabled = !current;
  $("forward").disabled = current === pages.length-1;
  $("out").disabled = zoom === 75;
  $("in").disabled = zoom === 250;
  $("fit").textContent = zoom+"%";
  $("textMode").textContent = reading ? "View PDF" : "Read text";
  sheet.classList.toggle("text",reading);
  sheet.style.width = reading ? "100%" : zoom+"%";
  sheet.style.fontSize = zoom+"%";
  sheet.replaceChildren();
  const selected = page.passages[passage];
  if (reading) {
    if (!page.passages.length) sheet.textContent = "No searchable text on this page. View the PDF to inspect it.";
    page.passages.forEach(([, , text],index) => {
      const b = button(tidy(text), () => show(current,index), sheet);
      b.setAttribute("aria-pressed", String(index === passage));
    });
    const active = sheet.querySelector('[aria-pressed="true"]');
    reader.scrollTop = active ? active.offsetTop-reader.clientHeight*.2 : 0;
  } else {
    const image = document.createElement("img");
    image.id = "image";
    image.alt = paper.name + " · Page " + (current+1);
    const marks = document.createElement("div");
    marks.id = "marks";
    sheet.append(image, marks);
    const boxes = selected?.[3] || [];
    for (const [x,y,right,bottom] of boxes) {
      const rect = document.createElement("i");
      rect.style.cssText = "left:"+x+"%;top:"+y+"%;width:"+(right-x)+"%;height:"+(bottom-y)+"%";
      marks.append(rect);
    }
    image.onload = () => {
      if (!image.isConnected) return;
      const [x,y] = boxes[0] || [0,0];
      reader.scrollTop = y * image.height/100 - reader.clientHeight*.18;
      reader.scrollLeft = x * image.width/100 - reader.clientWidth*.15;
    };
    image.src = "data:image/jpeg;base64," + page.jpeg;
    if (selected && !boxes.length) notify("Highlight unavailable. Choose Read text to inspect the passage.");
  }
  updateButtons();
}

function show(page,index=null,focus=false) {
  current = Math.max(0,Math.min(pages.length-1,page));
  passage = index;
  for (const b of $("results").children)
    b.setAttribute("aria-pressed", String(b.dataset.key === current+":"+index));
  draw();
  if (focus && mobile()) $("source").scrollIntoView();
}

function renderPins() {
  const holder = $("pins");
  holder.replaceChildren();
  if (!pins.length) holder.textContent = "Pin a passage or page, or mark the claim unresolved.";
  pins.forEach(([p,i],at) => {
    const div = document.createElement("div");
    const link = button(i === null ? "Whole page" : shorten(tidy(pages[p].passages[i][2]),130),
                        () => show(p,i,true), div);
    link.className = "pinText";
    const label = document.createElement("b");
    label.textContent = "Page " + (p+1);
    link.prepend(label);
    button("Remove", () => { pins.splice(at,1); dirty = true; renderPins(); }, div);
    holder.append(div);
  });
  updateButtons();
}

function pin(index) {
  if (pinned(current,index)) return;
  pins.push([current,index]);
  dirty = true;
  renderPins();
  notify("Pinned page " + (current+1) + " to your decision.");
}

function search() {
  const target = new Set(terms($("query").value.trim() || $("claim").value).filter(t => !skip.has(t)));
  $("results").replaceChildren();
  if (!target.size) {
    $("status").textContent = "Enter a claim or search for a few distinctive terms.";
    show(current);
    return;
  }
  const hits = [], counts = new Map();
  pages.forEach((page,p) => page.passages.forEach(([, , text],i) => {
    const found = new Set(terms(text).filter(t => target.has(t)));
    if (!found.size) return;
    for (const word of found) counts.set(word, (counts.get(word)||0)+1);
    hits.push({p,i,text,found});
  }));
  for (const hit of hits) {
    const weight = [...hit.found].reduce((w,t) => w+Math.log1p(hits.length/counts.get(t)),0);
    hit.score = weight/(1+hit.text.length/500);
  }
  hits.sort((a,b) => b.score-a.score);
  $("status").textContent = hits.length
    ? "Showing " + Math.min(hits.length,5) + " of " + hits.length + " text matches. Check the surrounding page."
    : "No matching text. Try a shorter query or browse the pages manually.";
  hits.slice(0,5).forEach(({p,i,text}) => {
    const el = button("",() => show(p,i,true),$("results"));
    el.dataset.key = p+":"+i;
    const title = document.createElement("b");
    title.textContent = "Page " + (p+1);
    el.append(title);
    for (const piece of shorten(tidy(text),340).split(/([\p{L}\p{N}]+)/gu)) {
      if (target.has(piece.normalize("NFKC").toLowerCase())) {
        const tag = document.createElement("mark");
        tag.textContent = piece;
        el.append(tag);
      } else el.append(piece);
    }
  });
  if (hits.length) show(hits[0].p,hits[0].i);
  else show(current);
}

function preview(extension,content) {
  const notes = extension==="json";
  const name = "axion-"+paper.sha.slice(0,10)+"."+extension;
  $("previewTitle").textContent = notes ? "Save review notes" : "Supervisor brief";
  $("content").value = content;
  $("hint").textContent = notes ? "Keep this JSON file private. Use Open notes to resume with the same PDF."
    : "Check the contents before sharing. Save notes separately to resume later.";
  $("write").onclick = async () => {
    if (typeof window.showSaveFilePicker!=="function") {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([content],{type:"text/plain;charset=utf-8"}));
      link.download = name;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
      $("hint").textContent = "Check your downloads for "+name+". If missing, copy the contents into a file.";
      return;
    }
    try {
      const handle = await window.showSaveFilePicker({suggestedName:name});
      const writer = await handle.createWritable();
      await writer.write(content);
      await writer.close();
      if (notes) dirty = false;
      $("preview").close();
      notify(notes ? "Notes saved. Use Open notes to resume." : "Brief saved. Save notes separately to resume.");
    } catch (error) {
      $("hint").textContent = error.name==="AbortError" ? "Save canceled. Your review is still open."
        : "Save failed. Copy the contents into a text file named "+name+".";
    }
  };
  $("preview").showModal();
  $("content").setSelectionRange(0,0);
  $("content").scrollTop = 0;
}

$("close").onclick = () => $("preview").close();
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("content").value);
    $("hint").textContent = "Copied. Paste into a file to keep it.";
  } catch {
    $("content").focus();
    $("content").select();
    $("hint").textContent = "Text selected. Use your device’s Copy command.";
  }
};

function save() {
  const values = Object.fromEntries(fields.map(k => [k,$(k).value]));
  preview("json",JSON.stringify({version:1,sha:paper.sha,values,decision:choice(),
    pins:pins.map(([p,i]) => [p,i,pages[p].sha,i===null?null:pages[p].passages[i].slice(0,2)])},null,2));
}

async function restore() {
  const file = $("file").files[0];
  $("file").value = "";
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    if (data.sha !== paper.sha) return notify("These notes belong to a different PDF. Open that paper’s review.");
    if (data.version !== 1 || !fields.every(k => typeof data.values[k] === "string")
        || !["",...choices.map(c=>c.value)].includes(data.decision)) throw Error();
    const checked = data.pins.map(([p,i,sha,bounds]) => {
      if (!Number.isInteger(p) || !pages[p] || sha !== pages[p].sha ||
          (i !== null && (!Number.isInteger(i) || !pages[p].passages[i] ||
            JSON.stringify(bounds)!==JSON.stringify(pages[p].passages[i].slice(0,2))))) throw Error();
      return [p,i];
    });
    if (dirty && !confirm("Replace the current notes with this file?")) return;
    fields.forEach(k => $(k).value = data.values[k]);
    choices.forEach(c => c.checked = c.value===data.decision);
    $("revisionBlock").hidden = choice()!=="Revise";
    pins = checked;
    search();
    renderPins();
    if (pins.length) show(...pins[0]);
    step(Boolean(pins.length || choice()));
    dirty = false;
    notify("Notes restored.");
  } catch {
    notify("Cannot open these notes. Check the file format and PDF version.");
  }
}

function exportBrief() {
  const draft = $("claim").value.trim(), decision = choice();
  const reason = $("why").value.trim(), revision = $("revision").value.trim();
  const context = $("context").value.trim(), next = $("next").value.trim();
  const problem = !draft ? "Enter your original sentence." :
    !decision ? "Choose a decision." :
    !pins.length && decision !== "Unresolved" ? "Pin evidence or choose Unresolved." :
    pins.some(([,i]) => i===null) && !context ? "Describe what you checked on the pinned page." :
    decision==="Revise" && (!revision || revision===draft) ? "Enter a revised sentence." :
    !reason ? "Explain your decision." : "";
  $("validation").textContent = problem;
  if (problem) return;
  const note = ["AXION  /  CLAIM REVIEW", new Date().toISOString().slice(0,10),
    "", "ORIGINAL CLAIM", draft, "", "DECISION", decision];
  if (decision==="Revise") note.push(revision);
  note.push("", "RATIONALE", reason, "", "SOURCE", paper.name);
  if (!pins.length) note.push("No supporting passage selected.");
  pins.forEach(([p,i]) => {
    if (i===null) note.push("", "Page "+(p+1)+" (whole page)");
    else {
      const [a,b,text] = pages[p].passages[i];
      note.push("", "Page "+(p+1)+" · characters ["+a+", "+b+")", text);
    }
  });
  if (context) note.push("", "SOURCE CHECK", context);
  if (next) note.push("", "NEXT CHECK", next);
  note.push("", "PDF SHA-256  "+paper.sha);
  preview("txt",note.join("\n"));
}

$("filename").textContent = paper.name;
$("number").max = pages.length;
$("total").textContent = "of "+pages.length;
$("back").onclick = () => show(current-1);
$("forward").onclick = () => show(current+1);
$("number").onchange = e => show((Number.parseInt(e.target.value,10)||1)-1);
$("number").onkeydown = e => { if (e.key==="Enter") e.target.blur(); };
$("in").onclick = () => { zoom = Math.min(250,zoom+25); draw(); };
$("out").onclick = () => { zoom = Math.max(75,zoom-25); draw(); };
$("fit").onclick = () => { zoom = 100; draw(); };
$("textMode").onclick = () => { reading = !reading; draw(); };
$("pin").onclick = () => pin(passage);
$("pagePin").onclick = () => pin(null);
$("search").onsubmit = e => { e.preventDefault(); search(); };
$("find").onclick = () => step(false);
$("decide").onclick = $("review").onclick = () => step(true);
$("save").onclick = save;
$("restore").onclick = () => $("file").click();
$("file").onchange = restore;
$("export").onclick = exportBrief;
document.addEventListener("input",e => {
  if (fields.includes(e.target.id) || e.target.name==="decision") dirty = true;
  $("revisionBlock").hidden = choice()!=="Revise";
  $("validation").textContent = "";
});
window.addEventListener("beforeunload", e => {
  if (dirty) {e.preventDefault(); e.returnValue = true;}
});
renderPins();
if (paper.example) {
  document.body.classList.add("practice");
  $("mode").textContent = "Practice review";
  $("claim").value = "MotiMotion leads all three metrics in Table 1.";
  $("query").value = "MotiBench photorealism semantic consistency highest scores";
  search();
} else {
  show(0);
  if (!pages.some(page=>page.passages.length))
    $("status").textContent = "This PDF has no searchable text. Inspect the pages visually and pin a page.";
}
