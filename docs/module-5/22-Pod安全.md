<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 22 篇</div>
  <h1>你的 Pod 还在用 root 裸奔？<br>穿好盔甲</h1>
  <p class="sub">SecurityContext + PSA：<br>给容器立一份「员工行为规范」</p>
  <svg viewBox="0 0 900 320">
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 裸奔的 Pod</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">以 root 身份上班</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">文件随便写，钥匙随便配</text>
    <text x="225" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">一破全楼遭殃</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">默认 = 无守则 😱</text>
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 有守则的 Pod</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">普通员工卡，无万能钥匙</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">工位抽屉锁死，按需领权限</text>
    <text x="675" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">行为全程受监控</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">最小权限原则 🛡️</text>
  </svg>
</div>
<!-- SECTION 2: 默认多危险 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">01 · 默认有多危险</div>
  <h2>默认配置 = 给新员工发万能钥匙 🔑</h2>
  <p class="sub">不做任何安全配置的 Pod，入职即拥有 root 全套权限</p>
  <div class="grid2">
    <div class="card">
      <b style="font-size:19px;color:#ff6b6b">👑 以 root 运行</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">大部分镜像默认 UID=0<br>root 是容器逃逸的第一块跳板</p>
    </div>
    <div class="card">
      <b style="font-size:19px;color:#ff6b6b">✍️ 文件系统随便写</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">攻击者想植后门？<br>直接写进去就行</p>
    </div>
    <div class="card">
      <b style="font-size:19px;color:#ff6b6b">⬆️ 可以偷偷提权</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">allowPrivilegeEscalation 默认开<br>setuid 私配钥匙畅通无阻</p>
    </div>
    <div class="card">
      <b style="font-size:19px;color:#ff6b6b">🧰 全套 Linux capabilities</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">含危险的 CAP_SYS_ADMIN<br>等于把机房钥匙全配一遍</p>
    </div>
  </div>
  <p class="footer-note">容器不是虚拟机，本质是个 Linux 进程，隔离<span class="bad">不是铁板一块</span> —— 逃逸漏洞年年有，但关掉 root + 提权，攻击难度直接翻几倍</p>
</div>
<!-- SECTION 3: SecurityContext 五条铁律 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">02 · 员工守则</div>
  <h2>SecurityContext 五条铁律 📏</h2>
  <p class="sub">每条对应一次「权限回收」</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">👤</div>
      <b style="font-size:17px;color:#5dd97c">runAsNonRoot</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">不发万能钥匙<br>UID=0 直接拒绝启动<br><span class="ok">最重要 ✅</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🔒</div>
      <b style="font-size:17px;color:#5dd97c">readOnlyRootFilesystem</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">工位抽屉锁死<br>要写的柜子单独开<br>（/tmp 挂 volume）</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🚫</div>
      <b style="font-size:17px;color:#5dd97c">禁止偷偷提权</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">allowPrivilegeEscalation: false<br>堵死 setuid 私配钥匙的路</p>
    </div>
  </div>
  <div class="grid2" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🧰</div>
      <b style="font-size:17px;color:#ffd54a">capabilities drop ALL</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">先收回全部特殊权限<br>再按需领用（如绑低端口）</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📹</div>
      <b style="font-size:17px;color:#ffd54a">seccompProfile</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:6px">行为监控：限定能碰哪些系统开关<br><span class="em">RuntimeDefault 性价比最高</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:20px">securityContext:
  runAsNonRoot: true               # 不用 root
  readOnlyRootFilesystem: true     # 根目录只读
  capabilities: { drop: ["ALL"] }  # 权限先全收回</div>
</div>
<!-- SECTION 4: PSS 三档 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 着装标准</div>
  <h2>PSS 官方三档：裸奔 / 穿衣 / 全副武装 🏷️</h2>
  <p class="sub">不用每个 Pod 手写规则，选档位就行</p>
  <svg viewBox="0 0 900 300">
    <rect x="60" y="30" width="240" height="230" rx="14" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="180" y="85" text-anchor="middle" font-size="30">🙃</text>
    <text x="180" y="120" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">Privileged</text>
    <text x="180" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">啥都不管，随便来</text>
    <text x="180" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">只留给系统组件</text>
    <text x="180" y="222" text-anchor="middle" fill="#ff6b6b" font-size="17" font-weight="bold">裸奔 ⚠️</text>
    <rect x="330" y="30" width="240" height="230" rx="14" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="85" text-anchor="middle" font-size="30">👔</text>
    <text x="450" y="120" text-anchor="middle" fill="#ffd54a" font-size="20" font-weight="bold">Baseline</text>
    <text x="450" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">挡住最危险的提权</text>
    <text x="450" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">禁特权容器 / hostPath</text>
    <text x="450" y="222" text-anchor="middle" fill="#ffd54a" font-size="17" font-weight="bold">穿了衣服 ✅</text>
    <rect x="600" y="30" width="240" height="230" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="720" y="85" text-anchor="middle" font-size="30">🛡️</text>
    <text x="720" y="120" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">Restricted</text>
    <text x="720" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">非 root、只读、限系统调用</text>
    <text x="720" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">安全最佳实践</text>
    <text x="720" y="222" text-anchor="middle" fill="#5dd97c" font-size="17" font-weight="bold">全副武装 💪</text>
  </svg>
  <p class="footer-note">业务应用的目标：<span class="em">全员 Restricted</span>；Privileged 只留给 kube-system 自己人。大多数应用天然满足 Baseline</p>
