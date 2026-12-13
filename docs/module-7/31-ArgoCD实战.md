<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 31 篇</div>
  <h1>半夜别再手动部署了！<br>让 Git 开车</h1>
  <p class="sub">Argo CD：图纸（Git）改了，<br>房子（集群）自动跟着变</p>
  <svg viewBox="0 0 900 320">
    <!-- manual -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">😰 人肉驾驶</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">开发改代码 → 运维敲命令</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">半夜三点被叫醒回滚</text>
    <text x="225" y="195" text-anchor="middle" fill="#9fb0c9" font-size="16">手抖一个空格，线上就炸</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">人肉操作，天生不可靠 ⚠️</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- gitops -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">🚗 自动驾驶（GitOps）</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">git push = 部署动作</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">Argo CD 自动同步到集群</text>
    <text x="675" y="195" text-anchor="middle" fill="#9fb0c9" font-size="16">有人乱改？自动改回来</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">改代码即部署 ✅</text>
  </svg>
</div>
<!-- SECTION 2: GitOps 三句话 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · GitOps 三句话</div>
  <h2>盖楼只有一张图纸 🏗️</h2>
  <p class="sub">Git 仓库 = 唯一真相源（Single Source of Truth）</p>
  <svg viewBox="0 0 900 300">
    <!-- git -->
    <rect x="40" y="80" width="230" height="150" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="155" y="125" text-anchor="middle" font-size="30">📜</text>
    <text x="155" y="160" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">Git = 施工图纸</text>
    <text x="155" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">房子「应该」长什么样</text>
    <!-- argocd -->
    <rect x="340" y="80" width="230" height="150" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="455" y="125" text-anchor="middle" font-size="30">👷</text>
    <text x="455" y="160" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">Argo CD = 施工队</text>
    <text x="455" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">盯着图纸，自动干活</text>
    <!-- k8s -->
    <rect x="640" y="80" width="230" height="150" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="755" y="125" text-anchor="middle" font-size="30">🏢</text>
    <text x="755" y="160" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">K8s = 建筑本身</text>
    <text x="755" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">房子「实际」的样子</text>
    <!-- arrows -->
    <path d="M 270 155 L 335 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 335 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 570 155 L 635 155" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 635 155 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="272" text-anchor="middle" fill="#9fb0c9" font-size="17">图纸改了施工队自动改楼 —— 不用你拿大喇叭喊「三楼加一堵墙」📣</text>
  </svg>
  <p class="footer-note">附赠福利：Git 提交历史 = 部署历史。谁改的、改了啥、啥时候改的，<span class="em">天然审计 + 一键回滚</span></p>
</div>
<!-- SECTION 3: 三个工人 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 工地三个工人</div>
  <h2>各干各的活 👷👷👷</h2>
  <p class="sub">Argo CD 内部就三个核心组件</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🕵️</div>
      <b style="font-size:19px;color:#ffd54a">Controller</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">施工队长<br>每 3 分钟巡视一次<br>图纸和楼不一样就动手<br><span class="ok">对比 + 同步，主力 ✅</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📖</div>
      <b style="font-size:19px;color:#2f6fed">Repo Server</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">图纸翻译官<br>克隆 Git 仓库<br>Helm/Kustomize 模板<br><span class="em">翻译成普通 YAML</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🛎️</div>
      <b style="font-size:19px;color:#5dd97c">API Server</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">前台接待<br>Web UI 和命令行<br>都从这里进出<br><span class="em">你操作的总入口</span></p>
    </div>
  </div>
  <p class="footer-note">流程：你提交一张「部署指令单」（Application）→ 队长巡视图纸 → 翻译官翻译 → 对比差异 → 同步进集群</p>
</div>
<!-- SECTION 4: Application 指令单 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 部署指令单</div>
  <h2>Application：填三格就开工 📋</h2>
  <p class="sub">从哪读图纸 · 修到哪栋楼 · 怎么施工</p>
  <svg viewBox="0 0 900 290">
    <rect x="80" y="25" width="740" height="240" rx="18" fill="#1a2334"/>
    <text x="450" y="65" text-anchor="middle" fill="#e8ecf3" font-size="21" font-weight="bold">Application 部署指令单</text>
    <rect x="120" y="88" width="660" height="50" rx="10" fill="#233248"/>
    <text x="140" y="120" fill="#ffd54a" font-size="17" font-weight="bold">源 source</text>
    <text x="300" y="120" fill="#e8ecf3" font-size="16">哪个仓库 · 哪个分支 · 哪个目录</text>
    <rect x="120" y="150" width="660" height="50" rx="10" fill="#233248"/>
    <text x="140" y="182" fill="#2f6fed" font-size="17" font-weight="bold">目标 destination</text>
    <text x="300" y="182" fill="#e8ecf3" font-size="16">哪个集群 · 哪个 namespace</text>
    <rect x="120" y="212" width="660" height="38" rx="10" fill="#233248"/>
    <text x="140" y="237" fill="#5dd97c" font-size="17" font-weight="bold">策略 syncPolicy</text>
    <text x="300" y="237" fill="#e8ecf3" font-size="16">自动还是手动 · 被改了要不要修</text>
  </svg>
  <div class="cmd" style="margin-top:20px">source:   { repoURL: xxx.git, targetRevision: main, path: overlays/dev }
