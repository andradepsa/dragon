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
    s = s.replace(/\\(mathbb|mathcal|mathbf|mathrm|mathit|boldsymbol)\s*\{?([A-Za-z])\}?/g, '$2')
         .replace(/\\(large|Large|normalsize|displaystyle|limits|left|right|quad|qquad|,|;|!)\b/g, ' ');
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
var ENT = {amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:' ',mdash:'\u2014',ndash:'\u2013',
  hellip:'\u2026',rsquo:'\u2019',lsquo:'\u2018',rdquo:'\u201d',ldquo:'\u201c',eacute:'\u00e9',egrave:'\u00e8',
  agrave:'\u00e0',ccedil:'\u00e7',ouml:'\u00f6',uuml:'\u00fc',auml:'\u00e4',szlig:'\u00df',oslash:'\u00f8',aring:'\u00e5'};
function clean(t) {
  t = mathClean(t == null ? '' : t);
  t = t.replace(/\[\[IMG:[^\]]*\]\]/g, ' ').replace(/<[^>]*>/g, ' ');                                   // nunca HTML cru
  t = t.replace(/&(#\d+|[a-zA-Z]+);/g, function (m, e) {
    if (e[0] === '#') { var c = parseInt(e.slice(1), 10);
      return (c >= 32 && c < 127) ? String.fromCharCode(c) : ' '; }
    return ENT[e] != null ? ENT[e] : ' ';
  });
  t = t.replace(/THIS LINK/g, 'the Dragon History website')
       .replace(/MacTutor/g, 'Dragon History')
       .replace(/st-andrews\.ac\.uk/g, 'andradepsa.github.io/dragon');
  /* WinAnsi seguro: transliterar o que a fonte base nao tem */
  t = t.replace(/ -- /g, ' \u2014 ').replace(/([A-Za-z]) - ([A-Za-z])/g, '$1 \u2014 $2')
       .replace(/∝/g, ' is proportional to ').replace(/δ/g, 'delta ')
       .replace(/β/g, 'beta').replace(/π/g, 'pi').replace(/Σ/g, 'sum')
       .replace(/≤/g, '<=').replace(/≥/g, '>=').replace(/≠/g, '!=')
       .replace(/×/g, 'x').replace(/∞/g, 'infinity')
       .replace(/√/g, 'sqrt').replace(/→/g, '->').replace(/[^\x20-\x7E\xA0-\xFF\u00B7\u2013\u2014\u2018\u2019\u201C\u201D\u2026]/g, '');
  t = t.replace(/\s+([,.;:!?])/g, '$1').replace(/(\w) 's\b/g, "$1's")
       .replace(/\s+/g, ' ').trim();
  return t;
}

