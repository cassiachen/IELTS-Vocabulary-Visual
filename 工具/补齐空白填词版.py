# -*- coding: utf-8 -*-
"""给已完成的词群页和主网站补齐空白填词版。

空白版由原场景图自动生成，英文标签替换为可填写的空框；填写内容保存在本机浏览器。
重复执行会覆盖已注入的标记块，不会叠加。
"""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(ROOT, ".."))
TPL = os.path.abspath(os.path.join(SITE, "..", "..", "AppData", "Local", "Temp", "clawstar_src", "tpl_group.html"))
INDEX = os.path.join(SITE, "index.html")

CSS_START = "/* BLANK_FILL_CSS_START */"
CSS_END = "/* BLANK_FILL_CSS_END */"
HTML_START = "<!-- BLANK_FILL_HTML_START -->"
HTML_END = "<!-- BLANK_FILL_HTML_END -->"
JS_START = "/* BLANK_FILL_JS_START */"
JS_END = "/* BLANK_FILL_JS_END */"
INIT_START = "/* BLANK_FILL_INIT_START */"
INIT_END = "/* BLANK_FILL_INIT_END */"

CSS = """<style id="blankFillStyle">
/* BLANK_FILL_CSS_START */
.blank-title{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:14px 0 8px;font-size:14px;font-weight:700;color:var(--ink)}
.blank-title span{color:var(--muted);font-size:12px;font-weight:400}
.btn.mini{padding:4px 9px;font-size:12px}
.blank-scene{margin-top:0;scroll-margin-top:150px}
.blank-tag rect{fill:#fbfcfe;stroke:#8b9aa6;stroke-width:1;stroke-dasharray:4 3;pointer-events:all}
.blank-tag text{fill:#7a8490;font-size:13px;font-weight:600;text-anchor:middle;pointer-events:all}
.blank-tag:hover rect{fill:#f3f0fa;stroke:#6a5a9c}
.blank-tag:hover text{fill:#6a5a9c}
.scene svg .blank-tag,.scene svg .blank-tag *{pointer-events:all}
.blank-input{position:fixed;z-index:80;display:none;border:2px solid #6a5a9c;background:#fff;color:#17222d;text-align:center;padding:0 4px;border-radius:4px;box-shadow:0 4px 14px rgba(20,24,30,.2)}
.blank-input.on{display:block}
/* BLANK_FILL_CSS_END */
</style>
"""

HTML = """<!-- BLANK_FILL_HTML_START -->
<div class="blank-title"><div>空白填词版 · 点击框填写</div><span>内容自动保存在本机浏览器</span><button class="btn mini" id="clearBlank" type="button">清空本图</button></div>
<div class="scene blank-scene" id="blankSection">
  <div id="blankHost"></div>
  <div class="scene-foot">框内是中文提示，图中不显示英文答案。点击虚线框输入单词，按回车或点击空白处保存。</div>
</div>
<input id="blankInput" class="blank-input" maxlength="40" aria-label="填写单词">
<!-- BLANK_FILL_HTML_END -->
"""

