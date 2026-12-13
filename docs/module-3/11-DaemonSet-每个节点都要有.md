<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 11 篇</div>
  <h1>每层楼派一个保安：<br>DaemonSet 的逻辑</h1>
  <p class="sub">不问你"要几个"，<br>只看"有几层楼" —— 楼加一层，就多派一个。</p>
  <svg viewBox="0 0 900 340">
    <!-- building -->
    <rect x="120" y="30" width="180" height="290" rx="10" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <g>
      <rect x="140" y="52"  width="140" height="44" rx="6" fill="#233248"/>
      <rect x="140" y="104" width="140" height="44" rx="6" fill="#233248"/>
      <rect x="140" y="156" width="140" height="44" rx="6" fill="#233248"/>
      <rect x="140" y="208" width="140" height="44" rx="6" fill="#233248"/>
      <rect x="140" y="260" width="140" height="44" rx="6" fill="#233248"/>
      <text x="172" y="81"  text-anchor="middle" font-size="22">🛡️</text>
      <text x="172" y="133" text-anchor="middle" font-size="22">🛡️</text>
      <text x="172" y="185" text-anchor="middle" font-size="22">🛡️</text>
      <text x="172" y="237" text-anchor="middle" font-size="22">🛡️</text>
      <text x="172" y="289" text-anchor="middle" font-size="22">🛡️</text>
      <text x="260" y="81"  text-anchor="middle" fill="#9fb0c9" font-size="14">5楼</text>
      <text x="260" y="133" text-anchor="middle" fill="#9fb0c9" font-size="14">4楼</text>
      <text x="260" y="185" text-anchor="middle" fill="#9fb0c9" font-size="14">3楼</text>
      <text x="260" y="237" text-anchor="middle" fill="#9fb0c9" font-size="14">2楼</text>
      <text x="260" y="289" text-anchor="middle" fill="#9fb0c9" font-size="14">1楼</text>
    </g>
    <text x="210" y="345" text-anchor="middle" fill="#5dd97c" font-size="16" font-weight="bold">5 层楼 = 5 个保安，缺一不可</text>
    <!-- explanation -->
    <g font-size="19" fill="#e8ecf3">
      <text x="380" y="70">🏗️ 新盖一层楼</text>
      <text x="380" y="108" fill="#5dd97c" font-size="17" font-weight="bold">→ 自动多派一个 🛡️</text>
      <text x="380" y="165">🏚️ 拆掉一层楼</text>
      <text x="380" y="203" fill="#ff6b6b" font-size="17" font-weight="bold">→ 对应保安自动撤走</text>
      <text x="380" y="265" fill="#ffd54a" font-size="19" font-weight="bold">你永远不用数"该有几个"</text>
    </g>
  </svg>
</div>
<!-- SECTION 2: 三兄弟对比 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">01 · 三兄弟分工</div>
  <h2>员工、骨干、保安 🏢</h2>
  <p class="sub">同样是管 Pod，管法完全不同</p>
  <svg viewBox="0 0 900 320">
    <rect x="20" y="30" width="270" height="270" rx="18" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="155" y="75" text-anchor="middle" font-size="30">🧑‍💼</text>
    <text x="155" y="115" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">Deployment</text>
    <text x="155" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">项目组员工</text>
    <text x="155" y="190" text-anchor="middle" fill="#9fb0c9" font-size="15">"我要 5 个人"</text>
    <text x="155" y="235" text-anchor="middle" fill="#9fb0c9" font-size="15">调度器挑位置</text>
    <text x="155" y="268" text-anchor="middle" fill="#9fb0c9" font-size="15">→ 普通服务</text>
    <rect x="315" y="30" width="270" height="270" rx="18" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="75" text-anchor="middle" font-size="30">👔</text>
    <text x="450" y="115" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">StatefulSet</text>
    <text x="450" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">核心骨干</text>
    <text x="450" y="190" text-anchor="middle" fill="#9fb0c9" font-size="15">"3 个有工号的"</text>
    <text x="450" y="235" text-anchor="middle" fill="#9fb0c9" font-size="15">有名字有专属工位</text>
    <text x="450" y="268" text-anchor="middle" fill="#9fb0c9" font-size="15">→ 数据库集群</text>
    <rect x="610" y="30" width="270" height="270" rx="18" fill="#1a2334" stroke="#2f6fed" stroke-width="3"/>
    <text x="745" y="75" text-anchor="middle" font-size="30">🛡️</text>
    <text x="745" y="115" text-anchor="middle" fill="#2f6fed" font-size="20" font-weight="bold">DaemonSet</text>
    <text x="745" y="150" text-anchor="middle" fill="#e8ecf3" font-size="16">物业巡逻员</text>
    <text x="745" y="190" text-anchor="middle" fill="#9fb0c9" font-size="15">"每层楼一个"</text>
    <text x="745" y="235" text-anchor="middle" fill="#9fb0c9" font-size="15">数量 = 节点数</text>
    <text x="745" y="268" text-anchor="middle" fill="#9fb0c9" font-size="15">→ 日志/监控/网络</text>
  </svg>
  <p class="footer-note">一句话：Deployment 管「多少个」，StatefulSet 管「谁是谁」，DaemonSet 管「每个都有」</p>
