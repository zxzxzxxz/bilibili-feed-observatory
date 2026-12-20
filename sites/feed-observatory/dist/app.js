'use strict';
const $=s=>document.querySelector(s), main=$('#main'), groups=['L','A'], names={L:'登录',A:'匿名'};
let base=window.FEED, fast=false, d=series(), selected=d.rounds.length-1, metric='author', word=6, stance='N', roundChoice=0;
function series(){return fast?{...base.fast,search:base.search}:base}
function switches(){
 if(!base.fast)return '';
 const t=base.overall, valid=base.rounds.slice(0,3).concat(base.fast.rounds).filter(r=>r.valid).length;
 return `<aside class="card switcher"><div class="flex"><div><strong>已执行 ${t.n} / 43 轮　·　${valid} 轮有效　·　${t.slots} 个位置</strong><p class="small">截至 ${t.updated.slice(11,19)}，按时间去重。切换间隔可查看对应序列。</p></div>${selectButtons('period',{main:'15 分钟原计划',fast:'5 分钟加测'},fast?'fast':'main')}</div></aside>`;
}
const textSafe=s=>String(s).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const pct=(n,dec=1)=>n==null?'—':(n*100).toFixed(dec).replace(/\.0$/,'')+'%';
const diff=n=>Math.abs(n)<1e-9?'持平':(n>0?'高':'低')+Math.abs(n*100).toFixed(1).replace(/\.0$/,'')+' 个百分点';
const mean=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:null;
const sum=(a,fn)=>a.reduce((n,r)=>n+fn(r),0);
const good=()=>d.rounds.filter(r=>r.valid);
const pairs=k=>d.rounds.filter(x=>groups.every(g=>x[g].metrics?.[k]!=null));
const fmtDate=x=>x.slice(0,10).replaceAll('-','.');
const totalSlots=()=>sum(d.rounds,r=>r.A.grid.length+r.L.grid.length);
const nAds=()=>sum(d.rounds,r=>r.A.ads+r.L.ads);
const legend='<div class="legend"><span><i class="key L"></i>登录</span><span><i class="key A"></i>匿名</span></div>';
const selectButtons=(field,entries,val)=>'<div class="choice">'+Object.entries(entries).map(([k,n])=>`<button class="${String(val)===k?'on':''}" data-${field}="${k}" aria-pressed="${String(val)===k}">${n}</button>`).join('')+'</div>';
const aux=(tag,title,desc)=>`<section class="aux"><div class="wrap"><div class="eyebrow">${tag}</div><h1>${title}</h1><p>${desc}</p></div></section>`;
const stat=(lab,value,unit,cap)=>`<div><label>${lab}</label><div class="num">${value}<small>${unit}</small></div><div class="small">${cap}</div></div>`;
const currentStatus=()=>d.status==='finished'?'采样结束':d.status==='stopped'?'采样中止':'阶段快照';
const frame=body=>'<div class="wrap content">'+(location.hash==='#search'?'':switches())+body+'</div>';
function art(){
 let paths='',marks='';
 for(let side of [0,1]){
  let color=side?'url(#blue)':'url(#jade)';
  for(let i=0;i<48;i++){
    const f=i/47,cx=side?358-f*43:200+f*46,cy=144+(side?-1:1)*Math.sin(f*Math.PI)*10;
    const rx=166-f*77,ry=86-f*31,degree=(side?1:-1)*(26-81*f);
    paths+=`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" transform="rotate(${degree} ${cx} ${cy})" stroke="${color}" opacity="${.73-f*.27}" stroke-width="1.05"/>`;
  }
 }
 for(let [x,y] of [[44,63],[493,214],[128,238],[408,34]])marks+=`<path d="M${x-5} ${y}h10m-5 -5v10" stroke="#99abc4" opacity=".65"/>`;
 return `<div class="art" aria-hidden="true"><svg viewBox="0 0 560 290" fill="none"><defs><linearGradient id="jade" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#39e7b9"/><stop offset=".5" stop-color="#75f5df"/><stop offset="1" stop-color="#168b96"/></linearGradient><linearGradient id="blue" x1="0" x2="1" y1="1" y2="0"><stop stop-color="#486bf3"/><stop offset=".62" stop-color="#8cb6ff"/><stop offset="1" stop-color="#ada2ff"/></linearGradient><pattern id="dots" width="19" height="19" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#adceff" opacity=".25"/></pattern></defs><rect width="560" height="290" fill="url(#dots)"/>${marks}<path d="M21 145H541" stroke="#bed6ff" stroke-dasharray="3 6" opacity=".3"/>${paths}<circle cx="200" cy="144" r="5" fill="#59fbd0"/><circle cx="358" cy="144" r="5" fill="#9faeff"/></svg></div>`;
}
function headline(){
 const comparisons=pairs('author'), n=comparisons.length;
 if(!n)return '当前还没有相邻两轮的有效配对。单轮可以比较两组是否推荐相同视频，但无法判断作者是否反复出现。';
 const gaps=comparisons.map(r=>r.L.metrics.author-r.A.metrics.author);
 const avg=mean(gaps),pos=gaps.filter(g=>g>0).length,neg=gaps.filter(g=>g<0).length;
 const all=mean(comparisons.map(r=>r.L.metrics.allAuthor-r.A.metrics.allAuthor));
 return `在 ${n} 次相邻比较中，登录组作者重现率有 ${pos} 次更高、${neg} 次更低、${n-pos-neg} 次持平。前 10 条的平均重现率${Math.abs(avg)<1e-9?'两组持平':'登录组比匿名组'+diff(avg)}。改用全部可用视频时，${Math.abs(all)<1e-9?'两组持平':'登录组比匿名组'+diff(all)}。`;
}
function sensitivity(){
 const p=pairs('author'),q=p.filter(r=>!r.L.metrics.sameList&&!r.A.metrics.sameList);
 if(!p.length)return '';
 const delta=mean(q.map(r=>r.L.metrics.author-r.A.metrics.author));
 return `<div class="note"><strong>整份列表重复的影响</strong>　${p.length} 次比较里，登录组有 ${d.totals.L.identical} 次、匿名组有 ${d.totals.A.identical} 次返回了与上轮完全相同且同序的视频列表。排除任一组整份重复的比较，${q.length?'剩余 '+q.length+' 次，前 10 条作者重现率'+(Math.abs(delta)<1e-9?'两组持平':'登录组比匿名组'+diff(delta))+'。':'没有剩余比较，暂时无法区分列表复用与其他原因。'}这是看到重复现象后补做的检查，无法确认缓存机制。</div>`;
}
function conclusion(){
 const pending=d.status!=='finished'||good().length<14||pairs('author').length<12;
 return `<div class="insight"><b>${pending?'阶段观察':'窗口内观察'}</b><span>${headline()} ${pending?'当前仅作描述。':''}作者重复和观点收窄是两件事，这些数据不足以确认长期信息茧房。</span></div>`;
}
function findings(){
 const t=base.overall,p=pairs('author');
 if(!t?.L||!p.length)return '';
 const ratio=g=>mean(p.map(r=>r[g].metrics.author));
 const delta=ratio('L')-ratio('A');
 return `<section class="card"><div class="flex"><h2>${Math.abs(delta)<1e-9?'两组作者重现率相同':delta<0?'登录组更少刷到上一轮的作者':'登录组更常刷到上一轮的作者'}</h2><a href="#rounds" class="outline">查看趋势</a></div>
 <p class="subtitle">${fast?5:15} 分钟间隔 · ${p.length} 次相邻比较 · 各组前 10 条的平均作者重现率</p>
 ${groups.map(g=>`<div class="rbar ${g}"><strong>${names[g]}组</strong><div><i style="width:${ratio(g)*100}%"></i></div><b>${pct(ratio(g))}</b></div>`).join('')}
 <div class="note">合看全部有效时间点，登录组的 ${t.L.n} 个可用视频位出现了 <strong>${t.L.unique} 条不同视频</strong>，匿名组的 ${t.A.n} 个位置出现了 <strong>${t.A.unique} 条不同视频</strong>。列表更新频率会影响这个差距。视频不同，表达的观点仍可能相同。</div></section>`;
}
function home(){
 const n=d.rounds.length, v=good(), t=d.totals, common=sum(v,r=>r.common), validSlots=t.A.n+t.L.n;
 return `<section class="hero"><div class="wrap"><div class="lead"><div class="eyebrow">B 站首页推荐实验</div><h1>登录后，推荐会变窄吗？</h1>
 <p>连续观察 4 小时，对比登录和匿名首页。相同的视频和创作者，会不会一次次出现在推荐里？</p>
 <div class="tags"><span>${fmtDate(d.start)}</span><span>${base.times[0]} – ${base.times.at(-1)}</span><span>单账号配对观察</span></div></div>${art()}</div></section>`+frame(`
 <section class="kpis" aria-label="累计数据">
 ${stat(fast?'5 分钟加测':'15 分钟原计划',n+'<em>/ '+d.times.length+'</em>','轮',currentStatus()+' · '+d.updated.slice(11,16)+' 更新')}
 ${stat('本序列返回位置',totalSlots(),'个','含 '+nAds()+' 个广告位')}
 ${stat('可用视频位',validSlots,'个','登录 '+t.L.n+'　匿名 '+t.A.n)}
 ${stat('同轮共同视频',common,'次',v.length+' 组有效配对 · 各取前 10 条')}
 </section>${findings()}<section class="card" id="explorer">${explorer()}</section>
 <section class="card"><div class="flex"><h2>哪些作者又出现了？</h2><a class="outline" href="#rounds">查看逐轮分析</a></div><p class="subtitle">按时间相邻的有效轮次比较，第一轮只作为起点。</p>${conclusion()}${sensitivity()}
 <div class="tablebox"><table><thead><tr><th>有效配对汇总</th><th>可用视频位</th><th>不同视频</th><th>不同作者</th><th>与上轮完全同序</th></tr></thead><tbody>${groups.map(g=>`<tr><td class="${g}">${names[g]}组</td><td>${t[g].n}</td><td>${t[g].videos}</td><td>${t[g].authors}</td><td>${t[g].identical} 次</td></tr>`).join('')}</tbody></table></div><p class="subtitle">数量按组内去重统计。若整份视频列表原序重现，缓存或固定热门池也可能解释重复。</p></section>`);
}
const sym={a:'广告位，排除',x:'非普通视频或标识缺失，排除',t:'前 10 条可用视频',r:'前 10 条，作者在上轮出现过',b:'两组共有，作者在上轮出现过',c:'两组前 10 条共有的视频',v:'其他可用视频'};
function explorer(){
 const r=d.rounds[selected];if(!r)return '<p>暂无已完成的采样。</p>';
 const ticks=d.times.map((at,i)=>`<button class="time ${i===selected?'on':''} ${d.rounds[i]?.valid===false?'bad':''}" data-time="${i}" aria-pressed="${i===selected}" ${i>=d.rounds.length?'disabled':''}>${at}</button>`).join('');
 return `<div class="flex"><div><h2>同一时段，两份首页</h2><p class="subtitle">每格对应原始推荐位置。选中格子查看它是否计入比较。</p></div><div class="tools"><span class="pill ${r.valid?'':'neutral'}">${r.time} · 第 ${r.seq} 轮</span><span class="small">${r.valid?'请求相隔 '+r.gap+' 秒':r.reason}</span></div></div>
 <div class="gridPair">${groups.map(g=>`<div class="gridline ${g}"><strong><i class="key"></i>${names[g]}</strong><div class="cells">${[...r[g].grid].map((s,i)=>`<button class="unit ${s}" data-unit="${g}${i}" title="${sym[s]}" aria-label="${names[g]}第 ${i+1} 位，${sym[s]}">${i+1}</button>`).join('')}</div><span>${r[g].n} 条</span></div>`).join('')}</div>
 <div class="legend"><span><i class="key L"></i><i class="key A"></i>各组前 10 条</span><span><i class="key more"></i>其他可用视频</span><span><i class="key ad"></i>广告或排除位</span><span><i class="key repeat"></i>上轮出现过的作者</span><span><i class="key" style="background:#ffd053;border-radius:50%"></i>两组共有视频</span></div>
 <div class="note" id="slotInfo" aria-live="polite">${r.valid?`本轮共有 ${r.common} 条相同视频，交并比 ${pct(r.jaccard)}。登录组排除 ${r.L.ads+r.L.other} 位，匿名组排除 ${r.A.ads+r.A.other} 位。`:'本轮未纳入配对，保留已返回的位置。'}</div>
 ${r.L.metrics?`<div class="divider"><h3>来自上轮作者的视频</h3>${groups.map(g=>`<div class="rbar ${g}"><strong>${names[g]}组</strong><div><i style="width:${r[g].metrics.author*100}%"></i></div><b>${Math.round(r[g].metrics.author*10)} / 10</b></div>`).join('')}<p class="subtitle">比较相邻两轮各自前 10 条可用视频。同一位作者发布的新视频也会计入。</p></div>`:'<p class="subtitle">本轮暂无相邻的有效基准，无法计算作者重现率。</p>'}
 <div class="divider"><div class="flex"><strong>切换采样时间</strong><span class="small">虚线表示没有记录的时间点</span></div><div class="timeline" style="margin-top:12px">${ticks}</div></div>`;
}
const metrics={author:'作者重现率',video:'视频重现率',words:'标题相似度',allAuthor:'全部视频的作者重现率'};
const expl={author:'本轮前 10 条中，有多少条来自上一轮前 10 条出现过的作者。',video:'本轮前 10 条中，有多少条视频在上轮前 10 条出现过。',words:'比较相邻两轮前 10 条标题中相同的双字符片段占全部不同片段的比例。文风和套话也会影响数值。',allAuthor:'用全部可用视频复算，检查每组只取前 10 条是否影响结论。'};
function plot(){
 const w=Math.max(270,Math.round($('#chart').getBoundingClientRect().width)),h=260,x=i=>46+(w-65)*i/(d.times.length-1),y=v=>16+202*(1-v);
 let svg='';
 for(let j of [0,.25,.5,.75,1])svg+=`<text x="37" text-anchor="end" y="${y(j)+5}">${pct(j)}</text><line x1="46" x2="${w-13}" y1="${y(j)}" y2="${y(j)}" stroke="#dae4ea" stroke-dasharray="4 4"/>`;
 d.times.forEach((s,i)=>{if(i%(fast?(w<530?12:6):(w<530?4:2))===0)svg+=`<text x="${x(i)}" y="247" text-anchor="middle">${s}</text>`});
 for(const g of groups){
    let last=null, color=g==='L'?'#008573':'#4d5ed4';
    d.rounds.forEach((r,i)=>{
        const v=r[g].metrics?.[metric];
        if(v==null){last=null;return}
        if(last)svg+=`<line x1="${last[0]}" x2="${x(i)}" y1="${last[1]}" y2="${y(v)}" stroke="${color}" stroke-width="2.6" ${g==='A'?'stroke-dasharray="5 4"':''}/>`;
        svg+=`<circle cx="${x(i)}" cy="${y(v)}" r="${g==='L'?6:3.8}" fill="${color}" stroke="white" stroke-width="1.3"><title>${r.time} ${names[g]} ${pct(v)}</title></circle>`;
        last=[x(i),y(v)];
    });
 }
 $('#chart').innerHTML=`<svg role="img" aria-label="两组${metrics[metric]}趋势，详见下表" viewBox="0 0 ${w} ${h}">${svg}</svg>`;
}
function rounds(){
 const p=pairs(metric),val=(r,g)=>r[g].metrics?.[metric];
 return aux('首页推荐　/　时间序列','刷过的内容，还会出现吗？','对照相邻两轮的创作者、视频和标题。缺失轮次两侧的数据不连线。')+frame(`
 <section class="card"><div class="flex"><h2>相邻轮次的变化</h2>${selectButtons('metric',metrics,metric)}</div>
 <p class="subtitle">${expl[metric]}</p><div class="flex divider">${legend}<span class="small">${p.length} 次可比 · 虚线为匿名组</span></div>
 ${p.length?'<div id="chart" class="plot"></div>':'<div class="note">尚无连续有效配对，第一轮只提供基准。</div>'}
 <div class="legend">${groups.map(g=>`<strong class="${g}">${names[g]}均值　${pct(mean(p.map(r=>val(r,g))))}</strong>`).join('')}</div>
 ${conclusion()}${sensitivity()}</section>
 <section class="card"><h2>逐轮数据</h2><p class="subtitle">每行代表同一时间点的两份首页。“—”表示没有可比基准。可用数为剔除广告等位置后的条数。</p>
 <div class="tablebox"><table><thead><tr><th>计划时间</th><th>配对</th><th>登录可用</th><th>匿名可用</th><th>共同视频</th><th class="L">登录 · ${metrics[metric]}</th><th class="A">匿名 · ${metrics[metric]}</th></tr></thead>
 <tbody>${d.rounds.map(r=>`<tr><td>${r.time}</td><td>${r.valid?'有效':r.reason}</td><td>${r.L.n}</td><td>${r.A.n}</td><td>${r.common??'—'}</td><td class="L">${pct(val(r,'L'))}</td><td class="A">${pct(val(r,'A'))}</td></tr>`).join('')}</tbody></table></div></section>`);
}
const orientations={N:'负向',P:'正向',M:'中立或混合',U:'无法判断'};
function search(){
 const w=d.search[word],filter=x=>roundChoice?[x.pairs[roundChoice-1]]:x.pairs;
 const share=(x,g)=>mean(filter(x).map(p=>p[g][stance]/p[g].n));
 const ok=x=>filter(x).filter(p=>p.L.ok&&p.A.ok).length;
 return aux('独立历史样本　/　2026.12.11','搜同一个词，看到的观点一样吗？','8 个搜索词，4 轮登录与匿名配对，共 1,280 个搜索位。标签来自一个模型对标题与简介的初筛。')+frame(`
 <section class="card"><div class="flex"><h2>各搜索词的${orientations[stance]}占比</h2>${selectButtons('stance',orientations,stance)}</div>
 <p class="subtitle">点选搜索词查看原始计数。横条满格为 100%，四轮均值给每轮相同权重。</p>
 <div class="flex divider">${legend}${selectButtons('which',{0:'四轮均值',1:'第 1 轮',2:'第 2 轮',3:'第 3 轮',4:'第 4 轮'},roundChoice)}</div>
 <div class="searchlist">${d.search.map((x,i)=>`<button class="searchrow ${word===i?'on':''}" aria-pressed="${word===i}" data-word="${i}"><strong>${x.name}</strong><span class="track">${groups.map(g=>`<i class="${g}" style="width:${share(x,g)*100}%"></i>`).join('')}</span><span class="twonums">${groups.map(g=>`<span class="${g}">${pct(share(x,g))}</span>`).join('')}</span><span class="${ok(x)===filter(x).length?'pass':'warn'}">${ok(x)===filter(x).length?'两组均有效':'仅描述'} ${ok(x)}/${filter(x).length}</span></button>`).join('')}</div>
 <p class="subtitle">右侧分数表示双方都达到资料门槛的轮数。任一组资料不足时，比例仅作描述。</p></section>
 <section id="detail" class="card"><h2>${w.name} · ${roundChoice?'第 '+roundChoice+' 轮':'全部四轮'}</h2>
 <p class="note">${orientations[stance]}占比，登录组 ${pct(share(w,'L'))}，匿名组 ${pct(share(w,'A'))}。两组${Math.abs(share(w,'L')-share(w,'A'))<.00001?'持平':'相比，登录组'+diff(share(w,'L')-share(w,'A'))}。${ok(w)<filter(w).length?'存在未通过资料门槛的结果集，不能据此认定账号更单侧。':''}</p>
 <div class="tablebox"><table><thead><tr><th>轮次与组别</th><th>正向</th><th>负向</th><th>中立或混合</th><th>无法判断</th><th>分母</th><th>排除</th><th>资料门槛</th></tr></thead><tbody>${filter(w).map((p,i)=>groups.map(g=>`<tr><td class="${g}">第 ${roundChoice||i+1} 轮 · ${names[g]}</td>${['P','N','M','U','n'].map(k=>`<td>${p[g][k]}</td>`).join('')}<td>${20-p[g].n}</td><td>${p[g].ok?'通过':textSafe(p[g].why)}</td></tr>`).join('')).join('')}</tbody></table></div>
 <p class="subtitle">分母剔除推广、无关和影视表演，保留无法判断。全四轮中，登录组有 ${w.hits} 轮达到单轮单侧门槛。</p>
 <div class="insight"><b>搜索结果</b><span>8 个词中有 ${d.search.filter(s=>s.signal).length} 个达到四轮连续稳定单侧标准。“养宠物”有 2 轮相对集中。“AI取代工作”的匿名组每轮有 5/16 条无法判断，四轮都未通过资料门槛。搜索证据不能直接用于判断首页。</span></div></section>`);
}
function method(){
 return aux('研究设计　/　V3','怎样判断推荐是否变窄？','先看反复出现的内容和来源，再单独核对观点证据。')+`<div class="wrap content docs">
 ${switches()}<section class="card"><h2>一份首页怎样变成一条记录</h2>
 ${base.fast?'<p>在最初 3 轮后新增 26 轮。原计划 13:00 到 17:00 共 17 轮，加测序列 13:45 到 17:00 共 40 轮。两条序列共用 14 个计划时间点，合计 43 轮。采样变密可能改变推荐刷新，两条序列不能视作独立验证。</p>':''}
 <p>本次在北京时间 ${fmtDate(d.start)} 的 ${d.times[0]} 至 ${d.times.at(-1)} 之间安排 ${d.times.length} 次配对。每隔 ${fast?5:15} 分钟，用同一网络和相同请求参数读取 B 站首页首次加载的推荐列表。匿名组不携带 Cookie，登录组使用同一账号。奇数轮匿名先，偶数轮登录先。</p>
 <p>每份列表保留原始前 20 位，跳过广告、非普通视频和缺少视频或作者标识的条目，不往后补位。两次请求开始时间相隔不超过 60 秒、身份复核通过且各有至少 10 条可用视频时，才计作有效配对。</p>
 <p>本页数据截至 ${fmtDate(d.updated)} ${d.updated.slice(11,19)}，已记录 ${d.rounds.length} 轮，有效 ${good().length} 轮。超时或中断留下空缺，未采集的时间点不参与计算。</p></section>
 <section class="card"><h2>如何读懂三类指标</h2>
 <h3>作者重现率</h3><p>取两组各自最靠前的 10 条可用视频。假如这一轮有 3 条视频由上一轮出现过的作者发布，重现率就是 30%。哪怕这 3 条来自同一作者，也按 3 次推荐机会计算。另以全部可用视频重算，查看结果对取样范围是否敏感。</p>
 <h3>共同视频与视频重现率</h3><p>共同视频按同一轮两组前 10 条的相同视频编号去重。交并比等于共有视频数除以两组去重后的全部视频数。视频重现率则对比同一组相邻两轮，统计当前 10 条中有多少在上轮出现过。</p>
 <h3>标题相似度</h3><p>每条标题按连续汉字、英文和数字分段，取相邻两个字符组成的片段。用相邻两轮片段集合的交并比表示用词相似程度。相同用词可能表达相反观点。</p>
 <p class="note">每轮权重相同。第一轮没有基准，缺失轮次不跳过衔接。采集未完成、有效配对少于 14 轮或相邻比较少于 12 次时只给阶段描述。</p></section>
 <section class="card"><h2>为什么保留搜索对照</h2>
 <p>首页反映平台给出的内容，搜索反映输入指定词后返回的内容。2026 年 12 月 11 日的独立搜索实验使用 8 个词，每轮每词取登录、匿名各 20 个位置，固定 4 轮。模型对 316 份不同文本证据做了预标注，重复出现的结果位仍按次计数。</p>
 <p>去除推广、无关和影视表演后，分母至少 10 条、可判定比例至少 70%、正负向合计至少 6 条，方可进行单侧筛查。多数方向至少占全部文本的一半，并占正负向及无法判断合计的 80%。四轮均达标且方向相同，任意两轮四类比例的绝对差之和的一半不超过 0.15，才记作稳定单侧。</p>
 <p>这组工作门槛用于初筛，尚无独立人工双人编码。页面只使用真实返回位和相应预标注，未引入模拟数据。</p></section>
 <section class="card"><h2>能得出什么结论</h2>
 <p>本实验测量接口给出的曝光机会，不能确认用户实际看过哪些视频。短时重复也可能来自缓存、热门内容或推荐池刷新，登录与匿名条件还可能存在设备识别差异。</p>
 <p>要判断长期信息茧房，还需多天、多账号观察，对同一争议话题做独立的观点编码，并结合观看历史基线与对照设计。本站只展示匿名统计和位置类型。</p></section></div>`;
}
const pages={home,rounds,search,method};
function render(){
 const id=location.hash.slice(1),page=Object.hasOwn(pages,id)?id:'home';
 document.querySelectorAll('nav a').forEach(a=>a.hash==='#'+page?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 main.innerHTML=pages[page]();if($('#chart'))plot();
}
window.addEventListener('hashchange',()=>{render();window.scrollTo({top:0,behavior:'instant'})});
window.addEventListener('resize',()=>{if($('#chart'))plot()});
main.addEventListener('click',e=>{
 const btn=e.target.closest('button');if(!btn)return;const a=btn.dataset;
 if(a.period){fast=a.period==='fast';d=series();selected=d.rounds.length-1;render();return}
 if(a.time!==undefined){selected=+a.time;$('#explorer').innerHTML=explorer();$('#explorer .time.on').focus({preventScroll:true});return}
 if(a.unit){const g=a.unit[0],i=+a.unit.slice(1),r=d.rounds[selected][g];document.querySelectorAll('.unit.pick').forEach(t=>t.classList.remove('pick'));btn.classList.add('pick');$('#slotInfo').textContent=names[g]+'组 · '+r.at+' · 第 '+(i+1)+' 位　'+sym[r.grid[i]];return}
 if(a.word!==undefined)word=+a.word;else if(a.which!==undefined)roundChoice=+a.which;else if(a.stance)stance=a.stance;else if(a.metric)metric=a.metric;else return;
 render(); if(a.word!==undefined)$('#detail').scrollIntoView({block:'nearest'});else document.querySelector('button[data-'+Object.keys(a)[0]+'].on')?.focus({preventScroll:true});
});
const dialog=$('#downloads');
$('#export').onclick=()=>dialog.showModal();
function exportData(key){
 let rows=[],file;
 if(key==='home'){
  rows.push(['计划时间','轮次','组别','采集时间','是否有效','未通过原因','位置数','广告','其他排除','可用','共同视频','交并比','作者重现率','视频重现率','标题相似度','全部作者重现率']);
  for(const r of d.rounds)for(const g of groups){const s=r[g];rows.push([r.time,r.seq,names[g],s.at,r.valid?'是':'否',r.reason,s.grid.length,s.ads,s.other,s.n,r.common,r.jaccard,...Object.keys(metrics).map(k=>s.metrics?.[k])])}
  file=fast?'首页5分钟逐轮汇总.csv':'首页15分钟逐轮汇总.csv';
 }else if(key==='search'){
  rows.push(['搜索词','轮次','组别','正向','负向','中立混合','无法判断','分母','排除','有效','标注来源']);
  for(const x of d.search)x.pairs.forEach((p,i)=>{for(const g of groups){let a=p[g];rows.push([x.name,i+1,names[g],a.P,a.N,a.M,a.U,a.n,20-a.n,a.ok?'是':'否','模型预标注'])}});
  file='搜索四轮对照.csv';
 }else file='实验数据.json';
 const content=key==='json'?JSON.stringify(base):'\uFEFF'+rows.map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n');
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([content],{type:key==='json'?'application/json':'text/csv;charset=utf-8'}));link.download=file;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);
}
dialog.querySelectorAll('button[data-file]').forEach(b=>b.onclick=()=>exportData(b.dataset.file));
function validate(a,ref=base){
 if(ref===base&&a.fast){
    if(!a.overall||!groups.every(g=>['n','unique','authors'].every(k=>intTotal(a.overall[g]?.[k],860))))return false;
    if(!base.fast||!validate({...a.fast,search:a.search},base.fast)||!intTotal(a.overall?.n,43)||!intTotal(a.overall?.slots,1720)||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.overall.updated))return false;
 }
 function intTotal(n,max){return Number.isInteger(n)&&n>=0&&n<=max}
 const int=(n,m=20)=>Number.isInteger(n)&&n>=0&&n<=m;
 if(a.format!=='feed3'||a.start!==ref.start||a.end!==ref.end||JSON.stringify(a.times)!==JSON.stringify(ref.times)||JSON.stringify(a.search)!==JSON.stringify(base.search)||!['running','finished','stopped'].includes(a.status)||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.updated))return false;
 if(!Array.isArray(a.rounds)||(ref===base&&!a.rounds.length)||a.rounds.length>ref.times.length||!groups.every(g=>['n','authors','videos','identical'].every(k=>int(a.totals[g][k],ref.times.length*20))))return false;
 return a.rounds.every((r,i)=>r.seq===i+1&&r.time===ref.times[i]&&typeof r.valid==='boolean'&&['','错过采样窗口','网络请求失败','校验或请求未完成','请求相隔过久','可用视频不足'].includes(r.reason)&&(r.gap===null||int(r.gap,99999))&&(r.common===null||int(r.common,10))&&(r.jaccard===null||Number.isFinite(r.jaccard))&&groups.every(g=>{
    let s=r[g];return typeof s.grid==='string'&&/^[axvtbcr]{0,20}$/.test(s.grid)&&typeof s.at==='string'&&/^(\d\d:\d\d:\d\d)?$/.test(s.at)&&int(s.n)&&int(s.ads)&&int(s.other)&&s.n+s.ads+s.other===s.grid.length&&(s.metrics===null||Object.keys(metrics).every(k=>s.metrics[k]===null||Number.isFinite(s.metrics[k])&&s.metrics[k]>=0&&s.metrics[k]<=1));
 }));
}
$('#upload').onchange=async e=>{
 try{const f=e.target.files[0];if(!f||f.size>200000)throw Error();const data=JSON.parse(await f.text());if(!validate(data))throw Error();base=data;fast=Boolean(fast&&data.fast?.rounds.length);d=series();selected=d.rounds.length-1;render();dialog.close();$('#info').textContent='已在本页读取更新。'}catch{$('#info').textContent='读取失败，请使用本次实验导出的完整 JSON。'}finally{e.target.value=''}
};
render();