destination: { namespace: web-app }
syncPolicy: { automated: { prune: true, selfHeal: true } }</div>
</div>
<!-- SECTION 5: 自动 vs 手动 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · 两个开关</div>
  <h2>prune 和 selfHeal 🎛️</h2>
  <p class="sub">自动同步的两个关键开关，各有脾气</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🧹</div>
      <b style="font-size:19px;color:#ffd54a">prune: true</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">图纸里删了，楼里就拆<br>Git 删 YAML → 集群删资源<br><span class="bad">误删文件 = 误拆生产 ⚠️</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🩹</div>
      <b style="font-size:19px;color:#5dd97c">selfHeal: true</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">有人偷改楼？改回图纸样子<br>kubectl edit 手改 → 自动复原<br><span class="em">紧急修复会被秒回滚 ⚠️</span></p>
    </div>
  </div>
  <div class="grid3" style="margin-top:22px">
    <div class="pill"><b>dev 开发</b>全自动 🚀</div>
    <div class="pill"><b>staging 测试</b>自动 + prune ✅</div>
    <div class="pill"><b>prod 生产</b>手动 + 审批 🛑</div>
  </div>
  <p class="footer-note">生产铁律：<span class="em">每次部署要有人点 Approve</span> —— 出了事故有人背锅；没人背锅才是最大的事故</p>
</div>
<!-- SECTION 6: 多环境三招 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">05 · 多环境三招</div>
  <h2>三个环境怎么管？🧩</h2>
  <p class="sub">复杂度递增，按规模选</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">📄📄📄</div>
      <b style="font-size:18px;color:#5dd97c">多个 Application</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">一个环境一张指令单<br>简单粗暴<br><span class="em">应用少时够用</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🗂️</div>
      <b style="font-size:18px;color:#ffd54a">App of Apps</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">管家管一叠指令单<br>根 Application 管所有子 Application<br><span class="ok">中等规模推荐 ⭐</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🖨️</div>
      <b style="font-size:18px;color:#2f6fed">ApplicationSet</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">模板复印机<br>发现新目录自动生成指令单<br><span class="em">大规模 · 连 YAML 都不用写</span></p>
    </div>
  </div>
  <p class="footer-note">Argo CD 还原生认 Helm Chart 和 Kustomize overlay —— 指向目录就行，<span class="em">渲染它全包了</span></p>
</div>
<!-- SECTION 7: 踩坑+总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 坑与总结</div>
  <h2>自动驾驶的注意事项 🚧</h2>
  <p class="sub">回滚 = 回到上一个 commit，就这么朴实</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:38px">🥊</div>
      <b style="font-size:17px;color:#ff6b6b">selfHeal 会跟你打架</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">紧急热修复？<br>先暂停自动同步<br>修完再开</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">💾</div>
      <b style="font-size:17px;color:#ff6b6b">数据库别交给它</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">同步可能是删了重建<br>PVC 数据会没<br><span class="bad">有状态服务手动管</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:38px">⏪</div>
      <b style="font-size:17px;color:#5dd97c">回滚超简单</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">git revert 一下<br>Argo CD 自动退回<br><span class="ok">commit 即版本</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:22px">argocd app history web-app-dev   # 部署历史 = Git 历史
argocd app rollback web-app-dev 2 # 回到第 2 版</div>
  <div class="card" style="margin-top:22px; text-align:center">
    <p style="font-size:22px; line-height:1.6"><span style="color:#2f6fed;font-weight:700">Git</span> = 图纸 📜 · <span style="color:#ffd54a;font-weight:700">Argo CD</span> = 施工队 👷 · <span style="color:#5dd97c;font-weight:700">commit</span> = 部署 🚀</p>
    <p class="footer-note" style="margin-top:12px">它只管 CD 不管 CI —— 构建镜像还是交给 Jenkins / GitHub Actions</p>
  </div>
  <div class="cmd" style="margin-top:22px">下集预告：镜像全流程 —— YAML 里的 image 从哪来？构建→推送→拉取一条龙 📦</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
