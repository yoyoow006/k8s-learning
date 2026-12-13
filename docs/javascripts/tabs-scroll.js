// 顶部标签栏横向滚动增强：鼠标悬停在标签栏上滚动滚轮 → 横向滚动。
// 仅在标签栏实际溢出时接管，否则保持原生页面滚动。
// 使用事件委托，兼容 Material 的 instant loading（无需重新绑定）。
(function () {
  document.addEventListener('wheel', function (e) {
    if (e.deltaX || !e.deltaY) return;
    var t = e.target;
    var list = t && t.closest ? t.closest('.md-tabs__list') : null;
    if (!list || list.scrollWidth <= list.clientWidth) return;
    list.scrollLeft += e.deltaY;
    e.preventDefault();
  }, { passive: false });
})();