JS = """/* BLANK_FILL_JS_START */
function blankHint(v){
  const s=(typeof v==='string'?v:((v&&v.cn)||'')).trim();
  if(!s)return '填写';
  const first=s.split(/[，,；;、\\/]/)[0].replace(/[（(].*?[）)]/g,'').trim();
  return (first||s).slice(0,8)||'填写';
}
function prepareBlankSvg(src,prefix,hints){
  const NS='http://www.w3.org/2000/svg';
  let svg;
  if(typeof src==='string'){
    const doc=new DOMParser().parseFromString(src,'image/svg+xml');
    svg=doc.documentElement;
  }else{
    svg=src.cloneNode(true);
  }
  svg.setAttribute('id','blankScene');
  svg.setAttribute('data-blank','1');
  svg.setAttribute('aria-label','空白填词场景图，点击框填写单词');
  svg.querySelectorAll('.tag').forEach((tag,i)=>{
    const rect=tag.querySelector('rect');
    const w=Math.max(46,Number(rect&&rect.getAttribute('width'))||90);
    const h=Number(rect&&rect.getAttribute('height'))||30;
    const word=tag.getAttribute('data-word')||'';
    const cnRaw=hints ? (Array.isArray(hints)?hints[i]:hints[word]) : '';
    const cn=typeof cnRaw==='string'?cnRaw:((cnRaw&&cnRaw.cn)||'');
    const hint=blankHint(cn);
    const g=document.createElementNS(NS,'g');
    g.setAttribute('class','blank-tag');
    g.setAttribute('data-slot',prefix+'-'+(i+1));
    g.setAttribute('data-hint',hint);
    if(tag.getAttribute('transform'))g.setAttribute('transform',tag.getAttribute('transform'));
    const tip=document.createElementNS(NS,'title');
    tip.textContent=(cn||'').trim()||hint;
    const r=document.createElementNS(NS,'rect');
    r.setAttribute('width',w); r.setAttribute('height',h); r.setAttribute('rx','5');
    const t=document.createElementNS(NS,'text');
    t.setAttribute('x',String(w/2)); t.setAttribute('y',String(Math.round(h/2)+4));
    t.setAttribute('font-size',hint.length>5?'11.5':'13');
    t.textContent=hint;
    g.appendChild(tip); g.appendChild(r); g.appendChild(t);
    tag.parentNode.replaceChild(g,tag);
  });
  svg.querySelectorAll('text').forEach(t=>{
    if(t.closest('.blank-tag'))return;
    const v=(t.textContent||'').trim();
    if(v && /[A-Za-z]/.test(v) && !/[\\u4e00-\\u9fff]/.test(v)) t.textContent='';
  });
  let out=new XMLSerializer().serializeToString(svg);
  out=out.replace(/\\bid="([^"]+)"/g,(m,id)=>'id="bf-'+id+'"');
  out=out.replace(/url\\(#([^)]+)\\)/g,(m,id)=>'url(#bf-'+id+')');
  out=out.replace(/href="#([^"]+)"/g,(m,id)=>'href="#bf-'+id+'"');
  return out;
}
let activeBlankSlot=null;
function blankStoreKey(el){return 'ieltsBlank:'+el.dataset.slot;}
function saveBlankInput(){
  const inp=$('blankInput'); if(!inp||!inp.classList.contains('on'))return;
  const el=[...document.querySelectorAll('#blankHost .blank-tag')].find(x=>x.dataset.slot===inp.dataset.slot);
  const val=(inp.value||'').trim();
  if(el){const t=el.querySelector('text'); if(t)t.textContent=val||el.dataset.hint||'填写'; try{localStorage.setItem(blankStoreKey(el),val);}catch(e){}}
  inp.classList.remove('on');
  activeBlankSlot=null;
}
function positionBlankInput(){
  if(!activeBlankSlot)return;
  const inp=$('blankInput'); if(!inp)return;
  const r=activeBlankSlot.getBoundingClientRect();
  inp.style.left=r.left+'px'; inp.style.top=r.top+'px';
  inp.style.width=Math.max(58,r.width)+'px'; inp.style.height=Math.max(30,r.height)+'px';
  inp.style.fontSize=Math.max(13,Math.min(17,r.height*0.5))+'px';
}
function restoreBlankValues(){
  document.querySelectorAll('#blankHost .blank-tag').forEach(el=>{
    let val=''; try{val=localStorage.getItem(blankStoreKey(el))||'';}catch(e){}
    const t=el.querySelector('text'); if(t)t.textContent=val||el.dataset.hint||'填写';
  });
}
function openBlankSlot(el){
  saveBlankInput();
  const inp=$('blankInput');
  activeBlankSlot=el;
  inp.dataset.slot=el.dataset.slot;
  inp.placeholder=el.dataset.hint||'填写单词';
  inp.value=(()=>{try{return localStorage.getItem(blankStoreKey(el))||'';}catch(e){return '';}})();
  positionBlankInput();
  inp.classList.add('on'); inp.focus(); inp.select();
}
function bindBlankFill(){
  const host=$('blankHost'),inp=$('blankInput'),clear=$('clearBlank');
  if(!host||!inp)return;
  host.addEventListener('click',e=>{const s=e.target.closest('.blank-tag'); if(s)openBlankSlot(s);});
  inp.addEventListener('input',()=>{if(activeBlankSlot){const t=activeBlankSlot.querySelector('text'); if(t)t.textContent=inp.value||activeBlankSlot.dataset.hint||'填写';}});
  inp.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();saveBlankInput();}});
  inp.addEventListener('blur',saveBlankInput);
  window.addEventListener('scroll',positionBlankInput,{passive:true});
  if(clear)clear.onclick=()=>{
    if(!confirm('清空本图填写内容？'))return;
    document.querySelectorAll('#blankHost .blank-tag').forEach(el=>{
      try{localStorage.removeItem(blankStoreKey(el));}catch(e){}
      const t=el.querySelector('text'); if(t)t.textContent=el.dataset.hint||'填写';
    });
  };
}
bindBlankFill();
/* BLANK_FILL_JS_END */
"""

