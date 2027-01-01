// Each result points to one real heading in the rendered page.
function normalize(value) {
  const text = value.normalize('NFKC').trim();
  if (!/[%@]|\.device/i.test(text)) return text.toLowerCase();
  // 单字母说明符区分大小写，例如 systemd 的 %I 和 %i。
  const tokens = /((?<![a-z0-9_.@-])[a-z0-9_.-]+(?:@[a-z0-9_%.-]*\.service|\.device)(?![a-z0-9_.@-])|%[a-z](?![a-z0-9_]))/i;
  return text.split(tokens)
    .map((part, index) => index % 2 ? part : part.toLowerCase()).join('');
}

function termsFor(query) {
  // Keep identifiers such as NET-01, .su and C++ intact. Split Chinese and Latin
  // at script boundaries, so I²C地址 and I2C 地址 work the same way.
  const words = normalize(query).match(/[\p{Script=Han}]+|[^\p{Script=Han}\s,，。、;；:：?!？！()（）]+/gu) || [];
  const paths = [];
  const terms = [...new Set(words)].map(word => {
    // A kernel wait message can end in e.g. /dev/vda1... . Keep device
    // numbers and path components intact, even when the last one is numeric.
    const path = word.replace(/\.\.\.$/, '');
    if (/^(?:\/[a-z0-9_+.-]+){2,}$/.test(path)) {
      const exact = new RegExp('(?<![a-z0-9_./+-])' + path.replace(/[.+]/g, '\\$&')
        + '(?![a-z0-9_/+-]|\\.[a-z0-9_])');
      paths.push(exact);
      return exact;
    }
    const escaped = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (/^%[a-zA-Z]$/.test(word)) {
      return new RegExp('(?<!%)' + escaped + '(?![a-zA-Z0-9_])');
    }
    if (word.endsWith('.device') || (word.includes('@') && word.endsWith('.service'))) {
      return new RegExp('(?<![A-Za-z0-9_.@-])' + escaped + '(?![A-Za-z0-9_.@-])');
    }
    // 整项赋值须保留值的右边界，MainPID=0 不应命中 MainPID=01。
    if (/^[a-z][a-z0-9_]+=[a-z0-9_]+(?:-[a-z0-9_]+)*$/.test(word)) {
      return new RegExp('(?<![a-z0-9_])' + escaped + '(?![a-z0-9_/+-]|\\.[a-z0-9_])');
    }
    const start = /^[a-z0-9_]/.test(word) ? '(?<![a-z0-9_])' : '';
    const end = /[a-z_]$/.test(word) ? '(?![a-z0-9_])' : '';
    return new RegExp(start + escaped + end);
  });
  return {terms, paths};
}

function prepare(pages) {
  return pages.map(page => ({
    ...page,
    name: normalize(page.title),
    aliases: page.aliases.map(normalize),
    keywords: page.keywords.map(normalize),
    sections: page.sections.map(section => ({
      ...section, name: normalize(section.heading), body: normalize(section.text)
    }))
  }));
}

function search(pages, query) {
  // A kernel timestamp changes between boots. Match the message after it,
  // leaving numbers inside the message and timestamp-only queries intact.
  query = query.trim().replace(/^\[\s*\d+\.\d+\]\s+(?=\S)/u, '');
  const {terms, paths} = termsFor(query);
  if (!terms.length) return [];
  const phrase = normalize(query);
  // A path and the following error often have a closing quote and colon
  // between them. Prefer that evidence over hits in different index rows.
  const pathError = paths.length === 1 && terms[0] === paths[0] && terms.length > 1
    ? new RegExp(paths[0].source + "['\"]?:?\\s+" + terms.slice(1).map(t => t.source).join('\\s+'))
    : null;
  const results = [];
  for (const page of pages) {
    let score = 0;
    // Every keyword must occur on this page. Prefer names, then co-occurrence
    // in a single section, over scattered mentions in long documents.
    const matches = terms.every(term => {
      if (term.test(page.name)) score += 10;
      else if (page.aliases.some(s => term.test(s))) score += 8;
      else if (page.keywords.some(s => term.test(s))) score += 5;
      else return page.sections.some(s => term.test(s.name) || term.test(s.body));
      return true;
    });
    if (!matches) continue;
    if (page.name === phrase || page.aliases.includes(phrase)) score += 24;
    let best = null, max = -1;
    // A generic heading on the same page must not outrank the section
    // containing the requested path. Allow metadata-only and split matches.
    const specific = paths.length ? page.sections.filter(section =>
      paths.every(term => term.test(section.name) || term.test(section.body))) : [];
    for (const section of specific.length ? specific : page.sections) {
      // A title may have no paragraph of its own. Let the first useful
      // paragraph win when the only hit is in metadata or a bare h1.
      let weight = section.body ? 1 : 0;
      for (const term of terms) {
        if (section.name !== page.name && term.test(section.name)) weight += 6;
        if (term.test(section.body)) weight += 4;
      }
      if (section.body.includes(phrase) || pathError?.test(section.body)
          || (section.name !== page.name && section.name.includes(phrase))) weight += 3;
      if (weight > max) {
        best = section;
        max = weight;
      }
    }
    const url = page.url + (best.id ? '#' + encodeURIComponent(best.id) : '');
    const positions = terms.map(term => best.body.search(term)).filter(i => i >= 0);
    const pos = positions.length ? Math.min(...positions) : 0;
    const start = Math.max(0, pos - 28);
    const snippet = (start ? '…' : '') + best.text.slice(start, start + 115)
                  + (best.text.length > start + 115 ? '…' : '');
    results.push({title: page.title, url, heading: best.heading, snippet,
                  evidence: page.evidence, score: score + max});
  }
  return results.sort((a, b) => b.score - a.score);
}

async function loadIndex() {
  const response = await fetch('search-index.json');
  if (!response.ok) throw new Error('index');
  return response.json();
}

async function initSearch() {
  const field = document.getElementById('query');
  const results = document.getElementById('results');
  const status = document.getElementById('search-status');
  function element(tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  }
  try {
    const embedded = document.getElementById('search-data');
    const pages = prepare(embedded ? JSON.parse(embedded.textContent) : await loadIndex());
    function update() {
      results.replaceChildren();
      const query = field.value.trim();
      if (!query) {
        status.textContent = '可搜标题、别名和正文，用空格组合关键词。';
        return;
      }
      const found = search(pages, query);
      status.textContent = found.length
        ? `找到 ${found.length} 页${found.length > 50 ? '，显示前 50 页' : ''}`
        : '没有匹配页面。请减少关键词，或把现象和设备名用空格分开。';
      for (const item of found.slice(0, 50)) {
        const li = document.createElement('li');
        const link = element('a', item.title);
        link.href = item.url;
        if (item.heading && item.heading !== item.title) link.append(' › ' + item.heading);
        li.append(link);
        if (item.evidence) li.append(element('small', item.evidence));
        if (item.snippet) li.append(element('p', item.snippet));
        results.append(li);
      }
    }
    field.addEventListener('input', update);
    for (const button of document.querySelectorAll('.examples button')) {
      button.addEventListener('click', () => {
        field.value = button.textContent;
        field.focus();
        update();
      });
    }
    update(); // Includes text entered while the index was loading.
  } catch (_) {
    status.textContent = '搜索索引加载失败。可用 --offline 重新构建，或从下方问题页进入。';
  }
}

if (typeof module !== 'undefined') module.exports = {prepare, search};
else initSearch();