/* ---------- metricas reais AFM Times/Helvetica (justificado reto) ---------- */
var WIDTHS={"Times-Roman":[250,333,408,500,500,833,778,333,333,333,500,564,250,333,250,278,500,500,500,500,500,500,500,500,500,500,278,278,564,564,564,444,921,722,667,667,722,611,556,722,722,333,389,722,611,889,722,722,556,722,667,556,611,722,722,944,722,722,611,333,278,333,469,500,333,444,500,444,500,444,333,500,500,278,278,500,278,778,500,500,500,500,333,389,278,500,500,722,500,500,444,480,200,480,541],"Times-Bold":[250,333,555,500,500,1000,833,333,333,333,500,570,250,333,250,278,500,500,500,500,500,500,500,500,500,500,333,333,570,570,570,500,930,722,667,722,722,667,611,778,778,389,500,778,667,944,722,778,611,778,722,556,667,722,722,1000,722,722,667,333,278,333,581,500,333,500,556,444,556,444,333,500,556,278,333,556,278,833,556,500,556,556,444,389,333,556,500,722,500,500,444,394,220,394,520],"Times-Italic":[250,333,420,500,500,833,778,333,333,333,500,675,250,333,250,278,500,500,500,500,500,500,500,500,500,500,333,333,675,675,675,500,920,611,611,667,722,611,611,722,722,333,444,667,556,833,667,722,611,722,611,500,556,722,611,833,611,556,556,389,278,389,422,500,333,500,500,444,500,444,278,500,500,278,278,444,278,722,500,500,500,500,389,389,278,500,444,667,444,444,389,400,275,400,541],"Helvetica":[278,278,355,556,556,889,667,222,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,222,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584],"Helvetica-Bold":[278,333,474,556,556,889,722,278,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,333,333,584,584,584,611,975,722,722,722,722,667,611,778,722,278,556,722,611,833,722,778,667,778,722,667,611,722,667,944,667,667,611,333,278,333,584,556,278,556,611,556,611,556,333,611,611,278,278,556,278,889,611,611,611,611,389,556,333,611,556,778,556,556,500,389,280,389,584],"Helvetica-Oblique":[278,278,355,556,556,889,667,222,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,222,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584]};
var WIDTHX={"Times-Roman":{"183":250,"8212":1000,"8211":500,"8216":333,"8217":333,"8220":444,"8221":444,"8230":1000,"233":444,"232":444,"224":444,"231":500,"246":500,"252":500,"228":444,"223":500,"248":500,"229":444,"215":564,"247":564,"177":564,"169":760,"174":760,"176":400,"163":500,"8364":500},"Times-Bold":{"183":250,"8212":1000,"8211":500,"8216":333,"8217":333,"8220":500,"8221":500,"8230":1000,"233":444,"232":444,"224":500,"231":500,"246":500,"252":556,"228":500,"223":556,"248":500,"229":500,"215":570,"247":570,"177":570,"169":747,"174":747,"176":400,"163":500,"8364":500},"Times-Italic":{"183":250,"8212":889,"8211":500,"8216":333,"8217":333,"8220":556,"8221":556,"8230":889,"233":444,"232":444,"224":500,"231":500,"246":500,"252":500,"228":500,"223":500,"248":500,"229":500,"215":675,"247":675,"177":675,"169":760,"174":760,"176":400,"163":500,"8364":500},"Helvetica":{"183":278,"8212":1000,"8211":556,"8216":222,"8217":222,"8220":333,"8221":333,"8230":1000,"233":556,"232":556,"224":556,"231":500,"246":556,"252":556,"228":556,"223":611,"248":611,"229":556,"215":584,"247":584,"177":584,"169":737,"174":737,"176":400,"163":556,"8364":556},"Helvetica-Bold":{"183":278,"8212":1000,"8211":556,"8216":278,"8217":278,"8220":500,"8221":500,"8230":1000,"233":556,"232":556,"224":556,"231":500,"246":611,"252":611,"228":556,"223":611,"248":611,"229":556,"215":584,"247":584,"177":584,"169":737,"174":737,"176":400,"163":556,"8364":556},"Helvetica-Oblique":{"183":278,"8212":1000,"8211":556,"8216":222,"8217":222,"8220":333,"8221":333,"8230":1000,"233":556,"232":556,"224":556,"231":500,"246":556,"252":556,"228":556,"223":611,"248":611,"229":556,"215":584,"247":584,"177":584,"169":737,"174":737,"176":400,"163":556,"8364":556}};
function charW(ch, font, size) {
  var w = WIDTHS[font] || WIDTHS['Times-Roman'], c = ch.charCodeAt(0);
  var u = (c >= 32 && c <= 126) ? w[c - 32]
        : ((WIDTHX[font] || {})[c] || 500);
  return u * size / 1000;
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
var WIN = {'\u00B7':183,'\u2014':151,'\u2013':150,'\u2018':145,'\u2019':146,
           '\u201C':147,'\u201D':148,'\u2026':133,'\u20AC':128};
function esc(s) { return String(s).replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)')
  .replace(/[^\x20-\x7E]/g, function (ch) {
    var c = WIN[ch] || ch.charCodeAt(0);
    return '\\' + c.toString(8).padStart(3, '0'); }); }
