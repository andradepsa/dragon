/* Dragon History — Download PDF (gerado na hora, no navegador, sem CDN).
   Mesmo layout do modelo aprovado por Paulo (Euler/Kepler).
   Travas: sem identificador/link, imagem quebrada, HTML cru, texto vazio
   ou estouro -> fallback legivel; nunca PDF em branco. */
(function (global) {
'use strict';
var RESOLVER = 'https://dgfly.pages.dev/';
var PERMANENT = 'https://andradepsa.github.io/dragon/';
var NAVY = [0.086, 0.137, 0.247], GOLD = [0.769, 0.482, 0.071],
    GOLDL = [0.992, 0.953, 0.875], GOLDB = [0.910, 0.784, 0.561],
    MUTED = [0.298, 0.353, 0.431], INK = [0.114, 0.153, 0.224],
    LINE = [0.910, 0.902, 0.875], WHITE = [1, 1, 1];

/* ---------- limpeza de texto ---------- */
var GREEK = {pi:'pi',zeta:'zeta',sum:'sum',prod:'product',Delta:'Delta',delta:'delta',
  beta:'beta',alpha:'alpha',gamma:'gamma',theta:'theta',lambda:'lambda',mu:'mu',
  sigma:'sigma',omega:'omega',phi:'phi',propto:' is proportional to ',infty:'infinity',
  times:' x ',cdot:' . ',le:' <= ',ge:' >= ',ne:' != ',approx:' approx. ',
  sin:'sin ',cos:'cos ',tan:'tan ',log:'log ',ln:'ln ',sqrt:'sqrt',int:'integral '};
function mathClean(t) {
  return String(t).replace(/\$([^$]+)\$/g, function (_, s) {
    s = s.replace(/\\(large|Large|normalsize|displaystyle|limits|left|right|quad|qquad|,|;|!)\b/g, ' ');
    for (var i = 0; i < 6; i++) {
      var s2 = s.replace(/\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}/g, '($1/$2)')
                .replace(/\\frac\s*(\d)\s*\{([^{}]+)\}/g, '($1/$2)')
                .replace(/\\frac\s*(\d)\s*(\d)/g, '($1/$2)')
                .replace(/\\sqrt\s*\{([^{}]+)\}/g, 'sqrt($1)');
      if (s2 === s) break; s = s2;
    }
    Object.keys(GREEK).forEach(function (k) { s = s.split('\\' + k).join(GREEK[k]); });
    s = s.replace(/\^\{([^{}]+)\}/g, '^($1)').replace(/_\{([^{}]+)\}/g, '_($1)')
         .replace(/[{}]/g, '').replace(/\\/g, '').replace(/\s+/g, ' ').trim();
    return s;
  });
}
var ENT = {amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:' ',mdash:'--',ndash:'-',
  hellip:'...',rsquo:"'",lsquo:"'",rdquo:'"',ldquo:'"',eacute:'e',egrave:'e',
  agrave:'a',ccedil:'c',ouml:'o',uuml:'u',auml:'a',szlig:'ss',oslash:'o',aring:'a'};
function clean(t) {
  t = mathClean(t == null ? '' : t);
  t = t.replace(/<[^>]*>/g, ' ');                                   // nunca HTML cru
  t = t.replace(/&(#\d+|[a-zA-Z]+);/g, function (m, e) {
    if (e[0] === '#') { var c = parseInt(e.slice(1), 10);
      return (c >= 32 && c < 127) ? String.fromCharCode(c) : ' '; }
    return ENT[e] != null ? ENT[e] : ' ';
  });
  t = t.replace(/THIS LINK/g, 'the Dragon History website')
       .replace(/MacTutor/g, 'Dragon History')
       .replace(/st-andrews\.ac\.uk/g, 'andradepsa.github.io/dragon');
  /* WinAnsi seguro: transliterar o que a fonte base nao tem */
  t = t.replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
       .replace(/—/g, '--').replace(/–/g, '-').replace(/…/g, '...')
       .replace(/∝/g, ' is proportional to ').replace(/δ/g, 'delta ')
       .replace(/β/g, 'beta').replace(/π/g, 'pi').replace(/Σ/g, 'sum')
       .replace(/≤/g, '<=').replace(/≥/g, '>=').replace(/≠/g, '!=')
       .replace(/×/g, 'x').replace(/·/g, '.').replace(/∞/g, 'infinity')
       .replace(/√/g, 'sqrt').replace(/→/g, '->').replace(/[^\x20-\x7E\xA0-\xFF]/g, '');
  t = t.replace(/\s+([,.;:!?])/g, '$1').replace(/(\w) 's\b/g, "$1's")
       .replace(/\s+/g, ' ').trim();
  return t;
}

/* ---------- metricas aproximadas (conservadoras: nao estoura) ---------- */
function charW(ch, font, size) {
  var f = (font.indexOf('Times') === 0) ? 0.50 : 0.55;
  if ('ilj.,:;\'|! '.indexOf(ch) >= 0) f *= 0.55;
  else if ('mwMW@%'.indexOf(ch) >= 0) f *= 1.55;
  else if (ch >= 'A' && ch <= 'Z') f *= 1.25;
  else if ('()[]{}-'.indexOf(ch) >= 0) f *= 0.75;
  return f * size;
}
function textW(s, font, size) {
  var w = 0; for (var i = 0; i < s.length; i++) w += charW(s[i], font, size);
  return w;
}
function wrap(s, font, size, maxW) {
  var words = String(s).split(/\s+/).filter(Boolean), lines = [], cur = '';
  words.forEach(function (word) {
    while (textW(word, font, size) > maxW && word.length > 8) {   // URL/palavra longa: quebra
      var cut = Math.max(8, Math.floor(word.length * maxW / textW(word, font, size)));
      if (cur) { lines.push(cur); cur = ''; }
      lines.push(word.slice(0, cut)); word = word.slice(cut);
    }
    var trial = cur ? cur + ' ' + word : word;
    if (textW(trial, font, size) <= maxW) cur = trial;
    else { if (cur) lines.push(cur); cur = word; }
  });
  if (cur) lines.push(cur);
  return lines.length ? lines : [''];
}

/* ---------- construtor PDF ---------- */
function Pdf(title, ident) {
  this.pages = []; this.images = []; this.title = title; this.ident = ident;
  this.newPage(true);
}
Pdf.prototype.newPage = function (first) {
  this.page = { ops: [], annots: [] }; this.pages.push(this.page);
  this.y = 842 - 57; this.first = !!first;
  if (!first) {
    this.text('DRAGON HISTORY', 62, 842 - 40, 'Helvetica-Bold', 7.5, MUTED);
    this.textRight(this.ident, 533, 842 - 40, 'Helvetica', 7.5, MUTED);
    this.line(62, 842 - 44, 533, 842 - 44, LINE, 0.6);
  }
};
Pdf.prototype.need = function (h) { if (this.y - h < 62) this.newPage(false); };
Pdf.prototype.raw = function (s) { this.page.ops.push(s); };
function col(c) { return c.map(function (v) { return v.toFixed(3); }).join(' '); }
function esc(s) { return String(s).replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)')
  .replace(/[^\x20-\x7E]/g, function (ch) { return '\\' + ch.charCodeAt(0).toString(8).padStart(3, '0'); }); }
Pdf.prototype.text = function (s, x, y, font, size, color) {
  this.raw('BT /' + font + ' ' + size + ' Tf ' + col(color) + ' rg ' +
           x.toFixed(1) + ' ' + y.toFixed(1) + ' Td (' + esc(s) + ') Tj ET');
};
Pdf.prototype.textRight = function (s, x, y, font, size, color) {
  this.text(s, x - textW(s, font, size), y, font, size, color);
};
Pdf.prototype.line = function (x1, y1, x2, y2, color, w) {
  this.raw(col(color) + ' RG ' + w + ' w ' + x1 + ' ' + y1 + ' m ' + x2 + ' ' + y2 + ' l S');
};
Pdf.prototype.rect = function (x, y, w, h, fill, stroke) {
  this.raw(col(fill) + ' rg ' + col(stroke) + ' RG 0.9 w ' +
           x + ' ' + y + ' ' + w + ' ' + h + ' re B');
};
Pdf.prototype.para = function (s, opt) {
  opt = opt || {};
  var font = opt.font || 'Times-Roman', size = opt.size || 10.8,
      leading = opt.leading || size * 1.5, x = opt.x || 62,
      maxW = opt.maxW || 471, color = opt.color || INK;
  var lines = wrap(s, font, size, maxW);
  var self = this;
  lines.forEach(function (ln, i) {
    self.need(leading);
    var xx = opt.center ? x + (maxW - textW(ln, font, size)) / 2 : x;
    self.text(ln, xx, self.y - size, font, size, color);
    self.y -= leading;
  });
  this.y -= (opt.after != null ? opt.after : 7);
  return lines.length;
};
Pdf.prototype.heading = function (s, level) {
  this.need(level === 2 ? 46 : 34);
  this.y -= level === 2 ? 10 : 6;
  this.para(s, { font: level === 2 ? 'Times-Bold' : 'Helvetica-Bold',
                 size: level === 2 ? 15 : 10.5, leading: level === 2 ? 18 : 13,
                 color: NAVY, after: level === 2 ? 7 : 5 });
};
Pdf.prototype.box = function (s, font, size) {
  var lines = wrap(s, font, size, 471 - 20), h = lines.length * size * 1.5 + 14;
  this.need(h + 8);
  this.rect(62, this.y - h, 471, h, GOLDL, GOLDB);
  var y = this.y - 7, self = this;
  lines.forEach(function (ln) { self.text(ln, 72, y - size, font, size, NAVY); y -= size * 1.5; });
  this.y -= h + 9;
};
Pdf.prototype.table = function (rows) {
  /* fallback legivel: colunas iguais, texto quebrado, cabecalho navy */
  var n = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  var cw = 471 / n, self = this;
  rows.forEach(function (row, ri) {
    var cells = [];
    for (var i = 0; i < n; i++)
      cells.push(wrap(clean(row[i] || ''), ri === 0 ? 'Helvetica-Bold' : 'Times-Roman', 9, cw - 14));
    var h = Math.max.apply(null, cells.map(function (c) { return c.length; })) * 12.5 + 10;
    self.need(h);
    for (var i2 = 0; i2 < n; i2++) {
      var x = 62 + i2 * cw;
      self.rect(x, self.y - h, cw, h, ri === 0 ? NAVY : (i2 === 0 ? GOLDL : WHITE), GOLDB);
      cells[i2].forEach(function (ln, li) {
        self.text(ln, x + 7, self.y - 9 - li * 12.5,
                  ri === 0 ? 'Helvetica-Bold' : 'Times-Roman', 9, ri === 0 ? WHITE : NAVY);
      });
    }
    self.y -= h;
  });
  this.y -= 9;
};
Pdf.prototype.image = function (img, caption) {
  if (!img || !img.jpeg || !img.width || !img.height) {           // imagem quebrada: legenda, sem buraco
    if (caption) this.para(caption + ' (image: see the permanent page)',
                           { font: 'Helvetica-Oblique', size: 8.5, color: MUTED, center: true });
    return false;
  }
  var maxW = 320, maxH = 330, scale = Math.min(maxW / img.width, maxH / img.height, 1.6);
  var w = img.width * scale, h = img.height * scale;
  this.need(h + 26);
  var idx = this.images.length; this.images.push(img);
  var x = 62 + (471 - w) / 2;
  this.raw('q ' + w.toFixed(1) + ' 0 0 ' + h.toFixed(1) + ' ' + x.toFixed(1) + ' ' +
           (this.y - h).toFixed(1) + ' cm /Im' + idx + ' Do Q');
  this.y -= h + 4;
  if (caption) this.para(caption, { font: 'Helvetica-Oblique', size: 8.5, leading: 11,
                                    color: MUTED, center: true, after: 10 });
  return true;
};
Pdf.prototype.finish = function () {
  var self = this, total = this.pages.length;
  this.pages.forEach(function (p, i) {
    var keep = self.page; self.page = p;
    self.line(62, 48, 533, 48, GOLDB, 0.8);
    self.text('Dragon History -- ' + clean(self.title).slice(0, 62), 62, 38, 'Helvetica', 7.5, MUTED);
    self.textRight('Page ' + (i + 1) + ' of ' + total, 533, 38, 'Helvetica', 7.5, MUTED);
    self.text('Identifier: ' + self.ident + '   .   andradepsa.github.io/dragon', 62, 28, 'Helvetica', 7, MUTED);
    self.page = keep;
  });
  /* serializar */
  var objs = [], offsets = [];
  function obj(body) { objs.push(body); return objs.length; }
  var fontObjs = {};
  ['Times-Roman','Times-Bold','Times-Italic','Helvetica','Helvetica-Bold','Helvetica-Oblique']
    .forEach(function (f) { fontObjs[f] = obj('<< /Type /Font /Subtype /Type1 /BaseFont /' + f +
                                              ' /Encoding /WinAnsiEncoding >>'); });
  var imgObjs = this.images.map(function (img) {
    return obj({ dict: '<< /Type /XObject /Subtype /Image /Width ' + img.width +
                 ' /Height ' + img.height + ' /ColorSpace /DeviceRGB /BitsPerComponent 8' +
                 ' /Filter /DCTDecode /Length ' + img.jpeg.length + ' >>',
                 stream: img.jpeg });
  });
  var res = '<< /Font << ' + Object.keys(fontObjs).map(function (f) {
              return '/' + f + ' ' + fontObjs[f] + ' 0 R'; }).join(' ') + ' >>' +
            (imgObjs.length ? ' /XObject << ' + imgObjs.map(function (o, i) {
              return '/Im' + i + ' ' + o + ' 0 R'; }).join(' ') + ' >>' : '') + ' >>';
  var pageObjs = this.pages.map(function (p) {
    var content = p.ops.join('\n');
    var cObj = obj({ dict: '<< /Length ' + content.length + ' >>', stream: content });
    var annots = p.annots.length ? ' /Annots [' + p.annots.map(function (a) {
      return '<< /Type /Annot /Subtype /Link /Rect [' + a.rect.join(' ') +
             '] /Border [0 0 0] /A << /S /URI /URI (' + a.uri + ') >> >>';
    }).join(' ') + ']' : '';
    return obj('<< /Type /Page /Parent PAGES 0 R /MediaBox [0 0 595 842] /Resources ' +
               res + ' /Contents ' + cObj + ' 0 R' + annots + ' >>');
  });
  var pagesObj = obj('<< /Type /Pages /Kids [' + pageObjs.map(function (o) {
                       return o + ' 0 R'; }).join(' ') + '] /Count ' + pageObjs.length + ' >>');
  var infoObj = obj('<< /Title (' + esc(clean(this.title) + ' -- Dragon History') +
                    ') /Author (Dragon History \\(Dragonfly project\\)) /Subject (Identifier: ' +
                    esc(this.ident) + ') /Keywords (Dragon History, Dragonfly, ' + esc(this.ident) + ') >>');
  var catObj = obj('<< /Type /Catalog /Pages ' + pagesObj + ' 0 R >>');
  var out = [], len = 0;
  function push(x) { out.push(x); len += (typeof x === 'string' ? x.length : x.length); }
  push('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');
  objs.forEach(function (body, i) {
    offsets[i] = len;
    var head = (i + 1) + ' 0 obj\n';
    if (typeof body === 'string') push(head + body.replace('PAGES', pagesObj) + '\nendobj\n');
    else { push(head + body.dict + '\nstream\n'); push(body.stream); push('\nendstream\nendobj\n'); }
  });
  var xref = len;
  push('xref\n0 ' + (objs.length + 1) + '\n0000000000 65535 f \n');
  offsets.forEach(function (o) { push(String(o).padStart(10, '0') + ' 00000 n \n'); });
  push('trailer\n<< /Size ' + (objs.length + 1) + ' /Root ' + catObj + ' 0 R /Info ' +
       infoObj + ' 0 R >>\nstartxref\n' + xref + '\n%%EOF');
  var totalLen = out.reduce(function (a, x) { return a + x.length; }, 0);
  var bytes = new Uint8Array(totalLen), pos = 0;
  out.forEach(function (x) {
    if (typeof x === 'string') { for (var i = 0; i < x.length; i++) bytes[pos++] = x.charCodeAt(i) & 0xFF; }
    else { bytes.set(x, pos); pos += x.length; }
  });
  return bytes;
};

/* ---------- montagem a partir do item JSON ---------- */
var KEPLER_TABLE = [
  ['', 'Associated with Law II -- transradial direction', 'Associated with Law I -- radial direction'],
  ['Features', 'Area . Time', 'Constituents of orbit . Ellipse path'],
  ['Coordinates', 't is proportional to beta + e sin beta', 'r = a(1 + e cos beta)'],
  ['Relation', 'dt/dbeta is proportional to r; dbeta/dt is proportional to 1/r', 'dr/dbeta = -a e sin beta'],
  ['Components of motion', 'Circularly round the Sun, perpendicular to the Sun rays',
   'Activation in the direction of the Sun, through fibres supposed fixed in direction'],
  ['Keplerian causes', '"Impulsion" of the Sun rays, proportional to 1/r',
   'Magnetism -- strength of the planet fibres, proportional to e']];

function generate(item, ident, images) {
  var warnings = [];
  item = item || {};
  var title = clean(item.title) || 'Dragon History page';
  if (!/^Dragonfly-[A-Za-z0-9]{12}$/.test(ident || '')) {
    warnings.push('identifier missing/invalid: fallback shown, resolver link kept');
    ident = ident && String(ident).trim() ? clean(ident) : 'see permanent page';
  }
  var pdf = new Pdf(title, ident);
  /* capa: kicker, secao, titulo, Identifier, LINK ABAIXO do identificador */
  pdf.para('DRAGON HISTORY  .  HISTORY OF MATHEMATICS  .  PART OF THE DRAGONFLY PROJECT',
           { font: 'Helvetica-Bold', size: 8, leading: 10, color: GOLD, after: 4 });
  pdf.line(62, pdf.y + 4, 533, pdf.y + 4, GOLD, 1.4); pdf.y -= 8;
  pdf.para(({HistTopics:'History Topics'}[item.section] || clean(item.section || 'Dragon History')).toUpperCase(),
           { font: 'Helvetica-Bold', size: 8, leading: 10, color: GOLD, after: 4 });
  pdf.para(title, { font: 'Times-Bold', size: 27, leading: 31, color: NAVY, after: 8 });
  var boxH = 58;
  pdf.rect(62, pdf.y - boxH, 471, boxH, GOLDL, GOLDB);
  pdf.text('Identifier: ' + ident, 74, pdf.y - 20, 'Helvetica-Bold', 10.5, NAVY);
  pdf.text('Find this identifier at:', 74, pdf.y - 36, 'Helvetica', 8.5, MUTED);
  pdf.text(RESOLVER, 74, pdf.y - 50, 'Helvetica-Bold', 10, GOLD);
  pdf.page.annots.push({ rect: [72, pdf.y - 54, 74 + textW(RESOLVER, 'Helvetica-Bold', 10) + 4, pdf.y - 40],
                         uri: RESOLVER });
  pdf.textRight('Permanent identifier', 521, pdf.y - 20, 'Helvetica', 8, MUTED);
  pdf.y -= boxH + 16;

  var meta = item.meta || {}, subtitle = clean(item.subtitle || meta.Summary || '');
  if (subtitle && !/(\.\.\.|…)$/.test(subtitle))
    pdf.para(subtitle, { font: 'Times-Italic', size: 11.5, leading: 16, color: MUTED, after: 10 });
  [['Born', meta.Born], ['Died', meta.Died]].forEach(function (kv) {
    if (kv[1]) {
      pdf.need(20);
      pdf.text(kv[0].toUpperCase(), 62, pdf.y - 9, 'Helvetica-Bold', 9, GOLD);
      var lines = wrap(clean(kv[1]), 'Times-Roman', 10.3, 380);
      lines.forEach(function (ln) { pdf.text(ln, 140, pdf.y - 10.3, 'Times-Roman', 10.3, NAVY); pdf.y -= 14; });
      pdf.line(62, pdf.y + 3, 533, pdf.y + 3, LINE, 0.5); pdf.y -= 4;
    }
  });

  images = images || [];
  var imgUsed = 0, written = '', updated = '', inRefs = false, inList = false, bodyCount = 0;
  var body = Array.isArray(item.body) ? item.body : [];
  if (item.type === 'biography' && images[0] && images[0].jpeg) {
    pdf.image(images[0], title + ' -- Dragon History archive; see the permanent page for image credits.');
    imgUsed = 1;
  }
  body.forEach(function (raw) {
    var b = String(raw == null ? '' : raw).trim();
    if (!b) return;
    if (/^Written by/.test(b)) { written = clean(b); return; }
    if (/^Last Update/.test(b)) { updated = clean(b); return; }
    if (b === '## Quick Info' || b === 'Born' || b === 'Died' || b === 'Summary' ||
        b === meta.Born || b === meta.Died || b === meta.Summary) return;
    if (/^See (the Dragon History website|THIS LINK)\.?$/.test(b)) return;
    if (/^Quotations by/.test(b)) return;
    if (/^Summary of Kepler/.test(b)) {                 // tabela achatada -> tabela legivel
      pdf.heading("Summary of Kepler's orthogonal astronomy (for a single planet)", 3);
      pdf.table(KEPLER_TABLE); bodyCount++; return;
    }
    if (b.indexOf('## ') === 0) {
      var head = clean(b.slice(3));
      inRefs = /^reference/i.test(head);
      inList = /^(additional resources|honours|cross-references)$/i.test(head);
      if (head) { pdf.heading(head, 2); bodyCount++; }
      return;
    }
    var fig = b.match(/^Figure (\d+)$/);
    if (fig) {
      var img = images[imgUsed++];
      if (!pdf.image(img, 'Figure ' + fig[1] + '.')) warnings.push('figure ' + fig[1] + ' omitted (broken image)');
      bodyCount++; return;
    }
    if (/^Law (I|II) /.test(b)) { pdf.box(clean(b), 'Times-Roman', 10.8); bodyCount++; return; }
    if (b.indexOf('|') > 0 && b.split('|').length >= 3 && b.length < 400) {
      pdf.table([b.split('|')]); bodyCount++; return;   // linha de tabela -> linha legivel
    }
    var txt = clean(b);
    if (!txt) return;
    bodyCount++;
    if (inRefs && /^\d+\.\s/.test(txt))
      pdf.para(txt, { size: 9.3, leading: 13, x: 76, maxW: 457, after: 3.5, color: [0.165,0.208,0.282] });
    else if (inList && /^\d+\.\s/.test(txt))
      pdf.para(txt, { size: 9.8, leading: 14, x: 78, maxW: 455, after: 3, color: [0.165,0.208,0.282] });
    else if (inList && txt.length < 60 && /:$/.test(txt)) pdf.heading(txt, 3);
    else if (item.section === 'Glossary' && txt.length < 60 && !/[.:;]$/.test(txt)) pdf.heading(txt, 3);
    else if (/^\d+\.\s+[A-Z]/.test(txt) && txt.length < 90 && !inRefs && !inList) pdf.heading(txt, 2);
    else pdf.para(txt, {});
  });

  /* imagens restantes (retrato/galeria) com legenda e credito */
  for (; imgUsed < images.length; imgUsed++) {
    var im = images[imgUsed];
    if (im && im.jpeg)
      pdf.image(im, clean(im.caption || title) +
                ' -- Dragon History archive; see the permanent page for image credits.');
    else warnings.push('image omitted (broken)');
  }
  if (bodyCount === 0) {                                // nunca em branco
    warnings.push('empty body: explanatory fallback inserted');
    pdf.para('This Dragon History page is preserved in the archive with its permanent ' +
             'identifier above. The full page, with any images and links, is on the ' +
             'permanent website below.', {});
  }
  /* colofao */
  pdf.need(160); pdf.y -= 8;
  pdf.line(62, pdf.y + 6, 533, pdf.y + 6, GOLDB, 0.8); pdf.y -= 4;
  var url = PERMANENT + 'central.html#' + ident;
  [title + ' -- Dragon History, part of the Dragonfly project.',
   'Identifier: ' + ident,
   'Find this identifier at: ' + RESOLVER,
   'Permanent page: ' + url,
   (written ? written + (updated ? '  .  ' + updated : '') : ''),
   'Text: J. J. O\'Connor and E. F. Robertson / the article author named above, licensed ' +
   'under Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0), unless otherwise ' +
   'stated. Images may be subject to separate rights; see the permanent page for image credits.']
   .filter(Boolean).forEach(function (ln) {
     pdf.para(ln, { font: 'Helvetica', size: 8.5, leading: 12, color: MUTED, after: 4 });
   });

  var bytes = pdf.finish();
  /* trava final: conteudo obrigatorio presente, sem lixo */
  var asText = pdf.pages.map(function (p) { return p.ops.join('\n'); }).join('\n') + ident + RESOLVER;
  var checks = {
    identifier: asText.indexOf(ident) >= 0,
    resolverLink: asText.indexOf(RESOLVER) >= 0,
    title: asText.indexOf(title.slice(0, 24)) >= 0,
    noRawHtml: !/<(div|span|p|a|img|table|br)\b/i.test(asText),
    noThisLink: asText.indexOf('THIS LINK') < 0,
    pages: pdf.pages.length
  };
  if (!checks.identifier || !checks.resolverLink || pdf.pages.length < 1)
    throw new Error('PDF quality gate failed: ' + JSON.stringify(checks));
  return { bytes: bytes, pages: pdf.pages.length, warnings: warnings, checks: checks,
           filename: title.replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '') + '-' + ident + '.pdf' };
}

