<div class="eli5-page">
<!-- SECTION 1: 封面 -->
<div class="section">
  <div class="tag">K8s 系列 · 第 28 篇</div>
  <h1>上线还在手工搬？<br>换自动驾驶</h1>
  <p class="sub">git push 之后的一切，<br>都应该自动发生</p>
  <svg viewBox="0 0 900 320">
    <!-- manual -->
    <rect x="30" y="40" width="390" height="240" rx="20" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="3"/>
    <text x="225" y="85" text-anchor="middle" fill="#ff6b6b" font-size="26" font-weight="bold">🚗 手动挡：人工搬运</text>
    <text x="225" y="125" text-anchor="middle" fill="#e8ecf3" font-size="17">提工单 → 运维 scp 上服务器</text>
    <text x="225" y="157" text-anchor="middle" fill="#e8ecf3" font-size="17">停服务 → 换文件 → 重启</text>
    <text x="225" y="189" text-anchor="middle" fill="#e8ecf3" font-size="17">报错想回滚 → 没有备份</text>
    <text x="225" y="245" text-anchor="middle" fill="#ff6b6b" font-size="20" font-weight="bold">凌晨三点在群里道歉 🌃</text>
    <!-- arrow -->
    <text x="450" y="180" text-anchor="middle" fill="#5f7392" font-size="56">➜</text>
    <!-- auto -->
    <rect x="480" y="40" width="390" height="240" rx="20" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="675" y="85" text-anchor="middle" fill="#5dd97c" font-size="26" font-weight="bold">🛞 自动驾驶：CI/CD</text>
    <text x="675" y="125" text-anchor="middle" fill="#e8ecf3" font-size="17">git push → 自动测试 + 构建</text>
    <text x="675" y="157" text-anchor="middle" fill="#e8ecf3" font-size="17">自动部署 → 健康检查通过</text>
    <text x="675" y="189" text-anchor="middle" fill="#e8ecf3" font-size="17">出问题？改一行配置回滚</text>
    <text x="675" y="245" text-anchor="middle" fill="#5dd97c" font-size="20" font-weight="bold">30 秒恢复，睡个安稳觉 😴</text>
  </svg>
</div>
<!-- SECTION 2: CI -->
<div class="section">
  <div class="tag" style="background:#2f6fed">01 · CI 持续集成</div>
  <h2>CI = 出厂的质检流水线 🏭</h2>
  <p class="sub">把代码加工成合格的"罐头"（镜像）</p>
  <svg viewBox="0 0 900 280">
    <!-- input -->
    <rect x="40" y="90" width="170" height="110" rx="14" fill="#1a2334" stroke="#5dd97c" stroke-width="2"/>
    <text x="125" y="135" text-anchor="middle" font-size="30">👨‍💻</text>
    <text x="125" y="170" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">git push</text>
    <!-- belt -->
    <rect x="270" y="90" width="390" height="110" rx="14" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="465" y="125" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">自动流水线</text>
    <text x="465" y="160" text-anchor="middle" fill="#e8ecf3" font-size="15">编译 → 单元测试 → 安全扫描 → 打包镜像</text>
    <!-- output -->
    <rect x="700" y="90" width="170" height="110" rx="14" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="785" y="135" text-anchor="middle" font-size="30">📦</text>
    <text x="785" y="170" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">镜像仓库</text>
    <!-- arrows -->
    <path d="M 210 145 L 265 145" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 265 145 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 660 145 L 695 145" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 695 145 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="250" text-anchor="middle" fill="#9fb0c9" font-size="17">不合格的罐头当场打回——带病镜像根本进不了仓库 🚫</text>
  </svg>
  <p class="footer-note">关键指标：<span class="em">构建 < 5 分钟</span>。超过 10 分钟，程序员就去喝咖啡不提交了 ⏱️</p>
