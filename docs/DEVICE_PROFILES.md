# 手机和 Mac 共用分流配置

手机和 Mac 导入**同一个远程主配置**，它只负责分流。手机再加去广告模块，Mac 默认不加。代理流量走首页选中的节点（见下面[节点与 IPv6](#节点与-ipv6)）。全局路由保持「配置」。所有文件都在本仓库，不引用别人的链接。

## 链接

| 模块列表里显示的名字 | 设备 | 链接 |
|---|---|---|
| 主配置（「配置」页导入，不是模块） | 手机 + Mac | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/config/main.conf` |
| 去广告① 广告域名拦截（免证书） | 手机 | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/modules/base.sgmodule` |
| 去广告② App 开屏与应用内广告（需证书） | 手机 | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/modules/app-ads.sgmodule` |
| 去广告③ 信息流净化·B站/知乎（需证书，可选） | 手机 | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/modules/response-cleaner.sgmodule` |
| 去广告④ YouTube（实验，需证书，可选） | 手机 | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/modules/youtube.sgmodule` |
| 去广告⑤ 微博完整版（实验，需证书，可选） | 手机 | `https://raw.githubusercontent.com/lucifer-holly/shadowrocket-rules/main/dist/modules/weibo.sgmodule` |
| 本机证书（你自己建的本地模块，不在仓库里） | 手机 | — |

- `base` 内存吃紧或 VPN 频繁断开时换 `lite.sgmodule`，两者二选一。
- 名字里的编号就是作用：① 拦广告域名，② App 开屏/应用内广告，③ 信息流净化，④ YouTube，⑤ 微博完整版。名字里带「需证书」的模块要配合本机证书模块。
- 微博模块只针对 App Store 里的「微博」（完整版），会解密 `api.weibo.cn`：删信息流、热搜、评论区、视频流里标了广告或推广的内容和推荐卡片，热搜本身保留。微博哪个页面打不开或变空白，先关它，再从后台划掉微博重新打开。
- 广告域名、广告 IP 的拦截全部在①；②③④⑤只放各 App 的接口规则和脚本，各模块之间没有重复的规则。
- `app-ads` 已包含 `apps-all` 的全部自维护规则；名字以「去广告②」开头的模块只开一个。
- YouTube 模块是实验性的：脚本来自第三方（已审核并固定版本），在 Surge 上测试，Shadowrocket 不保证兼容。YouTube 出现播放或加载异常时先关它。
- 主配置里没有广告规则、证书和脚本，Mac 直接用不会误解密。

## 首次设置

**两台设备都做：**

1. 先导出旧配置作为备份。
2. 配置 → 右上角 `+` → 粘贴主配置链接 → 下载 → 点它 → 使用配置。
3. 首页选日常用的节点，全局路由选「配置」。选「代理」时规则全部不执行：去广告模块的域名拦截失效，国内 App 也绕到海外节点。
4. 设置 → 自动更新：打开「配置」的自动后台更新（间隔 1 天）；手机再打开「模块」的自动更新。iOS 还需要在系统设置里允许 Shadowrocket 后台 App 刷新。

**只在手机做：**

5. 模块 → `+` → 粘贴 `base` 链接。先验证网页、AI、微信、登录、支付和 SSH。
6. HTTPS 解密：主配置 `ⓘ` → HTTPS 解密 → 生成新的 CA 证书 → 安装 → 系统设置里安装描述文件 → 通用 → 关于本机 → 证书信任设置，打开信任。
7. **建一个本地证书模块**（远程主配置每次更新都会覆盖本地修改，证书会丢）：主配置 `ⓘ` → HTTPS 解密 → 证书后面的 `ⓘ` → 复制；模块 → 新建模块，粘贴：

   ```text
   #!name=本机证书（只存在手机上，不要上传）
   [MITM]
   enable = true
   ```

   再在 `[MITM]` 下面加两行：`ca-passphrase` 加等号再写 HTTPS 解密页面「密码」一栏显示的值（每台设备生成的证书密码不同）；`ca-p12` 加等号再粘贴刚复制的证书内容。必须先完成第 6 步的安装和信任，再启用这个模块，否则可能提示 `No PKCS12 Certificates`。这个模块含私钥，只留在手机里。
8. 模块 → `+` → 粘贴 `app-ads` 链接；需要时再加 `response-cleaner`、`youtube`、`weibo`。完全退出目标 App 后重新打开，检查开屏、登录、下单和支付。

某个 App 异常时，先断开 Shadowrocket 试一次：断开后仍异常，就不是规则的问题。断开后正常，再逐个排查：先关 `app-ads`，仍异常再关 `base`。

## 主配置的分流顺序

从上到下逐条匹配，先命中先生效（据社区手册，Shadowrocket 编译时域名类规则先于 IP 类规则）：

| 顺序 | 内容 | 策略 |
|---|---|---|
| 0 | Penn/WRDS、Duo 和 GitHub（排在 22 端口直连之前，它们的 SSH 也走代理；2026-11-29） | PROXY |
| 1 | 旧配置开头的手工例外：`edu.cn`、腾讯会议、小红书、`yeah.net`、`flagos.io`、VS Code 两个更新地址、`198.18.3.254`、标准 SSH 端口 22 | DIRECT |
| 2 | 旧配置的**显式 PROXY 规则**，原样、原顺序（原 257 条；太宽的 `DOMAIN-KEYWORD,aka` 2026-11-29 改成第 3 步里 Akamai 的域名，现 256 条） | PROXY |
| 3 | AI（ChatGPT、Claude、Perplexity、Grok、Cursor、GitHub Copilot 等）、Google/YouTube、学术站、Netflix、Akamai、GitHub/Docker/Hugging Face、PayPal、Microsoft 在线账户与 Office/Outlook、Apple News | PROXY |
| 4 | Apple：App Store、iCloud、系统更新；Microsoft：Windows/Office 下载、系统更新、VS Code 扩展 | DIRECT |
| 5 | 国内常用 App、银行与支付（微信、QQ、支付宝、淘宝、京东、哔哩哔哩、小红书、美团、知乎、微博、抖音等） | DIRECT |
| 5½ | 国内域名直连表：本仓库从 dnsmasq-china-list 生成的约 11 万个国内域名（`DOMAIN-SET`，2026-11-29 起：国内网站按域名直接命中，不用先在本地查 DNS 再按 GEOIP 分流，见 [MAINTENANCE](MAINTENANCE.md#国内域名直连表cn-direct)），以及腾讯 IP 段 | DIRECT |
| 6 | 其余 `.cn` 域名、局域网、解析到中国大陆的 IP | DIRECT |
| 7 | 其余流量 | PROXY |

要点：

- **第 0、2、3 步排在国内直连之前**，所以要求代理的站点即使解析到国内 IP，也继续走代理；国内域名直连表也不会收这些域名（构建时剔除，`tools/validate.py` 检查）。
- `PROXY` 就是首页选中的节点。
- 旧配置里的海外学术站点、Steam、PT 站等 DIRECT 项不再整体继承：解析到海外 IP 时走代理，完整名单见 `data/routing.json` 的 `former_direct_now_proxy`。
- 私人服务器 IP 和私人域名不写进公开仓库。位于中国大陆的服务器（包括非 22 端口的 SSH）会被第 6 步的中国大陆 IP 直连覆盖。确实需要额外私人例外时，把规则加进手机的本地证书模块的 `[Rule]` 段；Mac 上同样新建一个本地模块。
- 测 SSH 走哪条线，要读到服务器的 SSH 欢迎行（`SSH-2.0-…`）。`nc -z` 只做 TCP 握手就关掉，Shadowrocket 根本不会建立出站连接，看不出分流结果（服务器那边 2026-11-29 实测）。
- 规则只处理进入 Shadowrocket 的流量。Mac 终端 SSH、Python 数据库连接是否经过客户端，取决于虚拟网卡和系统代理设置。

## 节点与 IPv6

- 主配置里不写节点名，规则里的 `PROXY` 就是首页选中的节点。2026-11-27 起日常走中转：首页选的节点用「代理通过」接在一个机场节点后面（美国前置；电信网络或手机热点下可以换日本前置），流量是 设备 → 机场前置 → 自己的服务器 → 网站；直连节点保留，出问题时在首页切回。两条线路在服务器上的出口相同，主配置不用为中转改动。
- 直连节点的域名同时有 IPv4 和 IPv6 地址，用 IPv4 还是 IPv6 由 Shadowrocket 自己选：主配置是 `ipv6 = true`、`prefer-ipv6 = true`，网络有 IPv6 时优先 IPv6，没有时用 IPv4。2026-10-28 服务器日志证实：有 IPv6 的移动宽带上直连节点的连接几乎都走 IPv6，Mac 关掉 IPv6 时同一个节点改走 IPv4。2026-10-28～11-27 日常用直连节点，不通时手动换另一个节点。
- 代理链断了：「代理通过」指向的节点没了（例如订阅更新后改了名），按手册（`close-if-proxy-chain-missing` 一节），Shadowrocket 默认跳过前置、直接连后面的节点，这条线路就会连不上。先在首页切回直连节点，再到中转用的节点右侧 `ⓘ` →「代理通过」重新选前置。
- 机场入口映射（2026-11-27）：机场订阅里节点的地址是几个入口域名，机场自己的托管配置用 `[Host]` 把它们映射到离主人更近的入口，并打开 `use-local-host-item-for-proxy = true`（隐式参数，手册：有本地映射时，代理连接用映射后的地址，而不是原来的主机名）。入口域名是机场只给付费用户的，不进公开仓库：手机和 Mac 上各建一个本机模块（配置 → 模块 → 新建模块），只写这个开关和映射。机场的订阅只在首页导入节点（首页的订阅不会带进配置里的 `[Host]` 和开关，所以才要这个模块）；不要在「配置」页使用机场的托管配置，那会整份替换主配置。手册说模块可以设通用参数、优先级高于配置，所以主配置里这个开关保持 `false`，`[Host]` 只有 `localhost`（`tools/validate.py` 检查）。设备上开关是开的，以后不要往主配置或公开模块里加别的 `[Host]` 映射：被映射的域名走代理时，会改用映射后的地址，不再由服务器解析。入口域名变了，只改设备上的模块。
- UDP（例如国外 App 的语音通话）：机场的 SS 订阅不转 UDP，Trojan 订阅转，但另一个对话 2026-11-27 的测试里 Trojan 更差，主人没有改用。前置是 SS 时，经中转的 UDP 会被主配置的 `udp-policy-not-supported-behaviour = REJECT` 直接拒绝（不会改走直连），国外 App 的通话只能靠 App 自己退回 TCP。以后要让 UDP 走中转：前置换成转 UDP 的节点，「设置 → UDP → 启用转发」、订阅和中转用的节点右侧 `ⓘ` 里的「UDP转发」都打开，服务器那边也要放行这条线路的 UDP；代理链能不能转 UDP 手册没写，没验证过。UDP 443 照样被 `block-quic` 屏蔽（下面一条）。国内 App 的通话走直连，不受影响。
- DNS：`dns-server = https://223.5.5.5/dns-query, https://1.12.12.12/dns-query`（阿里 DNS 和腾讯 DNSPod 的 DoH，DNS over HTTPS，即经 HTTPS 加密的 DNS 查询），`fallback-dns-server = 223.5.5.5, 119.29.29.29`（同样两家的普通 DNS）。沿革：11-02 之前是 `system`，用流量时运营商 DNS 解析部分代理服务器的域名超时，节点能测延迟却用不了，Wi-Fi 下正常，主人在手机和 Mac 上本地改成阿里、腾讯后恢复；2026-11-02 起是这两家的明文地址；11-29 主人要求改成 DoH（先用 `dns.alidns.com`、`doh.pub` 两个域名，当天主人在 iPhone 和 Mac 上确认正常），同日按服务器那边的检查改成按 IP 写、兜底不再用 `system`：DoH 写域名时要先靠系统 DNS 查出它的地址，兜底又是系统 DNS，运营商 DNS 出问题时会一起失效。11-29 10:00 UTC 在 Mac 上复测：Shadowrocket 连上了 223.5.5.5 和 1.12.12.12 的 443 端口，证书含 IP，校验通过；改成按 IP 之后，GEOIP 对域名请求也生效了（之前按主机名时没生效，推测是本地查询失败）。DoH 让运营商看不到查询内容；但它**不防 DNS 污染**：阿里 DoH 对被墙的域名照样返回假地址（服务器那边实测 `www.google.com` 返回 Facebook 的 IP），只是分流按域名把这类域名送去代理、由服务器解析，所以不受影响。直连网站的 HTTPS 握手里仍带明文域名（SNI，Server Name Indication，服务器名称指示），DoH 管不到。不用 1.1.1.1、8.8.8.8 这类国外 DNS（国内直连查询容易被干扰）。按社区手册：「DNS覆写」只解析直连类的域名，走代理的域名由代理服务器解析；没设 `proxy-dns-server` 时，节点的域名也用它解析；几个地址并行查询，用先返回的结果；支持 HTTP/3 的 DoH 会自动改走 HTTP/3（QUIC，UDP 443），链接后加 `#no-h3` 可以关掉（`block-quic = all` 管不管 Shadowrocket 自己的 DNS 查询，手册没写；11-29 真机上 DNS 正常，没有退回）；覆写查询失败或超过 2 秒，退回「备用DNS」。在设备上核对：配置 → 主配置右侧 `ⓘ` →「通用」→「DNS覆写」；DNS 日志（数据 → 代理 → DNS → 启用日志记录）记录每次查询由哪个 DNS 处理、用了多久。
- 不用自动切换分组：2026-10-28 试过 `fallback` 分组（「自动切换」，直连节点在前、另一个节点在后），服务器拦掉主人网络到直连节点 443 端口的连接后，分组仍停在直连节点、网页打不开；日志里分组对另一个节点做过健康检查，流量却没切过去，直到主人手动换节点。主人决定不再自动切换，当天撤回。原因推测和 Shadowrocket 的 fallback 判定方式或 `select=0` 有关，未证实。
- 主人的服务器丢弃 QUIC（UDP 443）。2026-11-02 起主配置 `[General]` 的 `block-quic = all` 在设备上就屏蔽所有 UDP 443（直连和代理都算），App 直接走 TCP；日志里 UDP 443 被拒绝或没有响应是正常的。这是 Shadowrocket 的「隐式参数」，「通用」页上没有开关，要看就在 配置 → 点主配置 →「预览配置」里找这一行。当天先用过一条同样效果的 REJECT 规则，真机可用，为了让主配置不带 REJECT 换成了这个选项。

## 修改与更新

- 分流数据：`data/manual-direct.list`（开头例外）、`data/legacy-proxy.list`（原配置的强制代理，现 256 条）、`data/routing.json`（其余分组）。修改后运行 `make build && make test`，提交到 main，设备下次更新时生效。
- 广告数据：anti-AD、HaGeZi Light、fmz200 去广告插件的静态规则，由 GitHub Actions 每天检查，通过全部检查后自动发布到 main；设备开着自动更新就会拿到。某个 App 被导入规则弄坏时，把它的主机加进 `data/app-ads-overrides.json`。
- 回滚：手机先关最近启用的模块；主配置有问题就切回旧配置备份。固定旧版本时，把链接里的 `main` 换成已知良好提交的完整 SHA。

静态测试覆盖 257 条规则的保留与优先级、手工例外、AI/Google/YouTube/WRDS 代理、SSH、PayPal、Apple/Microsoft 分流、国内直连、局域网和公开文件边界。这不是 iOS/macOS 真机验证。
