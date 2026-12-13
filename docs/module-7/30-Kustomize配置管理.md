<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 30 篇</div>
  <h1>不写模板！<br>图层叠加管多环境</h1>
  <p class="sub">Kustomize：一张底图，各环境贴贴纸，<br>想改哪里贴哪里</p>
  <svg viewBox="0 0 900 320">
    <!-- helm -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b2233" stroke="#8b5cf6" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#b39dff" font-size="26" font-weight="bold">📝 Helm = 填空题</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">试卷挖了 {{ }} 空格</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">你得先学会模板语法</text>
    <text x="225" y="195" text-anchor="middle" fill="#9fb0c9" font-size="16">填错缩进就翻车</text>
    <text x="225" y="245" text-anchor="middle" fill="#8b5cf6" font-size="21" font-weight="bold">学习成本高 😮‍💨</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- kustomize -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">🎨 Kustomize = 贴纸</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">画好的画（base）不动</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">贴纸（overlay）盖差异</text>
    <text x="675" y="195" text-anchor="middle" fill="#9fb0c9" font-size="16">全是原生 YAML，零新语法</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">kubectl 内置，开箱即用 ✅</text>
  </svg>
</div>
<!-- SECTION 2: 核心概念 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 图层三件套</div>
  <h2>底图 + 贴纸 + 目录索引 📂</h2>
  <p class="sub">一共就 5 个概念，最核心是前三个</p>
  <svg viewBox="0 0 900 320">
    <!-- base -->
    <rect x="40" y="70" width="230" height="170" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="155" y="115" text-anchor="middle" font-size="30">🖼️</text>
    <text x="155" y="150" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">base 底图</text>
    <text x="155" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">完整可部署的 YAML</text>
    <text x="155" y="200" text-anchor="middle" fill="#9fb0c9" font-size="14">= 生产环境最全配置</text>
    <!-- overlays -->
    <rect x="340" y="70" width="230" height="170" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="455" y="115" text-anchor="middle" font-size="30">🏷️</text>
    <text x="455" y="150" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">overlays 贴纸层</text>
    <text x="455" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">每个环境一个目录</text>
    <text x="455" y="200" text-anchor="middle" fill="#9fb0c9" font-size="14">只写「跟底图不同」</text>
    <!-- kustomization -->
    <rect x="640" y="70" width="230" height="170" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="755" y="115" text-anchor="middle" font-size="30">📑</text>
    <text x="755" y="150" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">kustomization</text>
    <text x="755" y="178" text-anchor="middle" fill="#9fb0c9" font-size="14">目录索引清单</text>
    <text x="755" y="200" text-anchor="middle" fill="#9fb0c9" font-size="14">包含谁 · 贴哪张</text>
    <!-- arrows -->
    <path d="M 270 155 L 335 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 335 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 570 155 L 635 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 635 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="290" text-anchor="middle" fill="#9fb0c9" font-size="17">另外两个小弟：<span class="em">patches</span> 局部贴纸（改个别字段）· <span class="em">transformers</span> 全局滤镜（批量改）</text>
  </svg>
</div>
<!-- SECTION 3: 三套环境 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 一张底图三户装修</div>
  <h2>dev / staging / prod 各贴各的 🏠</h2>
  <p class="sub">底图不动，每个环境一层贴纸</p>
  <svg viewBox="0 0 900 300">
    <!-- base -->
    <rect x="60" y="40" width="220" height="220" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="170" y="80" text-anchor="middle" fill="#2f6fed" font-size="20" font-weight="bold">🖼️ base/</text>
    <text x="170" y="120" text-anchor="middle" fill="#e8ecf3" font-size="15">Deployment</text>
    <text x="170" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">Service</text>
    <text x="170" y="180" text-anchor="middle" fill="#e8ecf3" font-size="15">ConfigMap</text>
    <text x="170" y="225" text-anchor="middle" fill="#9fb0c9" font-size="14">replicas: 3（生产默认）</text>
    <!-- overlays -->
    <rect x="400" y="40" width="440" height="220" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="620" y="80" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">🏷️ overlays/</text>
    <rect x="430" y="105" width="120" height="60" rx="10" fill="#233248"/>
    <text x="490" y="130" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">dev/</text>
    <text x="490" y="152" text-anchor="middle" fill="#9fb0c9" font-size="13">副本 1 · 省 resource</text>
    <rect x="570" y="105" width="120" height="60" rx="10" fill="#233248"/>
    <text x="630" y="130" text-anchor="middle" fill="#2f6fed" font-size="15" font-weight="bold">staging/</text>
    <text x="630" y="152" text-anchor="middle" fill="#9fb0c9" font-size="13">副本 2 · 预发布</text>
    <rect x="710" y="105" width="120" height="60" rx="10" fill="#233248"/>
    <text x="770" y="130" text-anchor="middle" fill="#ff6b6b" font-size="15" font-weight="bold">prod/</text>
    <text x="770" y="152" text-anchor="middle" fill="#9fb0c9" font-size="13">用默认 · 资源拉满</text>
    <text x="620" y="215" text-anchor="middle" fill="#9fb0c9" font-size="15">每层贴纸只写差异：副本数 / 镜像 tag / 资源额度</text>
    <text x="620" y="243" text-anchor="middle" fill="#e8ecf3" font-size="15">底图一行代码都不用改 ✨</text>
    <!-- arrow -->
    <path d="M 280 150 L 395 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 395 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
  </svg>
  <div class="cmd" style="margin-top:20px">kubectl apply -k overlays/dev   # 一条命令，底图+贴纸合并部署</div>
