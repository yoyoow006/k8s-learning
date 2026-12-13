<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 19 篇</div>
  <h1>没有 RBAC 人人都是 root？<br>装门禁</h1>
  <p class="sub">谁来能进、能进哪间房、能翻哪个抽屉，<br>你说了算</p>
  <svg viewBox="0 0 900 320">
    <!-- no rbac -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">❌ 没有门禁的大楼</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">实习生手滑删掉生产环境</text>
    <text x="225" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">谁都能翻密码抽屉</text>
    <text x="225" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">出了事查不到是谁干的</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="21" font-weight="bold">人人都是 root 😱</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- rbac -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">✅ 有门禁的大楼</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="18">实习生：只能看，不能删</text>
    <text x="675" y="160" text-anchor="middle" fill="#e8ecf3" font-size="18">开发：进不了运维的机房</text>
    <text x="675" y="195" text-anchor="middle" fill="#e8ecf3" font-size="18">刷卡记录：谁干了啥都有账</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="21" font-weight="bold">RBAC = K8s 门禁系统 🚪</text>
  </svg>
</div>
<!-- SECTION 2: 四大资源 -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · 门禁三件套</div>
  <h2>规则 + 绑定 + 人 = 权限链 🔗</h2>
  <p class="sub">RBAC 设计极简：只有四个资源，两两配对</p>
  <svg viewBox="0 0 900 300">
    <!-- Role -->
    <rect x="40" y="90" width="220" height="120" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="150" y="135" text-anchor="middle" font-size="30">📜</text>
    <text x="150" y="170" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">Role 权限规则</text>
    <text x="150" y="196" text-anchor="middle" fill="#9fb0c9" font-size="14">能干什么 · 只管一个部门</text>
    <!-- Binding -->
    <rect x="340" y="90" width="220" height="120" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="135" text-anchor="middle" font-size="30">🔗</text>
    <text x="450" y="170" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">Binding 绑定关系</text>
    <text x="450" y="196" text-anchor="middle" fill="#9fb0c9" font-size="14">权限给谁 · 中间桥梁</text>
    <!-- User -->
    <rect x="640" y="90" width="220" height="120" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="750" y="135" text-anchor="middle" font-size="30">🧑‍💻</text>
    <text x="750" y="170" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">用户 / 机器人</text>
    <text x="750" y="196" text-anchor="middle" fill="#9fb0c9" font-size="14">User / Group / SA</text>
    <!-- arrows -->
    <path d="M 260 150 L 335 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 335 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 560 150 L 635 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 635 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="255" text-anchor="middle" fill="#9fb0c9" font-size="17">带 Cluster 前缀的版本（ClusterRole / ClusterRoleBinding）= 全楼通用版 🏢</text>
  </svg>
  <p class="footer-note">彩蛋组合：<span class="em">ClusterRole + RoleBinding</span> = 全楼统一的权限模板，但只在某个部门生效 —— 免得每个部门都抄一遍规则</p>
</div>
<!-- SECTION 3: 规则怎么写 -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · 规则怎么写</div>
  <h2>三个空格填完就是一张权限单 📝</h2>
  <p class="sub">资源 + 动作，像填一张门禁申请表</p>
  <svg viewBox="0 0 900 280">
    <!-- form -->
    <rect x="80" y="30" width="740" height="220" rx="18" fill="#1a2334"/>
    <text x="450" y="70" text-anchor="middle" fill="#e8ecf3" font-size="21" font-weight="bold">Role 权限申请表</text>
    <rect x="120" y="95" width="660" height="50" rx="10" fill="#233248"/>
    <text x="140" y="127" fill="#2f6fed" font-size="17" font-weight="bold">哪里生效？</text>
    <text x="330" y="127" fill="#e8ecf3" font-size="16">namespace: development（只在开发部门）</text>
    <rect x="120" y="155" width="660" height="50" rx="10" fill="#233248"/>
    <text x="140" y="187" fill="#ffd54a" font-size="17" font-weight="bold">对什么东西？</text>
    <text x="330" y="187" fill="#e8ecf3" font-size="16">resources: pods, deployments（容器和部署）</text>
    <rect x="120" y="215" width="660" height="26" rx="10" fill="#233248"/>
  </svg>
  <div class="cmd" style="margin-top:20px">verbs: ["get", "list", "watch"]   # 只能看：获取/列表/监听</div>
  <div class="grid3" style="margin-top:22px">
    <div class="pill"><b>get / list / watch</b>只能看 👀</div>
    <div class="pill"><b>create / update</b>能改 📝</div>
    <div class="pill"><b>delete / exec</b>能删能进 ⚠️</div>
  </div>
