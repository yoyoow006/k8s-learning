// 代码块 → 下载文件名 的纯函数推导。
// 不依赖 DOM，浏览器与 node 均可运行。
(function () {
  function normalizeLang(lang) {
    return String(lang || '').toLowerCase().replace(/^language-/, '').trim();
  }

  // 从 K8s YAML 的 metadata 块里取 name
  function extractK8sName(code) {
    var lines = String(code || '').split('\n');
    var inMeta = false;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      if (/^metadata:\s*$/.test(line)) { inMeta = true; continue; }
      if (inMeta) {
        if (/^\S/.test(line)) break; // 缩进结束，离开 metadata
        var m = line.match(/^\s+name:\s*([^\s#]+)/);
        if (m) return m[1];
      }
    }
    return null;
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  function deriveFilename(codeText, lang, index) {
    var idx = pad2(index || 1);
    var norm = normalizeLang(lang);
    var code = codeText || '';

    if (norm === 'yaml' || norm === 'yml') {
      var name = extractK8sName(code);
      if (name) return name + '.yaml';
      var kind = code.match(/kind:\s*([A-Za-z0-9]+)/);
      if (kind) return kind[1].toLowerCase() + '.yaml';
      return 'snippet-' + idx + '.yaml';
    }
    if (['bash', 'shell', 'sh', 'zsh', 'console'].indexOf(norm) >= 0) return 'commands-' + idx + '.sh';
    if (norm === 'json') return 'data-' + idx + '.json';
    if (norm === 'python' || norm === 'py') return 'script-' + idx + '.py';
    if (norm === 'go' || norm === 'golang') return 'main-' + idx + '.go';
    return 'snippet-' + idx + '.txt';
  }

  // 浏览器全局
  if (typeof window !== 'undefined') window.deriveFilename = deriveFilename;
  // node/UMD 导出
  if (typeof module !== 'undefined' && module.exports) module.exports = { deriveFilename: deriveFilename };
})();