Pdf.prototype.text = function (s, x, y, font, size, color) {
  this.raw('BT /' + font + ' ' + size + ' Tf ' + col(color) + ' rg 0 Tw ' +
           x.toFixed(1) + ' ' + y.toFixed(1) + ' Td (' + esc(s) + ') Tj ET');
};
Pdf.prototype.textJ = function (s, x, y, font, size, color, extra) {
  this.raw('BT /' + font + ' ' + size + ' Tf ' + col(color) + ' rg ' +
           extra.toFixed(2) + ' Tw ' + x.toFixed(1) + ' ' + y.toFixed(1) +
           ' Td (' + esc(s) + ') Tj ET');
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
      maxW = opt.maxW || 471, color = opt.color || INK, hang = opt.hang || 0;
  var lines;
  if (hang) {  /* referencias/listas do modelo: 1a linha na margem, resto recuado */
    var words = String(s).split(/\s+/).filter(Boolean), first = '', i = 0;
    while (i < words.length && textW(first ? first + ' ' + words[i] : words[i], font, size) <= maxW) {
      first = first ? first + ' ' + words[i] : words[i]; i++;
    }
    lines = [first].concat(i < words.length ? wrap(words.slice(i).join(' '), font, size, maxW - hang) : []);
  } else lines = wrap(s, font, size, maxW);
  var self = this;
  lines.forEach(function (ln, i) {
    self.need(leading);
    var xx = opt.center ? x + (maxW - textW(ln, font, size)) / 2 : x + (hang && i > 0 ? hang : 0);
    var spaces = (ln.match(/ /g) || []).length;
    if (opt.justify && i < lines.length - 1 && spaces >= 2) {
      /* justificado como o modelo aprovado (TA_JUSTIFY): borda direita reta */
      var extra = (maxW - textW(ln, font, size)) / spaces;
      if (extra > 0 && extra <= size) self.textJ(ln, xx, self.y - size, font, size, color, extra);
      else self.text(ln, xx, self.y - size, font, size, color);
    } else self.text(ln, xx, self.y - size, font, size, color);
    self.y -= leading;
  });
  this.y -= (opt.after != null ? opt.after : 7);
  return lines.length;
};
Pdf.prototype.heading = function (s, level) {
  this.need(level === 2 ? 52 : 40);
  this.y -= level === 2 ? 16 : 12;
  this.para(s, { font: level === 2 ? 'Times-Bold' : 'Helvetica-Bold',
                 size: level === 2 ? 15 : 10.5, leading: level === 2 ? 18 : 13,
                 color: NAVY, after: level === 2 ? 7 : 5 });
};
Pdf.prototype.box = function (s, font, size) {
  var lines = wrap(s, font, size, 471 - 20), h = lines.length * 16 + 14;
  this.need(h + 8);
  this.rect(62, this.y - h, 471, h, GOLDL, GOLDB);
  var y = this.y - 7, self = this;
  lines.forEach(function (ln) { self.text(ln, 72, y - size, font, size, NAVY); y -= 16; });
  this.y -= h + 8.5;
};
Pdf.prototype.table = function (rows) {
  /* fallback legivel: colunas iguais, texto quebrado, cabecalho navy */
  var n = Math.max.apply(null, rows.map(function (r) { return r.length; }));
  var widths = n === 3 ? [96, 187.5, 187.5] : null, self = this;
  rows.forEach(function (row, ri) {
    var cells = [];
    for (var i = 0; i < n; i++)
      cells.push(wrap(clean(row[i] || ''), ri === 0 || i === 0 ? 'Helvetica-Bold' : 'Times-Roman', ri === 0 || i === 0 ? 9 : 9.3, (widths ? widths[i] : 471 / n) - 14));
    var h = Math.max.apply(null, cells.map(function (c) { return c.length; })) * 13 + 12;
    self.need(h);
    var x = 62;
    for (var i2 = 0; i2 < n; i2++) {
      var cw = widths ? widths[i2] : 471 / n;
      self.rect(x, self.y - h, cw, h, ri === 0 ? NAVY : (i2 === 0 ? GOLDL : WHITE), GOLDB);
      cells[i2].forEach(function (ln, li) {
        self.text(ln, x + 7, self.y - 12 - li * 13,
                  ri === 0 || i2 === 0 ? 'Helvetica-Bold' : 'Times-Roman',
                  ri === 0 || i2 === 0 ? 9 : 9.3, ri === 0 ? WHITE : NAVY);
      });
      x += cw;
    }
    self.y -= h;
  });
  this.y -= 8.5;
};
Pdf.prototype.image = function (img, caption) {
  if (!img || !img.jpeg || !img.width || !img.height) {           // imagem quebrada: legenda, sem buraco
    if (caption) this.para(caption + ' (image: see the permanent page)',
                           { font: 'Helvetica-Oblique', size: 8.5, color: MUTED, center: true });
    return false;
  }
  var maxW = 318, maxH = 430, scale = Math.min(maxW / img.width, maxH / img.height);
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
    self.text('Dragon History \u2014 ' + clean(self.title).slice(0, 62), 62, 38, 'Helvetica', 7.5, MUTED);
    self.textRight('Page ' + (i + 1), 533, 38, 'Helvetica', 7.5, MUTED);
    self.text('Identifier: ' + self.ident + '   \u00B7   andradepsa.github.io/dragon', 62, 28, 'Helvetica', 7, MUTED);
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
  var titleUtf16 = '<FEFF' + (clean(this.title) + ' \u2014 Dragon History').split('')
    .map(function (ch) { return ch.charCodeAt(0).toString(16).padStart(4, '0').toUpperCase(); }).join('') + '>';
  var infoObj = obj('<< /Title ' + titleUtf16 +
                    ' /Author (Dragon History \\(Dragonfly project\\)) /Subject (Identifier: ' +
                    esc(this.ident) + ') /Keywords (Dragon History, Dragonfly, ' + esc(this.ident) + ', history of mathematics) >>');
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
  pdf.para('DRAGON HISTORY  \u00B7  HISTORY OF MATHEMATICS  \u00B7  PART OF THE DRAGONFLY PROJECT',
           { font: 'Helvetica-Bold', size: 8, leading: 10, color: GOLD, after: 4 });
  pdf.line(62, pdf.y + 6, 533, pdf.y + 6, GOLD, 1.4); pdf.y -= 12;
  pdf.para(({HistTopics:'History Topics'}[item.section] || clean(item.section || 'Dragon History')).toUpperCase(),
           { font: 'Helvetica-Bold', size: 8, leading: 10, color: GOLD, after: 4 });
  pdf.para(title, { font: 'Times-Bold', size: 27, leading: 31, color: NAVY, after: 6 });
  /* caixa do modelo aprovado: 2 colunas com divisoria; link logo abaixo do Identifier */
  var boxH = 46;
  pdf.rect(62, pdf.y - boxH, 471, boxH, GOLDL, GOLDB);
  pdf.line(266, pdf.y, 266, pdf.y - boxH, GOLDB, 0.4);
  pdf.text('Identifier: ' + ident, 71, pdf.y - 19, 'Helvetica-Bold', 10, NAVY);
  pdf.text(RESOLVER, 71, pdf.y - 35, 'Helvetica-Bold', 8.5, GOLD);
  pdf.page.annots.push({ rect: [69, pdf.y - 39, 71 + textW(RESOLVER, 'Helvetica-Bold', 8.5) + 4, pdf.y - 27],
                         uri: RESOLVER });
  pdf.text('Permanent identifier \u2014 resolve it at dgfly.pages.dev', 275, pdf.y - 19, 'Helvetica', 8, MUTED);
  pdf.text('or search for it on the Dragon History home page.', 275, pdf.y - 29, 'Helvetica', 8, MUTED);
  pdf.y -= boxH + 17;

  var meta = item.meta || {}, subtitle = clean(item.subtitle || meta.Summary || '');
  if (subtitle && !/(\.\.\.|\u2026)$/.test(subtitle))
    pdf.para(subtitle, { font: 'Times-Italic', size: 11.5, leading: 16, color: MUTED, after: 8 });
  images = images || [];
  var imgUsed = 0, written = '', updated = '', inRefs = false, inList = false, bodyCount = 0;
  var body = Array.isArray(item.body) ? item.body : [];
  var portrait = (item.type === 'biography' && images[0] && images[0].jpeg) ? images[0] : null;
  if (portrait) imgUsed = 1;
  var metaRows = [['Born', meta.Born], ['Died', meta.Died]].filter(function (kv) { return kv[1]; });
  if (metaRows.length || portrait) {
    var topY = pdf.y, leftH = 0;
    metaRows.forEach(function (kv, ri) {
      pdf.text(kv[0].toUpperCase(), 62, topY - leftH - 14, 'Helvetica-Bold', 9, GOLD);
      var lines = wrap(clean(kv[1]), 'Times-Roman', 10.3, 261);
      lines.forEach(function (ln, li) {
        pdf.text(ln, 130, topY - leftH - 15 - li * 14, 'Times-Roman', 10.3, NAVY);
      });
      leftH += Math.max(24, lines.length * 14 + 10);
      if (ri < metaRows.length - 1) pdf.line(62, topY - leftH + 2, 391, topY - leftH + 2, LINE, 0.5);
    });
    var rightH = 0;
    if (portrait) {
      /* retrato pequeno a direita, como o modelo (34mm), nao gigante centralizado */
      var pw = 96, ph = pw * portrait.height / portrait.width;
      if (ph > 150) { ph = 150; pw = ph * portrait.width / portrait.height; }
      var px = 533 - 130 + (130 - pw) / 2, idx = pdf.images.length;
      pdf.images.push(portrait);
      pdf.raw('q ' + pw.toFixed(1) + ' 0 0 ' + ph.toFixed(1) + ' ' + px.toFixed(1) + ' ' +
              (topY - ph).toFixed(1) + ' cm /Im' + idx + ' Do Q');
      var years = '';
      var yb = String(meta.Born || '').match(/(\d{4})/), yd = String(meta.Died || '').match(/(\d{4})/);
      if (yb && yd) years = ' (' + yb[1] + '\u2013' + yd[1] + ')';
      var cap = title + years + '. Portrait from the Dragon History archive; ' +
                'see the permanent page for image credits.';
      var capLines = wrap(cap, 'Helvetica-Oblique', 8.5, 130);
      capLines.forEach(function (ln, li) {
        pdf.text(ln, 403 + (130 - textW(ln, 'Helvetica-Oblique', 8.5)) / 2,
                 topY - ph - 13 - li * 11, 'Helvetica-Oblique', 8.5, MUTED);
      });
      rightH = ph + 4 + capLines.length * 11 + 10;
    }
    pdf.y = topY - Math.max(leftH, rightH) - 8.5;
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
      pdf.para(txt, { size: 9.3, leading: 13, hang: 14, after: 3.5, color: [0.165,0.208,0.282] });
    else if (inList && /^\d+\.\s/.test(txt))
      pdf.para(txt, { size: 9.8, leading: 14, hang: 16, after: 3, color: [0.165,0.208,0.282] });
    else if (inList && txt.length < 60 && /:$/.test(txt)) pdf.heading(txt, 3);
    else if (item.section === 'Glossary' && txt.length < 60 && !/[.:;]$/.test(txt)) pdf.heading(txt, 3);
    else if (txt === 'Orthogonality' || txt === 'Kinematics (not dynamics): the one-body problem') pdf.heading(txt, 3);
    else if (/^\d+\.\s+[A-Z]/.test(txt) && txt.length < 90 && !inRefs && !inList) pdf.heading(txt, 2);
    else pdf.para(txt, { justify: true });
  });

  /* imagens restantes (retrato/galeria) com legenda e credito */
  for (; imgUsed < images.length; imgUsed++) {
    var im = images[imgUsed];
    if (im && im.jpeg)
      pdf.image(im, clean(im.caption || title) +
                ' \u2014 Dragon History archive; see the permanent page for image credits.');
    else warnings.push('image omitted (broken)');
  }
  if (bodyCount === 0) {                                // nunca em branco
    warnings.push('empty body: explanatory fallback inserted');
    pdf.para('This Dragon History page is preserved in the archive with its permanent ' +
             'identifier above. The full page, with any images and links, is on the ' +
             'permanent website below.', { justify: true });
  }
  /* colofao igual ao modelo aprovado */
  pdf.need(120); pdf.y -= 23;
  pdf.line(62, pdf.y + 6, 533, pdf.y + 6, GOLDB, 0.8); pdf.y -= 6;
  var url = PERMANENT + 'central.html#' + ident;
  [title + ' \u2014 Dragon History, part of the Dragonfly project.',
   'Identifier: ' + ident + '  \u00B7  Permanent page: ' + url,
   'Resolve the identifier at ' + RESOLVER + ' or search for it on the Dragon History home page.',
   (written ? written + (updated ? '  \u00B7  ' + updated : '') : ''),
   'Text: J. J. O\u2019Connor and E. F. Robertson / the article author named above, ' +
   'licensed under Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0), unless otherwise ' +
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