</div>
<!-- SECTION 3: CD -->
<div class="section">
  <div class="tag" style="background:#ffd54a; color:#1a2334">02 · CD 两种口味</div>
  <h2>Delivery 还是 Deployment？🍔</h2>
  <p class="sub">一个送到门口等人签收，一个直接送进屋</p>
  <div class="grid2">
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🚪</div>
      <b style="font-size:19px;color:#ffd54a">持续交付 Delivery</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">自动送到生产门口<br><span class="em">但要人工点头才进门</span><br>适合金融 / 医疗等审批行业 🏦</p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:44px">🚀</div>
      <b style="font-size:19px;color:#5dd97c">持续部署 Deployment</b>
      <p style="color:#9fb0c9;font-size:16px;margin-top:6px">从代码到生产<span class="ok">全程自动</span><br>没人碰方向盘 🛞<br>适合互联网，前提是测试够硬 ✅</p>
    </div>
  </div>
  <p class="footer-note">分工一句话：<span class="em">CI 把代码做成镜像，CD 把镜像安全放上生产</span>——就这么简单</p>
</div>
<!-- SECTION 4: 三代演进 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">03 · 三代演进</div>
  <h2>从拖拉机到自动驾驶 🚗</h2>
  <p class="sub">K8s 交付方案的三次换代</p>
  <svg viewBox="0 0 900 300">
    <!-- gen1 -->
    <rect x="40" y="30" width="260" height="230" rx="16" fill="#2b1a1e" stroke="#ff6b6b" stroke-width="2"/>
    <text x="170" y="80" text-anchor="middle" font-size="34">🚜</text>
    <text x="170" y="118" text-anchor="middle" fill="#ff6b6b" font-size="19" font-weight="bold">一代 · Shell 脚本</text>
    <text x="170" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">手摇拖拉机</text>
    <text x="170" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">版本靠人脑记</text>
    <text x="170" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">回滚靠翻聊天记录</text>
    <text x="170" y="238" text-anchor="middle" fill="#ff6b6b" font-size="15" font-weight="bold">Jenkins + deploy.sh</text>
    <!-- gen2 -->
    <rect x="320" y="30" width="260" height="230" rx="16" fill="#3a2e1a" stroke="#ffd54a" stroke-width="2"/>
    <text x="450" y="80" text-anchor="middle" font-size="34">🚙</text>
    <text x="450" y="118" text-anchor="middle" fill="#ffd54a" font-size="19" font-weight="bold">二代 · 模板驱动</text>
    <text x="450" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">自动挡</text>
    <text x="450" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">配置进 Git 版本化</text>
    <text x="450" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">但有人手改集群就漂移</text>
    <text x="450" y="238" text-anchor="middle" fill="#ffd54a" font-size="15" font-weight="bold">GitLab CI + Helm</text>
    <!-- gen3 -->
    <rect x="600" y="30" width="260" height="230" rx="16" fill="#122b1e" stroke="#5dd97c" stroke-width="3"/>
    <text x="730" y="80" text-anchor="middle" font-size="34">🛞</text>
    <text x="730" y="118" text-anchor="middle" fill="#5dd97c" font-size="19" font-weight="bold">三代 · GitOps</text>
    <text x="730" y="150" text-anchor="middle" fill="#e8ecf3" font-size="15">自动驾驶</text>
    <text x="730" y="180" text-anchor="middle" fill="#9fb0c9" font-size="14">Git 是唯一真相</text>
    <text x="730" y="206" text-anchor="middle" fill="#9fb0c9" font-size="14">Agent 盯着，永不漂移</text>
    <text x="730" y="238" text-anchor="middle" fill="#5dd97c" font-size="15" font-weight="bold">GitHub Actions + Argo CD</text>
  </svg>
  <p class="footer-note">换代逻辑：人的参与越少，<span class="em">事故和漂移越少</span>——自动化不是偷懒，是保命</p>
