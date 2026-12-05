(function(){
  var IDX = window.IDX || [];
  var norm = function(s){ return (s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase(); };
  var esc = function(s){ return s.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];}); };
  var q = new URLSearchParams(location.search).get('q') || '';
  var input = document.getElementById('qr'), nb = document.getElementById('nb'), res = document.getElementById('res');
  input.value = q;
  var termes = norm(q).split(/[\s'’,;:.!?«»"()-]+/).filter(function(t){ return t.length > 1; });
  if (!termes.length) { nb.textContent = q ? 'Saisissez au moins deux lettres.' : ''; return; }
  var pages = IDX.map(function(p){
    var t = norm(p.t), c = norm(p.c), x = norm(p.x), score = 0;
    for (var i = 0; i < termes.length; i++) {
      var m = termes[i], ok = false;
      if (t.indexOf(m) > -1) { score += 10; ok = true; }
      if (c.indexOf(m) > -1) { score += 3; ok = true; }
      if (x.indexOf(m) > -1) { score += 1; ok = true; }
      if (!ok) return null;
    }
    return {p: p, s: score};
  }).filter(Boolean).sort(function(a, b){ return b.s - a.s; });
  // normalisation caractère par caractère : les positions restent alignées sur le texte d'origine
  var normc = function(s){ return Array.from(s).map(function(c){ var n = c.normalize('NFD')[0].toLowerCase(); return n.length === 1 ? n : c; }).join(''); };
  var surligne = function(txt){
    var chars = Array.from(txt), nn = normc(txt), marque = new Array(chars.length).fill(false);
    termes.forEach(function(m){ var i = 0, j; while ((j = nn.indexOf(m, i)) > -1) { for (var k = j; k < j + m.length; k++) marque[k] = true; i = j + m.length; } });
    var out = '', ouvert = false;
    chars.forEach(function(c, i){
      if (marque[i] && !ouvert) { out += '<mark>'; ouvert = true; }
      if (!marque[i] && ouvert) { out += '</mark>'; ouvert = false; }
      out += esc(c);
    });
    return out + (ouvert ? '</mark>' : '');
  };
  var extrait = function(p){
    var src = p.c || '', x = normc(p.x), k = -1;
    for (var i = 0; i < termes.length && k < 0; i++) { if (normc(src).indexOf(termes[i]) < 0) k = x.indexOf(termes[i]); }
    if (k > -1) { var d = Math.max(0, k - 90); src = (d ? '… ' : '') + p.x.slice(d, k + 160) + ' …'; }
    else if (src.length > 260) src = src.slice(0, 260) + ' …';
    return src;
  };
  nb.textContent = pages.length ? pages.length + (pages.length > 1 ? ' résultats' : ' résultat') + ' pour « ' + q + ' »' : 'Aucun résultat pour « ' + q + ' ». Essayez un autre mot, ou parcourez les ressources et les actualités.';
  res.innerHTML = pages.slice(0, 60).map(function(r){
    var p = r.p;
    return '<li>' + (p.o ? '<small>' + esc(p.o) + (p.d ? ' · ' + esc(p.d) : '') + '</small>' : '') +
      '<a href="' + p.u + '">' + surligne(p.t) + '</a><p>' + surligne(extrait(p)) + '</p></li>';
  }).join('');
})();