</div>
<!-- SECTION 4: 三种 Patch -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 三种贴纸</div>
  <h2>改字段的三大流派 ✂️</h2>
  <p class="sub">90% 场景用第一种就够了</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🩹</div>
      <b style="font-size:19px;color:#5dd97c">Strategic Merge</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">智能贴纸 · 最常用<br>只写要改的字段<br><span class="ok">数组按 name 匹配，不误删 ✅</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🔬</div>
      <b style="font-size:19px;color:#2f6fed">JSON Patch</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">手术刀 · 精确操作<br>op: replace/add/remove<br><span class="em">能精确到数组第几个</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">💣</div>
      <b style="font-size:19px;color:#ff6b6b">JSON Merge</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">简单粗暴 · 有大坑<br>没写的数组字段<br><span class="bad">整段被删掉 ⚠️</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px"># 智能贴纸：只改副本数，其他全保留
metadata: { name: web-app }   # 名字对上才贴得上
spec: { replicas: 1 }</div>
</div>
<!-- SECTION 5: Transformers -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 全局滤镜</div>
  <h2>Transformers：一条配置改全家 🪄</h2>
  <p class="sub">patches 是精确制导，transformers 是地毯式覆盖</p>
  <svg viewBox="0 0 900 280">
    <!-- filter input -->
    <rect x="60" y="90" width="180" height="110" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="150" y="135" text-anchor="middle" font-size="28">📄📄📄</text>
    <text x="150" y="172" text-anchor="middle" fill="#9fb0c9" font-size="15">所有资源</text>
    <!-- filter -->
    <rect x="330" y="60" width="240" height="170" rx="16" fill="#233248" stroke="#ffd54a" stroke-width="3"/>
    <text x="450" y="100" text-anchor="middle" font-size="28">🪄</text>
    <text x="450" y="135" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">一条滤镜配置</text>
    <text x="450" y="165" text-anchor="middle" fill="#9fb0c9" font-size="14">namespace: dev</text>
    <text x="450" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">namePrefix: dev-</text>
    <!-- output -->
    <rect x="660" y="90" width="180" height="110" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="750" y="135" text-anchor="middle" font-size="28">✅✅✅</text>
    <text x="750" y="172" text-anchor="middle" fill="#5dd97c" font-size="15">全家统一变装</text>
    <path d="M 240 145 L 325 145" stroke="#ffd54a" stroke-width="3"/>
    <path d="M 325 145 l -12 -7 l 0 14 z" fill="#ffd54a"/>
    <path d="M 570 145 L 655 145" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 655 145 l -12 -7 l 0 14 z" fill="#5dd97c"/>
  </svg>
  <div class="grid3" style="margin-top:22px">
    <div class="pill"><b>commonLabels</b>全家打标签 🏷️</div>
    <div class="pill"><b>namespace</b>集体搬家 📦</div>
    <div class="pill"><b>images</b>统一换版本 🔄</div>
  </div>
  <p class="footer-note">经验法则：<span class="em">能用 transformer 就不写 patch</span>，一行搞定的事何必写一个文件</p>
</div>
<!-- SECTION 6: 踩坑 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 踩坑指南</div>
  <h2>图层工具的四个陷阱 🕳️</h2>
  <p class="sub">都是静默失败型，最气人</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📛</div>
      <b style="font-size:18px;color:#ff6b6b">文件名是铁律</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">必须叫 <span class="em">kustomization.yaml</span><br>全小写，改一个字母都找不到</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🧭</div>
      <b style="font-size:18px;color:#ff6b6b">路径都是相对的</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">../../base 相对于当前文件<br>写错直接报错（这个还算诚实）</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">👻</div>
      <b style="font-size:18px;color:#ff6b6b">name 拼错 = 贴纸白贴</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">patch 的 name/kind 对不上底图<br><span class="bad">不报错，默默不生效</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">💣</div>
      <b style="font-size:18px;color:#ff6b6b">Merge Patch 删数组</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">没提到的数组元素被整体替换<br><span class="em">改完莫名少了字段就是它</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px"># 别靠猜，先预览合并结果再部署：
kustomize build overlays/dev | less
kubectl diff -k overlays/dev   # 看看会改啥</div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 Kustomize 🎯</h2>
  <p class="sub">底图不动，贴纸声明差异</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#2f6fed;font-weight:700">base</span> = 一张画好的底图 🖼️<br>
    <span style="color:#ffd54a;font-weight:700">overlays</span> = 各环境的贴纸 🏷️<br>
    <span style="color:#5dd97c;font-weight:700">build</span> = 合并图层出成品 🎨</p>
    <p class="footer-note" style="margin-top:16px">base = 生产配置，dev 是减配版；Helm 生成 + Kustomize 定制，俩还能搭伙用 🤝</p>
  </div>
  <div class="cmd">下集预告：Argo CD —— 手动 kubectl apply 也别敲了，让 Git 自动部署 🚗</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