</div>
<!-- SECTION 5: GitOps -->
<div class="section">
  <div class="tag" style="background:#5dd97c; color:#122b1e">04 · GitOps</div>
  <h2>自动驾驶的核心：Git 是唯一真相 🧭</h2>
  <p class="sub">不把配置推进集群，让 Agent 从 Git 自己拉</p>
  <svg viewBox="0 0 900 300">
    <!-- git repo -->
    <rect x="40" y="80" width="230" height="140" rx="16" fill="#1a2334" stroke="#ffd54a" stroke-width="2"/>
    <text x="155" y="125" text-anchor="middle" font-size="30">📁</text>
    <text x="155" y="160" text-anchor="middle" fill="#ffd54a" font-size="18" font-weight="bold">Git 仓库</text>
    <text x="155" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">image: myapp:abc123</text>
    <!-- agent -->
    <rect x="335" y="80" width="230" height="140" rx="16" fill="#1a2334" stroke="#5dd97c" stroke-width="3"/>
    <text x="450" y="125" text-anchor="middle" font-size="30">🤖</text>
    <text x="450" y="160" text-anchor="middle" fill="#5dd97c" font-size="18" font-weight="bold">Argo CD 监控员</text>
    <text x="450" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">24 小时盯着两边对比</text>
    <!-- cluster -->
    <rect x="630" y="80" width="230" height="140" rx="16" fill="#1a2334" stroke="#2f6fed" stroke-width="2"/>
    <text x="745" y="125" text-anchor="middle" font-size="30">☸️</text>
    <text x="745" y="160" text-anchor="middle" fill="#2f6fed" font-size="18" font-weight="bold">K8s 集群</text>
    <text x="745" y="190" text-anchor="middle" fill="#9fb0c9" font-size="14">实际跑的状态</text>
    <!-- arrows -->
    <path d="M 270 150 L 330 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 330 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <path d="M 565 150 L 625 150" stroke="#5dd97c" stroke-width="3"/>
    <path d="M 625 150 l -12 -7 l 0 14 z" fill="#5dd97c"/>
    <text x="450" y="268" text-anchor="middle" fill="#e8ecf3" font-size="17">发现两边不一致 → 自动拉齐：<span class="em">集群永远等于 Git 里的声明</span></text>
  </svg>
  <p class="footer-note">魔法三连 🎯：部署 = 改 Git · 回滚 = <span class="ok">git revert</span> · 审计 = <span class="ok">git log</span></p>
</div>
<!-- SECTION 6: 踩坑 -->
<div class="section">
  <div class="tag" style="background:#ff6b6b">05 · 上高速前检查</div>
  <h2>自动化路上的三个陷阱 🕳️</h2>
  <p class="sub">跑得越快，坑越要提前填</p>
  <div class="grid3">
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🏷️</div>
      <b style="font-size:18px;color:#ff6b6b">镜像用 latest</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">跑的是哪版？不知道<br>回滚回哪版？靠猜<br><span class="em">用 Git commit SHA 做标签</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🔓</div>
      <b style="font-size:18px;color:#ff6b6b">CI 直接动集群</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">流水线拿 admin 权限<br>等于把方向盘交给实习生<br><span class="ok">部署只交给 GitOps Agent</span></p>
    </div>
    <div class="card" style="text-align:center">
      <div style="font-size:40px">🐢</div>
      <b style="font-size:18px;color:#ff6b6b">构建太慢</b>
      <p style="color:#9fb0c9;font-size:15px;margin-top:6px">15 分钟一杯咖啡 ☕<br>流水线被下一个 push 打断<br><span class="em">缓存依赖层 + 并行测试</span></p>
    </div>
  </div>
  <div class="cmd"># 生产环境铁律：
# ① tag 用 commit SHA，永远不用 latest
# ② 高危漏洞扫描不过 → 直接阻断发布 🚫</div>
</div>
<!-- SECTION 7: 总结 -->
<div class="section">
  <div class="tag" style="background:#8b5cf6">06 · 总结</div>
  <h2>一句话记住 CI/CD 🎯</h2>
  <p class="sub">CI 管造，CD 管送，GitOps 管不跑偏</p>
  <div class="card" style="text-align:center">
    <p style="font-size:24px; line-height:1.7">
    <span style="color:#2f6fed;font-weight:700">CI</span> = 代码 → 镜像的质检流水线 🏭<br>
    <span style="color:#ffd54a;font-weight:700">CD</span> = 镜像 → 生产的安全运输 🚚<br>
    <span style="color:#5dd97c;font-weight:700">GitOps</span> = 部署变成 Git 操作 🧭</p>
    <p class="footer-note" style="margin-top:16px">新项目推荐组合：<span class="em">GitHub Actions + Argo CD + Kustomize</span>——社区用得最多，坑都有人踩过</p>
  </div>
  <div class="cmd">下集预告：Helm——K8s 的应用商店，一条命令装好全家桶 🛍️</div>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多 K8s 实战内容

</div>