INIT = """/* BLANK_FILL_INIT_START */
(function(){
  const src=$('scene'); if(!src)return;
  const small=document.querySelector('.brand small');
  const txt=small?small.textContent:'';
  const cm=txt.match(/Chapter\\s*(\\d+)/i);
  const gm=txt.match(/词群\\s*(\\d+)/);
  const prefix='c'+(cm?String(+cm[1]).padStart(2,'0'):'00')+'g'+(gm?String(+gm[1]).padStart(2,'0'):'00');
  const hints={}; if(typeof D!=='undefined'&&Array.isArray(D))D.forEach(x=>hints[x.w]=x.cn);
  $('blankHost').innerHTML=prepareBlankSvg(src,prefix,hints);
  restoreBlankValues();
})();
/* BLANK_FILL_INIT_END */
"""


def replace_or_insert(s, start, end, block, insert_before):
    pattern = re.compile(re.escape(start) + r"[\s\S]*?" + re.escape(end))
    if pattern.search(s):
        return pattern.sub(lambda m: block, s, count=1)
    pos = s.rfind(insert_before)
    if pos < 0:
        raise ValueError("找不到插入位置：" + insert_before)
    return s[:pos] + block + "\n" + s[pos:]


def ensure_css(s):
    """把多次运行留下的重复 style 外壳归并为一个。"""
    pattern = re.compile(
        r'(?:<style id="blankFillStyle">\s*)+' + re.escape(CSS_START)
        + r'[\s\S]*?' + re.escape(CSS_END) + r'(?:\s*</style>\s*)+'
    )
    if pattern.search(s):
        s = pattern.sub(lambda m: CSS, s, count=1)
    elif CSS_START not in s:
        s = s.replace("</head>", CSS + "\n</head>", 1)
    return s


def insert_blank_section(s):
    pattern = re.compile(r'<section id="secB">[\s\S]*?</section>')
    m = pattern.search(s)
    if not m:
        raise ValueError("找不到 secB")
    section = m.group(0)
    if HTML_START in section:
        return s
    new_section = section[:-len("</section>")] + HTML + "\n  </section>"
    return s[:m.start()] + new_section + s[m.end():]


def patch_index(s):
    s = ensure_css(s)
    s = insert_blank_section(s)
    s = replace_or_insert(s, JS_START, JS_END, JS, "</script>")

    if "saveBlankInput();\n  if(i<0" not in s:
        s = s.replace("function show(i,j){\n", "function show(i,j){\n  saveBlankInput();\n", 1)

    old = "$('sceneHost').innerHTML=placeholder(c);"
    new = old + "\n    $('blankHost').innerHTML=''; $('blankSection').style.display='none';"
    if new not in s:
        s = s.replace(old, new, 1)

    old = "$('sceneHost').innerHTML=g.svg;"
    old_new = old + "\n  $('blankSection').style.display=''; $('blankHost').innerHTML=prepareBlankSvg(g.svg,'c'+String(c.n).padStart(2,'0')+'g'+String(g.n).padStart(2,'0')); restoreBlankValues();"
    new = old + "\n  $('blankSection').style.display=''; $('blankHost').innerHTML=prepareBlankSvg(g.svg,'c'+String(c.n).padStart(2,'0')+'g'+String(g.n).padStart(2,'0'),g.D); restoreBlankValues();"
    if old_new in s:
        s = s.replace(old_new, new, 1)
    elif new not in s:
        s = s.replace(old, new, 1)
    return s


def patch_standalone(s):
    s = ensure_css(s)
    s = insert_blank_section(s)
    js = JS + "\n" + INIT
    s = replace_or_insert(s, JS_START, INIT_END, js, "</script>")
    return s


def main():
    files = [INDEX]
    for name in sorted(os.listdir(SITE)):
        if re.match(r"Chapter\d+-", name) and os.path.isdir(os.path.join(SITE, name)):
            for fname in sorted(os.listdir(os.path.join(SITE, name))):
                if re.match(r"词群\d{2}-.*\.html$", fname):
                    files.append(os.path.join(SITE, name, fname))
    if os.path.exists(TPL):
        files.append(TPL)

    done = 0
    for path in files:
        s = open(path, encoding="utf-8").read()
        s2 = patch_index(s) if path == INDEX else patch_standalone(s)
        if s2 != s:
            open(path, "w", encoding="utf-8").write(s2)
            done += 1
        print("已处理：" + os.path.basename(path))
    print("完成：%d 个文件" % done)


if __name__ == "__main__":
    main()