</div>
<!-- SECTION 5: PSA 三模式 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">04 · 保安执法</div>
  <h2>PSA 三种执法模式 👮</h2>
  <p class="sub">PodSecurity Admission：Pod 进门先查着装</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🛑</div>
      <b style="font-size:19px;color:#ff6b6b">enforce</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">保安直接拦下<br>不合规 Pod 拒绝创建<br><span class="em">生产必开</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📝</div>
      <b style="font-size:19px;color:#ffd54a">audit</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">放行但暗中记录<br>先看看谁不合规<br><span class="ok">过渡期观察</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">📣</div>
      <b style="font-size:19px;color:#2f6fed">warn</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">放行但口头提醒<br>返回警告信息<br><span class="ok">给开发者的提示</span></p>
    </div>
  </div>
  <div class="cmd" style="margin-top:20px"># 给部门定着装标准：打个标签就行
kubectl label ns production \
  pod-security.kubernetes.io/enforce=restricted</div>
</div>
<!-- SECTION 6: 渐进迁移 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">05 · 渐进迁移</div>
  <h2>别一上来就拦人 🐢</h2>
  <p class="sub">warn → audit → enforce，三步走</p>
  <svg viewBox="0 0 900 220">
    <rect x="50" y="40" width="230" height="140" rx="16" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="165" y="90" text-anchor="middle" font-size="28">📣</text>
    <text x="165" y="125" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">第 1 步：warn</text>
    <text x="165" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">先提醒，数数谁不合规</text>
    <rect x="335" y="40" width="230" height="140" rx="16" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="90" text-anchor="middle" font-size="28">📝</text>
    <text x="450" y="125" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">第 2 步：audit</text>
    <text x="450" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">暗中记录，日志里确认</text>
    <rect x="620" y="40" width="230" height="140" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="735" y="90" text-anchor="middle" font-size="28">🛑</text>
    <text x="735" y="125" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">第 3 步：enforce</text>
    <text x="735" y="155" text-anchor="middle" fill="#9fb0c9" font-size="14">修完再正式拦人</text>
    <path d="M 285 110 L 330 110" stroke="#5f7392" stroke-width="3"/>
    <path d="M 330 110 l -12 -7 l 0 14 z" fill="#5f7392"/>
    <path d="M 570 110 L 615 110" stroke="#5f7392" stroke-width="3"/>
    <path d="M 615 110 l -12 -7 l 0 14 z" fill="#5f7392"/>
  </svg>
  <div class="grid2" style="margin-top:22px">
    <div class="card" style="text-align:center">
      <div style="font-size:36px">👤</div>
      <b style="font-size:16px;color:#ff6b6b">镜像没有非 root 用户</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:4px">Dockerfile 里 useradd 一个</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:36px">📝</div>
      <b style="font-size:16px;color:#ff6b6b">只读后应用写不了文件</b>
      <p style="color:#9fb0c9;font-size:14px;margin-top:4px">/tmp、/var/cache 挂 emptyDir</p>
    </div>
  </div>
  <p class="footer-note">技巧：不知道应用往哪写文件？<span class="em">find / -mmin -5</span> 找出最近 5 分钟被改的文件，那就是要挂载出来的路径</p>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>安全三层，缺一不可 🎯</h2>
  <p class="sub">拼图集齐：网络 → 身份 → 容器</p>
  <svg viewBox="0 0 900 270">
    <rect x="60" y="30" width="780" height="64" rx="12" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="100" y="70" fill="#2f6fed" font-size="18" font-weight="bold">第 1 层 · 网络</text>
    <text x="280" y="70" fill="#e8ecf3" font-size="16">NetworkPolicy：谁能连谁、开哪个端口 🚧</text>
    <rect x="60" y="106" width="780" height="64" rx="12" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="100" y="146" fill="#ffd54a" font-size="18" font-weight="bold">第 2 层 · 身份</text>
    <text x="280" y="146" fill="#e8ecf3" font-size="16">RBAC + ServiceAccount：谁能做什么操作 🪪</text>
    <rect x="60" y="182" width="780" height="64" rx="12" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="100" y="222" fill="#5dd97c" font-size="18" font-weight="bold">第 3 层 · 容器</text>
    <text x="280" y="222" fill="#e8ecf3" font-size="16">SecurityContext + PSA：容器自己能干什么 🛡️</text>
  </svg>
  <div class="cmd" style="margin-top:20px">速记：runAsNonRoot 最重要；PSS 选 Restricted；
升级走 warn → audit → enforce。</div>
  <p class="footer-note" style="margin-top:14px">攻击者只需要一个突破口 —— 任何一层缺失，全盘皆输。安全不是一蹴而就，是持续的过程 🏃</p>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
