// Run after python3 tools/build_site.py. Uses the actual deployed JS and index.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {prepare, search} = require('../../site/search.js');
const site = path.resolve(__dirname, '../../site');
const home = fs.readFileSync(path.join(site, 'index.html'), 'utf8');
const embedded = home.match(/<script type="application\/json" id="search-data">(.*?)<\/script>/s);
const pages = prepare(embedded ? JSON.parse(embedded[1]) : require('../../site/search-index.json'));

test('搜索结果链接指向真实小节，摘要有正文', () => {
  for (const [query, page, section] of [
    ['UART ORE 队列满', 'uart-layer-loss', 'UART 的 ORE 和队列满怎么区分'],
    ['I²C最后一个字节 NACK', 'i2c-speedup-read-errors', 'I2C 最后一个字节的 NACK 是谁发的'],
    ['睡眠电流偏大', 'battery-standby-current', '电池设备待机电流过高与续航不足'],
    ['net-01 断网恢复', 'net01-offline-recovery', '零基础原理与最小实验'],
    ['probe defer', 'linux-driver-no-dev-node', '分支判据'],
    ['Rx buffer should be placed in a nocache memory region',
      'zephyr-stm32-uart-dma-nocache', '上游现象与证据'],
  ]) {
    const [first] = search(pages, query);
    assert.ok(first?.url.startsWith('docs/problems/' + page + '.html#'), query);
    assert.equal(first.heading, section, query);
    assert.ok(first.snippet.length && first.evidence.length, query);
  }
});

test('检查每一页的搜索锚点，评测与批次日志不参加搜索', () => {
  assert.ok(fs.existsSync(path.join(site, 'eval/README.html')));
  assert.ok(!fs.readdirSync(path.join(site, 'eval')).some(name => name.startsWith('holdout')));
  for (const page of pages) {
    assert.doesNotMatch(page.url, /^(eval\/|docs\/batch-log-)/);
    const html = fs.readFileSync(path.join(site, decodeURIComponent(page.url)), 'utf8');
    for (const {id} of page.sections) {
      if (id) assert.ok(html.includes('id="' + id + '"'), page.url + '#' + id);
    }
  }
});

test('多关键词取交集，缩写按词匹配，标点按字面处理', () => {
  const sample = prepare([{
    title: '接口', url: 'x.html', aliases: ['通信'], keywords: ['总线'],
    sections: [{heading: '阶段', id: 'stage', text: 'NACK C++ core'}]
  }]);
  for (const query of ['', '   ', 'ack', 'ORE', '通信 未知', '.*', '[x]']) {
    assert.deepEqual(search(sample, query), [], query);
  }
  assert.equal(search(sample, '通信 总线 C++ nack')[0].url, 'x.html#stage');
});