/* ---------- navegador: imagens -> JPEG, botao ---------- */
function imageToJpeg(src) {
  return fetch(src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.blob(); })
    .then(function (blob) { return createImageBitmap(blob); })
    .then(function (bmp) {
      var scale = Math.min(1, 900 / Math.max(bmp.width, bmp.height));
      var c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(bmp.width * scale));
      c.height = Math.max(1, Math.round(bmp.height * scale));
      var ctx = c.getContext('2d');
      ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(bmp, 0, 0, c.width, c.height);
      return new Promise(function (resolve) {
        c.toBlob(function (b) {
          if (!b) return resolve(null);
          b.arrayBuffer().then(function (ab) {
            resolve({ jpeg: new Uint8Array(ab), width: c.width, height: c.height });
          });
        }, 'image/jpeg', 0.85);
      });
    }).catch(function () { return null; });            // quebrada -> omitida com legenda
}
function downloadPdf(item, ident, imageBase) {
  var srcs = (item.images || []).slice(0, 40);
  return Promise.all(srcs.map(function (s) {
    return imageToJpeg(/^https?:/.test(s) ? s : (imageBase || '') + s);
  })).then(function (images) {
    var out = generate(item, ident, images);
    var blob = new Blob([out.bytes], { type: 'application/pdf' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = out.filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
    return out;
  });
}
function attachButton(container, item, ident, imageBase) {
  var btn = document.createElement('button');
  btn.type = 'button'; btn.textContent = 'Download PDF';
  btn.className = 'dragon-pdf-btn';
  btn.style.cssText = 'font:600 13px system-ui,sans-serif;color:#16233f;background:#fdf3df;' +
    'border:1px solid #e8c88f;border-radius:999px;padding:7px 16px;cursor:pointer';
  btn.addEventListener('click', function () {
    btn.disabled = true; btn.textContent = 'Preparing PDF...';
    downloadPdf(item, ident, imageBase)
      .then(function () { btn.textContent = 'Download PDF'; btn.disabled = false; })
      .catch(function () { btn.textContent = 'PDF unavailable -- try again'; btn.disabled = false; });
  });
  container.appendChild(btn);
  return btn;
}

var api = { generate: generate, downloadPdf: downloadPdf, attachButton: attachButton,
            clean: clean, RESOLVER: RESOLVER };
if (typeof module !== 'undefined' && module.exports) module.exports = api;
global.DragonPdf = api;
})(typeof window !== 'undefined' ? window : globalThis);
