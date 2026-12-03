const entHtml=kind==='entity'?renderItemTargetEntityHtml(d.target_entity):'';
const desc=String(d&&d.description||'').trim();
const descHtml=desc?esc(desc):'-';
return`<div class="modal-top-label">${esc(t('item_sp_conversion'))}</div>${renderModalEntityIdHtml(d)}${renderDetailBackStrip(d)}<div class="detail-header option-part-detail-header item-detail-header"><div class="detail-portrait-wrap item-detail-thumb-wrap">${thumb}</div><div class="detail-title-area"><div class="detail-name">${name}</div>${tagHtml}${entHtml}</div></div><div class="detail-body"><div class="detail-section"><div class="section-title">${esc(t('col_details'))}</div><div class="ability-item"><div class="ability-info"><div class="ability-detail mod-details-cell mod-details-cell--detail" style="margin:0">${descHtml}</div></div></div></div></div>`;
}
function renderOptionPartShell(d){
const thumb=d.thum?imgTag(d.thum,{cls:'detail-portrait mod-detail-portrait',webp:true,alt:esc(d.name||''),onerror:"this.outerHTML='<div class=\\'detail-portrait-placeholder\\'>⚙</div>'"}) :'<div class="detail-portrait-placeholder">⚙</div>';
const tagBlock=renderModLineageTagCell(d.tags);
const rar=d.rarity||'N';
const rarIcon=d.rarity_icon?`<img class="detail-rarity-icon" src="${imgUrl(d.rarity_icon)}" alt="${esc(rar)}" loading="lazy">`:`<span class="rarity-badge rarity-${esc(rar)}">${esc(rar)}</span>`;
const condTagBlock=d.benefit_unit?`<div style="margin-top:10px">${renderOptionPartBenefitUnit(d.benefit_unit)}</div>`:(d.condition_tags&&d.condition_tags.length)?`<div style="margin-top:10px">${renderModLineageTagCell(d.condition_tags)}</div>`:'';
const acqLabel=esc(d.acquisition_method_label||'Acquisition method');
const acqRows=(Array.isArray(d.acquisition_methods)?d.acquisition_methods:[]).filter(x=>String(x||'').trim().length>0);
const acqHtml=acqRows.length?acqRows.map(x=>`<div class="ability-detail mod-details-cell mod-details-cell--detail" style="margin:0">${esc(String(x))}</div>`).join('<div style="height:8px"></div>'):`<div class="ability-detail mod-details-cell mod-details-cell--detail" style="margin:0">-</div>`;
return`<div class="modal-top-label">${esc(t('tab_mod'))}</div>${renderModalEntityIdHtml(d)}${renderDetailBackStrip(d)}<div class="detail-header option-part-detail-header"><div class="detail-portrait-wrap">${thumb}</div><div class="detail-title-area"><div class="detail-name">${esc(d.name||'')}</div><div class="detail-meta">${rarIcon}</div><div style="margin-top:10px">${tagBlock}</div></div></div><div class="detail-body"><div class="detail-section"><div class="section-title">${esc(t('col_details'))}</div><div class="ability-item"><div class="ability-info"><div class="ability-detail mod-details-cell mod-details-cell--detail" style="margin:0">${esc(d.details||'')}</div>${condTagBlock}</div></div></div><div class="detail-section"><div class="section-title">${acqLabel}</div><div class="ability-item"><div class="ability-info">${acqHtml}</div></div></div></div>`;
}
function ensureDetailRankingToggleDom(type){