</div>
<!-- SECTION 4: 谁来领权限 -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">03 · 领卡的人</div>
  <h2>三种身份来刷卡 🎫</h2>
  <p class="sub">subjects 支持三种类型</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🧑‍💼</div>
      <b style="font-size:19px;color:#ffd54a">User 用户</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">公司正式员工<br>K8s 不存员工档案<br><span class="em">由外部系统（证书/LDAP）发证</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">👥</div>
      <b style="font-size:19px;color:#ffd54a">Group 组</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">整个部门一起授权<br>developers 一组全通<br><span class="em">省事，批量管理</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🤖</div>
      <b style="font-size:19px;color:#ffd54a">ServiceAccount</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">Pod 的身份卡<br>CI/CD 机器人也用它<br><span class="ok">K8s 原生管理，最常用 ✅</span></p>
    </div>
  </div>
  <p class="footer-note">实战四步：建 SA → 写 Role → Binding 绑定 → Pod 挂上 SA。完事机器人就有权限了 🤖</p>
</div>
<!-- SECTION 5: 内置角色 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">04 · 官方套餐</div>
  <h2>K8s 自带四个等级的工牌 🏷️</h2>
  <p class="sub">不用自己从零写规则，选套餐就行</p>
  <svg viewBox="0 0 900 300">
    <!-- ladder -->
    <rect x="60" y="30" width="180" height="230" rx="14" fill="#3a1e1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="150" y="80" text-anchor="middle" font-size="28">👑</text>
    <text x="150" y="115" text-anchor="middle" fill="#ff6b6b" font-size="19" font-weight="bold">cluster-admin</text>
    <text x="150" y="145" text-anchor="middle" fill="#e8ecf3" font-size="15">全楼所有钥匙</text>
    <text x="150" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">删节点改配置都行</text>
    <text x="150" y="215" text-anchor="middle" fill="#ff6b6b" font-size="15" font-weight="bold">慎用 ⚠️</text>
    <rect x="270" y="30" width="180" height="230" rx="14" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="360" y="80" text-anchor="middle" font-size="28">🗝️</text>
    <text x="360" y="115" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">admin</text>
    <text x="360" y="145" text-anchor="middle" fill="#e8ecf3" font-size="15">一个部门的全部钥匙</text>
    <text x="360" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">namespace 内几乎全权</text>
    <text x="360" y="215" text-anchor="middle" fill="#ffd54a" font-size="15">部门经理</text>
    <rect x="480" y="30" width="180" height="230" rx="14" fill="#1a2e3a" stroke="#2f6fed" stroke-width="2"/>
    <text x="570" y="80" text-anchor="middle" font-size="28">✏️</text>
    <text x="570" y="115" text-anchor="middle" fill="#2f6fed" font-size="19" font-weight="bold">edit</text>
    <text x="570" y="145" text-anchor="middle" fill="#e8ecf3" font-size="15">部门内能读能写</text>
    <text x="570" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">但动不了权限和密码</text>
    <text x="570" y="215" text-anchor="middle" fill="#2f6fed" font-size="15">开发者</text>
    <rect x="690" y="30" width="180" height="230" rx="14" fill="#122b1e" stroke="#5dd97c" stroke-width="2"/>
    <text x="780" y="80" text-anchor="middle" font-size="28">👀</text>
    <text x="780" y="115" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">view</text>
    <text x="780" y="145" text-anchor="middle" fill="#e8ecf3" font-size="15">只能看不能摸</text>
    <text x="780" y="172" text-anchor="middle" fill="#9fb0c9" font-size="14">实习生 / 访客</text>
    <text x="780" y="215" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">最安全 ✅</text>
  </svg>
  <p class="footer-note">原则：<span class="em">最小权限</span>—— 给需要的最低权限就好，全钥匙等于没门禁</p>
</div>
<!-- SECTION 6: 坑 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 踩坑指南</div>
  <h2>门禁系统的三个陷阱 🕳️</h2>
  <p class="sub">都是前人用血泪换来的</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">📍</div>
      <b style="font-size:18px;color:#ff6b6b">忘了写 namespace</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">Role 必须写部门<br>不写直接创建失败</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🔒</div>
      <b style="font-size:18px;color:#ff6b6b">roleRef 不能改</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">绑定的规则改了不生效<br>只能删掉重建<br><span class="em">防止权限被偷偷篡改</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">❌</div>
      <b style="font-size:18px;color:#ff6b6b">没有 "all" 动作</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">想要全部操作？<br>老老实实一个个列出来</p>
    </div>
  </div>
  <div class="cmd"># 写完权限别靠猜，一条命令验证：
kubectl auth can-i delete pods -n development
# no   ← 官方告诉你能不能 ✅</div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 RBAC 🎯</h2>
  <p class="sub">门禁三问：谁能进？进哪里？干什么？</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.6">
    <span style="color:#2f6fed;font-weight:700">Role</span> = 能干什么 📜<br>
    <span style="color:#ffd54a;font-weight:700">Binding</span> = 给谁干 🔗<br>
    <span style="color:#5dd97c;font-weight:700">SA</span> = 机器人身份证 🤖</p>
    <p class="footer-note" style="margin-top:16px">开发用 view，别给 cluster-admin —— 权限最小化永远是对的</p>
  </div>
  <div class="cmd">下集预告：ServiceAccount 深入 —— Pod 身份证背后的 Token 机制 🪪</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