</div>
<!-- SECTION 3: 谁在用 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">02 · 谁需要它</div>
  <h2>哪些岗位必须"每层楼一个"？</h2>
  <p class="sub">共同点：缺了一个，那台机器就成了盲区</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📜</div>
      <b style="font-size:19px;color:#ffd54a">日志收集</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">Fluentd<br>每台机器的日志都要收走</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📈</div>
      <b style="font-size:19px;color:#ffd54a">监控探针</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">Node Exporter<br>每台机器的心跳都要测</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🕸️</div>
      <b style="font-size:19px;color:#ffd54a">网络插件</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">Calico<br>每台机器都得会转发流量</p>
    </div>
  </div>
  <div class="card" style="text-align:center">
    <p style="font-size:20px; line-height:1.6">这些组件恰恰要在<span class="em">机器出问题时</span>还能干活 ——<br>不然谁来排查问题？</p>
    <p class="footer-note">所以 K8s 自动给它们"特权"：机器不可调度、磁盘告急，它们照样留在现场 🚨</p>
  </div>
</div>
<!-- SECTION 4: 工作原理 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 走后门</div>
  <h2>不走调度器，直接上岗 🎯</h2>
  <p class="sub">别人要考试排名，保安是"定向分配"</p>
  <svg viewBox="0 0 900 280">
    <rect x="30" y="30" width="390" height="210" rx="18" fill="#1a2334" stroke="#5f7392" stroke-width="2"/>
    <text x="225" y="70" text-anchor="middle" fill="#e8ecf3" font-size="19" font-weight="bold">普通 Pod = 考试排名 📊</text>
    <g font-size="16" fill="#9fb0c9">
      <text x="60" y="115">① 提交申请</text>
      <text x="60" y="150">② 调度器给所有节点打分</text>
      <text x="60" y="185">③ 分数最高的节点中标</text>
    </g>
    <text x="225" y="222" text-anchor="middle" fill="#5dd97c" font-size="15">优点：资源分配最合理</text>
    <rect x="480" y="30" width="390" height="210" rx="18" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="70" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">DaemonSet = 定向分配 🎯</text>
    <g font-size="16" fill="#9fb0c9">
      <text x="510" y="115">① 盯着节点列表</text>
      <text x="510" y="150">② 发现一个符合条件的节点</text>
      <text x="510" y="185">③ 直接绑一个 Pod 上去</text>
    </g>
    <text x="675" y="222" text-anchor="middle" fill="#5dd97c" font-size="15">不需要打分 —— 要求本来就是"每个都要"</text>
  </svg>
</div>
<!-- SECTION 5: 挑楼层 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">04 · 挑楼层</div>
  <h2>不是每层都要派？可以挑 🗺️</h2>
  <p class="sub">给机器贴标签，保安只去指定楼层</p>
  <svg viewBox="0 0 900 260">
    <g font-size="18" fill="#e8ecf3">
      <rect x="30" y="40" width="270" height="180" rx="16" fill="#1a2334"/>
      <text x="165" y="80" text-anchor="middle" font-size="30">🏷️</text>
      <text x="165" y="120" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">nodeSelector</text>
      <text x="165" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">贴标签：disktype=ssd</text>
      <text x="165" y="185" text-anchor="middle" fill="#9fb0c9" font-size="15">最简单 · 只去贴标的楼层</text>
      <rect x="315" y="40" width="270" height="180" rx="16" fill="#1a2334"/>
      <text x="450" y="80" text-anchor="middle" font-size="30">🧭</text>
      <text x="450" y="120" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">nodeAffinity</text>
      <text x="450" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">复杂条件：去 A 区或 B 区</text>
      <text x="450" y="185" text-anchor="middle" fill="#9fb0c9" font-size="15">进阶 · 精准圈定范围</text>
      <rect x="600" y="40" width="270" height="180" rx="16" fill="#1a2334"/>
      <text x="735" y="80" text-anchor="middle" font-size="30">🚪</text>
      <text x="735" y="120" text-anchor="middle" fill="#8b5cf6" font-size="18" font-weight="bold">tolerations</text>
      <text x="735" y="155" text-anchor="middle" fill="#9fb0c9" font-size="15">"闲人免进"的牌子也能进</text>
      <text x="735" y="185" text-anchor="middle" fill="#9fb0c9" font-size="15">容忍污点 · 连管理层都去</text>
    </g>
  </svg>
  <p class="footer-note">推荐组合：nodeAffinity（挑地方）+ tolerations（过门禁）</p>
</div>
<!-- SECTION 6: 更新策略 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">05 · 换岗方式</div>
  <h2>换保安不能一层全乱 🔄</h2>
  <p class="sub">一次换一个，随时都有人值班</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🔄</div>
      <b style="font-size:19px;color:#5dd97c">RollingUpdate（默认）</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">一次最多换 maxUnavailable 个<br>逐层换岗，服务不断</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">✋</div>
      <b style="font-size:19px;color:#ffd54a">OnDelete（手动）</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:8px">改了模板先不动<br>你删一个，才换一个</p>
    </div>
  </div>
  <div class="card" style="text-align:center">
    <p style="font-size:20px">高风险组件（如网络插件 CNI）建议 <span class="em">OnDelete</span><br>维护窗口里手动换，出问题立刻知道是哪层换的</p>
    <p class="footer-note">排障口诀：DESIRED ≠ CURRENT？先 kubectl describe pod 看事件</p>
  </div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">06 · 一图总结</div>
  <h2>DaemonSet = 物业编制 🛡️</h2>
  <div class="grid3">
    <div class="pill"><b>自动配齐</b>数量永远 = 节点数</div>
    <div class="pill"><b>贴身巡逻</b>直连节点，收日志测心跳</div>
    <div class="pill"><b>有特权</b>机器出事也不撤岗</div>
  </div>
  <div class="card" style="margin-top:24px; text-align:center">
    <p style="font-size:24px; line-height:1.5">一句话总结：<br>
    DaemonSet 不问<span class="ok">"要几个"</span>，<br>只保证<span class="em">"每个节点都有一个"</span></p>
  </div>
  <div class="cmd">下集预告：连锁奶茶店的配方一样，营业时间各不同 —— ConfigMap & Secret 登场 🍵🔑</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
