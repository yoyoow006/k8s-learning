<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 9 篇</div>
  <h1>奶茶店店长<br>Deployment 上班了</h1>
  <p class="sub">换新配方不停业，出了问题能回滚<br>生产环境用得最多的资源</p>
  <svg viewBox="0 0 900 320">
    <!-- chaos way -->
    <rect x="20" y="40" width="380" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="210" y="85" text-anchor="middle" fill="#ff6b6b" font-size="28" font-weight="bold">❌ 换配方，土办法</text>
    <text x="210" y="125" text-anchor="middle" fill="#e8ecf3" font-size="19">全部门店关掉换 → 客人跑光</text>
    <text x="210" y="160" text-anchor="middle" fill="#e8ecf3" font-size="19">一家家手动换 → 累死人</text>
    <text x="210" y="195" text-anchor="middle" fill="#e8ecf3" font-size="19">新配方难喝？回不去了</text>
    <text x="210" y="240" text-anchor="middle" fill="#ff6b6b" font-size="22" font-weight="bold">更新 = 冒险</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- store manager -->
    <rect x="500" y="40" width="380" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="690" y="85" text-anchor="middle" fill="#5dd97c" font-size="28" font-weight="bold">✅ 交给店长 Deployment</text>
    <text x="690" y="125" text-anchor="middle" fill="#e8ecf3" font-size="19">一批一批换，永不歇业</text>
    <text x="690" y="160" text-anchor="middle" fill="#e8ecf3" font-size="19">坏了？一键回滚旧配方</text>
    <text x="690" y="195" text-anchor="middle" fill="#e8ecf3" font-size="19">客流暴增？自动加人手</text>
    <text x="690" y="240" text-anchor="middle" fill="#5dd97c" font-size="22" font-weight="bold">更新 = 日常</text>
  </svg>
</div>
<!-- SECTION 2: 管理链 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">01 · 管理链</div>
  <h2>店长 → 领班 → 员工</h2>
  <p class="sub">三层架构，层层负责，你不越级指挥</p>
  <svg viewBox="0 0 900 260">
    <rect x="60" y="30" width="240" height="90" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="3"/>
    <text x="180" y="68" text-anchor="middle" font-size="26">🧑‍💼</text>
    <text x="180" y="105" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">Deployment 店长</text>
    <text x="180" y="160" text-anchor="middle" fill="#9fb0c9" font-size="14">管版本、回滚、更新节奏</text>
    <polygon points="175,125 185,125 180,135" fill="#5f7392"/>
    <rect x="330" y="30" width="240" height="90" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="3"/>
    <text x="450" y="68" text-anchor="middle" font-size="26">🧑‍🍳</text>
    <text x="450" y="105" text-anchor="middle" fill="#2f6fed" font-size="17" font-weight="bold">ReplicaSet 领班</text>
    <text x="450" y="160" text-anchor="middle" fill="#9fb0c9" font-size="14">盯死人数：说好 3 个就是 3 个</text>
    <polygon points="445,125 455,125 450,135" fill="#5f7392"/>
    <rect x="600" y="30" width="240" height="90" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="720" y="68" text-anchor="middle" font-size="26">🧋</text>
    <text x="720" y="105" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">Pod 员工</text>
    <text x="720" y="160" text-anchor="middle" fill="#9fb0c9" font-size="14">真正干活做奶茶的容器</text>
    <text x="450" y="215" text-anchor="middle" fill="#e8ecf3" font-size="18" font-weight="bold">改配方找店长，缺人手找领班，你从不直接管员工 👍</text>
  </svg>
