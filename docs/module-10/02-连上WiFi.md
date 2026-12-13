<div class="eli5-esp32 eli5-e02">
<div class="stage">
  <h1>📶 EP2：连上 WiFi，第一次上网</h1>
  <p class="sub">ESP32 从入门到精通 · 第 2 关 / 共 5 关 —— 会上网的芯片，才能指挥电脑里的 AI</p>
</div>
<div class="stage">
  <h2>🏠 类比：ESP32 上网 = 你连家里 WiFi</h2>
  <div class="grid">
    <div class="box"><div class="ico">📱</div><div class="t">你连 WiFi</div><div class="d">选网络 → 输密码<br>连上后能收发消息</div></div>
    <div class="box"><div class="ico">🤝</div><div class="t">ESP32 连 WiFi</div><div class="d">代码里写 WiFi 名 + 密码<br>连上后同样能收发</div></div>
    <div class="box"><div class="ico">🆔</div><div class="t">连上后有地址</div><div class="d">家里会给它分一个<br>IP 地址（如 192.168.1.7）</div></div>
  </div>
  <p class="hint">就这么简单。这一关需要的硬件：<strong>只有上一关那块板子，一分钱不用加</strong>（自带 WiFi）</p>
</div>
<div class="stage">
  <h2>⚡ 全部代码：20 行连上网</h2>
  <pre><span class="kw">#include</span> &lt;WiFi.h&gt;              <span class="cm">// WiFi 魔法库</span>
<span class="kw">const char</span>* ssid     = <span class="kw">"你家WiFi名"</span>;
<span class="kw">const char</span>* password = <span class="kw">"WiFi密码"</span>;
<span class="kw">void setup</span>() {
  Serial.begin(115200);         <span class="cm">// 打开"对讲机"和电脑聊天</span>
  WiFi.begin(ssid, password);   <span class="cm">// 开始连接</span>
  <span class="kw">while</span> (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(<span class="kw">"."</span>);          <span class="cm">// 连接中，每半秒打个点</span>
  }
  Serial.println(<span class="kw">"</span><span class="kw">\n连上啦！IP: "</span> + WiFi.localIP().toString());
}
<span class="kw">void loop</span>() {}                  <span class="cm">// 连上就没事干了，躺平</span></pre>
  <p class="hint">把 <strong>WiFi名 / 密码</strong> 改成你家的，烧录。打开<strong>串口监视器</strong>（右上角放大镜图标），波特率选 115200</p>
</div>
<div class="stage">
  <h2>👀 成功长什么样</h2>
  <svg viewBox="0 0 900 300" width="900">
    <rect x="60" y="30" rx="14" width="780" height="180" fill="#0a101c"/>
    <text x="90" y="70" font-size="17" fill="#5d7397" font-family="monospace">串口监视器</text>
    <text x="90" y="110" font-size="17" fill="#7fd0ff" font-family="monospace">....</text>
    <text x="90" y="150" font-size="17" fill="#7fe8d8" font-family="monospace" font-weight="bold">连上啦！IP: 192.168.1.7</text>
    <text x="90" y="190" font-size="17" fill="#ffd54f" font-family="monospace">🎉 宣布：本芯片已接入互联网</text>
    <!-- router -->
    <rect x="380" y="245" rx="10" width="140" height="40" fill="#19b5a3"/>
    <text x="450" y="272" text-anchor="middle" font-size="16" fill="#0e1420" font-weight="bold">路由器 📡</text>
    <path d="M310,240 Q450,205 590,240" stroke="#4fc3f7" stroke-width="4" fill="none" stroke-dasharray="8 6"/>
  </svg>
  <div class="ok">✅ 看到这行字 = 第 2 关通关！ESP32 从「离线小板子」进化成「联网小电脑」</div>
  <div class="warn">⚠️ 三个常见坑：<br>1️⃣ 串口监视器乱码 → 波特率没选 <strong>115200</strong><br>2️⃣ 连不上 → 检查名字密码，<strong>很多家庭路由是 2.4G/5G 双频同名</strong>，尽量连 2.4G<br>3️⃣ 公司/校园网常拦设备，先用手机热点测试最稳</div>
</div>
<div class="stage">
  <h2>🎁 加餐：让它访问一个网页</h2>
  <p class="hint" style="margin-top:0;">连上网只是第一步，再试一手「抓网页」——发 HTTP 请求拿回内容：</p>
  <pre><span class="kw">#include</span> &lt;WiFi.h&gt;
<span class="kw">#include</span> &lt;HTTPClient.h&gt;      <span class="cm">// HTTP 请求库</span>
<span class="kw">void loop</span>() {
  HTTPClient http;
  http.begin(<span class="kw">"http://example.com"</span>);  <span class="cm">// 目标网址</span>
  int code = http.GET();              <span class="cm">// 发请求</span>
  Serial.println(<span class="kw">"状态码: "</span> + String(code));  <span class="cm">// 200 = 成功</span>
  http.end();
  delay(10000);                       <span class="cm">// 每10秒抓一次</span>
}</pre>
  <div class="ok">✅ 打印出 <strong>200</strong> = ESP32 成功从互联网拿回了一个网页 —— 这正是将来宠物给 AI Agent 下命令的通道</div>
</div>
<div class="stage">
  <h2>📦 本关收获 & 下一关</h2>
  <div class="grid">
    <div class="box"><div class="ico">📶</div><div class="t">WiFi.h</div><div class="d">三行核心：<br>begin / status / localIP</div></div>
    <div class="box"><div class="ico">📻</div><div class="t">Serial 调试</div><div class="d">板子和电脑的"对讲机"<br>115200 波特率</div></div>
    <div class="box"><div class="ico">🌍</div><div class="t">HTTP GET</div><div class="d">从网上抓内容<br>200 = 成功</div></div>
    <div class="box"><div class="ico">🕳️</div><div class="t">三个坑</div><div class="d">波特率乱码<br>优先 2.4G<br>热点最稳</div></div>
  </div>
  <p class="hint">下一关 <strong>EP3：接传感器看懂世界</strong> —— 温度、光线、距离，它开始长出"感官" · 关注不迷路 🐾</p>
</div>
</div>


---

<div class="wechat-cta" markdown>

![](../assets/wechat-qrcode.png)

**👇 扫码关注公众号「玥哲」**，获取更多图解技术内容

</div>
