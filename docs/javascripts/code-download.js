// 为每个代码块注入「下载」按钮，文件名委托 filename.js 推导。
// 兼容 Material 的 instant loading：用 document$ 订阅，回退到 DOMContentLoaded。
(function () {
  function addDownloadButtons() {
    var blocks = document.querySelectorAll('.highlight');
    if (!blocks.length) return;
    blocks.forEach(function (block, i) {
      if (block.querySelector('.md-download-btn')) return; // 已处理
      var codeEl = block.querySelector('pre code, code');
      if (!codeEl) return;
      var text = codeEl.textContent;
      var langMatch = (codeEl.className.match(/language-([a-z0-9]+)/i) || [null, '']);
      var lang = langMatch[1];
      var filename = (typeof window !== 'undefined' && window.deriveFilename)
        ? window.deriveFilename(text, lang, i + 1)
        : ('snippet-' + String(i + 1).padStart(2, '0') + '.txt');

      var btn = document.createElement('button');
      btn.className = 'md-download-btn md-icon';
      btn.type = 'button';
      btn.title = '下载 ' + filename;
      btn.setAttribute('aria-label', '下载代码文件 ' + filename);
      btn.innerHTML =
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M5 20h14v-2H5m14-9h-4V3H9v6H5l7 7 7-7z"/></svg>';
      btn.addEventListener('click', function () {
        var blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      });
      block.appendChild(btn);
    });
  }

  if (typeof document$ !== 'undefined') {
    document$.subscribe(addDownloadButtons);
  } else if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', addDownloadButtons);
  }
})();