</div>
<!-- SECTION 3: 滚动更新 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">02 · 滚动更新</div>
  <h2>换新配方的正确姿势</h2>
  <p class="sub">先来一个新人试岗，合格再换下一个，永不歇业</p>
  <svg viewBox="0 0 900 420">
    <!-- 4 steps -->
    <g>
      <rect x="40" y="30" width="190" height="130" rx="14" fill="#1a2334"/>
      <text x="135" y="60" text-anchor="middle" fill="#e8ecf3" font-size="15">第 1 步</text>
      <text x="135" y="100" text-anchor="middle" font-size="20">🟤 🟤 🟤</text>
      <text x="135" y="140" text-anchor="middle" fill="#9fb0c9" font-size="13">全部 v1 老配方</text>
      <rect x="255" y="30" width="190" height="130" rx="14" fill="#1a2334"/>
      <text x="350" y="60" text-anchor="middle" fill="#e8ecf3" font-size="15">第 2 步</text>
      <text x="350" y="100" text-anchor="middle" font-size="20">🟤 🟤 🟤 ⚫</text>
      <text x="350" y="140" text-anchor="middle" fill="#9fb0c9" font-size="13">多招 1 个 v2 试岗</text>
      <rect x="470" y="30" width="190" height="130" rx="14" fill="#1a2334"/>
      <text x="565" y="60" text-anchor="middle" fill="#e8ecf3" font-size="15">第 3 步</text>
      <text x="565" y="100" text-anchor="middle" font-size="20">🟤 🟤 ⚫ ⚫</text>
      <text x="565" y="140" text-anchor="middle" fill="#9fb0c9" font-size="13">v2 合格，走 1 个 v1</text>
      <rect x="685" y="30" width="190" height="130" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
      <text x="780" y="60" text-anchor="middle" fill="#5dd97c" font-size="15">最终</text>
      <text x="780" y="100" text-anchor="middle" font-size="20">⚫ ⚫ ⚫ ⚫</text>
      <text x="780" y="140" text-anchor="middle" fill="#5dd97c" font-size="13">全部换成新配方 ✅</text>
    </g>
    <g fill="#5f7392">
      <polygon points="233,95 252,95 242,107"/>
      <polygon points="448,95 467,95 457,107"/>
      <polygon points="663,95 682,95 672,107"/>
    </g>
    <text x="450" y="200" text-anchor="middle" fill="#e8ecf3" font-size="17">🟤 = v1 旧版 ⚫ = v2 新版 · 全程随时有 4 人在岗</text>
    <!-- two knobs -->
    <rect x="90" y="240" width="330" height="130" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="255" y="275" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">maxSurge = 多招几个 📈</text>
    <text x="255" y="310" text-anchor="middle" fill="#e8ecf3" font-size="15">更新时允许比编制多出的人</text>
    <text x="255" y="345" text-anchor="middle" fill="#9fb0c9" font-size="14">设 0：省人力，但换岗有空档</text>
    <rect x="480" y="240" width="330" height="130" rx="16" fill="#1a2334" stroke="#ff6b6b" stroke-width="2"/>
    <text x="645" y="275" text-anchor="middle" fill="#ff6b6b" font-size="18" font-weight="bold">maxUnavailable = 允许少几个 📉</text>
    <text x="645" y="310" text-anchor="middle" fill="#e8ecf3" font-size="15">更新时允许在岗人数的缺口</text>
    <text x="645" y="345" text-anchor="middle" fill="#9fb0c9" font-size="14">设 0：零停机，但要额外人力</text>
  </svg>
  <p class="footer-note">只有<span class="em">改配方（Pod 模板）</span>才触发滚动更新；只改人数（扩缩容）不会</p>
</div>
<!-- SECTION 4: 回滚 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">03 · 时光机</div>
  <h2>新配方翻车？一键回滚</h2>
  <p class="sub">旧配方从未销毁，只是"收进了仓库"</p>
  <svg viewBox="0 0 900 320">
    <!-- warehouse of RS -->
    <rect x="40" y="40" width="820" height="100" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="80" y="75" fill="#9fb0c9" font-size="16" font-weight="bold">🏪 仓库（保留的 ReplicaSet）：</text>
    <rect x="80" y="90" width="180" height="36" rx="10" fill="#233248"/>
    <text x="170" y="114" text-anchor="middle" fill="#e8ecf3" font-size="15">配方 v1（9 人版）</text>
    <rect x="280" y="90" width="180" height="36" rx="10" fill="#233248"/>
    <text x="370" y="114" text-anchor="middle" fill="#e8ecf3" font-size="15">配方 v1.1</text>
    <rect x="480" y="90" width="180" height="36" rx="10" fill="#233248"/>
    <text x="570" y="114" text-anchor="middle" fill="#e8ecf3" font-size="15">配方 v2（现役）⭐</text>
    <!-- rollback flow -->
    <rect x="150" y="180" width="260" height="100" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="280" y="220" text-anchor="middle" font-size="26">😱</text>
    <text x="280" y="258" text-anchor="middle" fill="#ff6b6b" font-size="17" font-weight="bold">v2 做出来全是苦的</text>
    <polygon points="415,230 440,230 427,244" fill="#5f7392"/>
    <rect x="445" y="180" width="300" height="100" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="595" y="220" text-anchor="middle" font-size="26">⏪</text>
    <text x="595" y="258" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">undo：v1 扩回来，v2 缩回去</text>
  </svg>
  <p class="footer-note">回滚不是"反向更新"，是把<span class="em">仓库里的旧领班</span>请回来。默认保留 10 个版本（revisionHistoryLimit）</p>
</div>
<!-- SECTION 5: HPA -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 自动加人手</div>
  <h2>HPA：客流大自动招人</h2>
  <p class="sub">Horizontal Pod Autoscaler = 自动扩缩容</p>
  <svg viewBox="0 0 900 320">
    <!-- low load -->
    <rect x="30" y="40" width="390" height="230" rx="18" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="225" y="80" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">😌 平峰：CPU 30%</text>
    <g>
      <rect x="90" y="110" width="70" height="50" rx="10" fill="#122b1e" stroke="#5dd97c"/>
      <rect x="180" y="110" width="70" height="50" rx="10" fill="#122b1e" stroke="#5dd97c"/>
      <text x="125" y="141" text-anchor="middle" font-size="18">🧋</text>
      <text x="215" y="141" text-anchor="middle" font-size="18">🧋</text>
    </g>
    <text x="225" y="205" text-anchor="middle" fill="#9fb0c9" font-size="16">2 人值班，安稳</text>
    <text x="225" y="240" text-anchor="middle" fill="#5dd97c" font-size="15">低于 70% → 不加人</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- high load -->
    <rect x="480" y="40" width="390" height="230" rx="18" fill="#2b1f14" stroke="#ffd54a" stroke-width="2"/>
    <text x="675" y="80" text-anchor="middle" fill="#ffd54a" font-size="21" font-weight="bold">🥵 高峰：CPU 90%</text>
    <g>
      <rect x="540" y="110" width="60" height="50" rx="10" fill="#3d2f14" stroke="#ffd54a"/>
      <rect x="615" y="110" width="60" height="50" rx="10" fill="#3d2f14" stroke="#ffd54a"/>
      <rect x="690" y="110" width="60" height="50" rx="10" fill="#3d2f14" stroke="#ffd54a"/>
      <rect x="765" y="110" width="60" height="50" rx="10" fill="#3d2f14" stroke="#ffd54a"/>
      <text x="570" y="141" text-anchor="middle" font-size="18">🧋</text>
      <text x="645" y="141" text-anchor="middle" font-size="18">🧋</text>
      <text x="720" y="141" text-anchor="middle" font-size="18">🧋</text>
      <text x="795" y="141" text-anchor="middle" font-size="18">🧋</text>
    </g>
    <text x="675" y="205" text-anchor="middle" fill="#9fb0c9" font-size="16">超 70% → 自动招到 4 人（上限 10）</text>
    <text x="675" y="240" text-anchor="middle" fill="#ffd54a" font-size="15">客流回落再自动裁员 📉</text>
  </svg>
  <div class="card" style="text-align:center">
    <p style="font-size:19px">⚠️ HPA 不工作的头号原因：<br>Pod 没设 <span class="em">resources.requests</span> —— 没合同，没法算"用了百分之几"</p>
  </div>
</div>
<!-- SECTION 6: 生产三件套 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">05 · 店长的三件法宝</div>
  <h2>上生产前必须配齐</h2>
  <p class="sub">体检、缓冲、暂停键</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🩺</div>
      <b style="font-size:19px;color:#5dd97c">探针 = 上岗体检</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">新人体检合格才接客<br>不合格永远不排班<br><span class="bad">体检不过 → 更新卡住</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">🛡️</div>
      <b style="font-size:19px;color:#ffd54a">PDB = 最低在岗线</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">装修（节点维护）也要<br>至少留 2 人看店<br><span class="ok">不许全放倒</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:42px">⏸️</div>
      <b style="font-size:19px;color:#2f6fed">暂停恢复 = 攒一次改</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">改镜像 + 改资源 + 改配置<br>暂停后攒一波一次换<br><span class="em">别忘 resume！</span></p>
    </div>
  </div>
  <div class="grid2" style="margin-top:10px">
    <div class="card" style="text-align:center">
      <b style="font-size:18px;color:#5dd97c">RollingUpdate（默认）✅</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">一批批换，零停机<br>适合 Web / API 服务</p>
    </div>
    <div class="card" style="text-align:center">
      <b style="font-size:18px;color:#ff6b6b">Recreate（先全下再上）⚠️</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">先杀光再建新<br>适合数据库迁移等独占场景</p>
    </div>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">06 · 一图记住</div>
  <h2>店长的四句口诀</h2>
  <p class="sub">Deployment 全部核心，四句话背下来</p>
  <div class="card">
    <p style="font-size:22px; line-height:2.1; text-align:center">
      <span class="em">店长管领班，领班管员工</span><br>
      <span class="em">改配方才滚动，改人数只扩缩</span><br>
      <span class="em">翻车一键能回滚</span><br>
      <span class="em">高峰自动加人手 📈</span>
    </p>
  </div>
  <div class="card" style="text-align:center">
    <p style="font-size:20px">⚠️ 两个生产红线：<br>别用 <span class="bad">latest</span> 标签 · selector 必须<span class="em">完全匹配</span> template 标签</p>
  </div>
  <div class="cmd" style="margin-top:22px">下集预告：数据库也能这样随换随删吗？StatefulSet 管住"有记性"的应用 🗄️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
