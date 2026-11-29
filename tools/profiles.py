"""Build the shared, self-contained main configuration from public routing data."""
import ipaddress
import fnmatch
from common import CN_DIRECT, ROOT, domain, domain_set, read_json, repo_base, suffixes, within

LAN_ROUTES = ('127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '::1/128', 'fc00::/7', 'fe80::/10')
# The original configuration's LAN rules, kept verbatim (they resolve domains that point at LAN hosts).
ORIGINAL_LAN = ('192.168.0.0/16', '10.0.0.0/8', '172.16.0.0/12', '127.0.0.0/8')
RULE_TYPES = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'USER-AGENT', 'IP-CIDR', 'IP-CIDR6', 'DST-PORT'}
MANUAL_TITLE = '手工直连例外（原配置开头，优先于其余代理规则）'
LEGACY_TITLE = '原配置全部显式代理规则（原样、原顺序）'
GENERAL = [
    'bypass-system = true',
    'skip-proxy = 192.168.0.0/16, 10.0.0.0/8, 172.16.0.0/12, localhost, *.local, captive.apple.com',
    'tun-excluded-routes = 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8, 169.254.0.0/16, 172.16.0.0/12, 192.0.0.0/24, 192.0.2.0/24, 192.88.99.0/24, 192.168.0.0/16, 198.51.100.0/24, 203.0.113.0/24, 224.0.0.0/4, 255.255.255.255/32, 239.255.255.250/32',
    # AliDNS and Tencent DNSPod: on mobile data the carrier's DNS timed out for some proxy servers' names, so nodes
    # answered latency tests but carried nothing; these two resolved them (owner's phone and Mac, 2026-11-02). Since
    # 2026-11-29 the same two over DoH, DNS over HTTPS, so the carrier cannot read the query names. The DoH servers are
    # given by IP and the fallback is the same two resolvers in plain DNS, so nothing depends on the carrier's DNS
    # (server-side check, 2026-11-29: DoH host names would need the system DNS to look them up first). AliDNS still
    # answers blocked foreign names with fake addresses; routing sends those names to the proxy by domain anyway.
    # Shadowrocket asks both at once and takes the first answer; the fallback applies after a failure or 2 seconds.
    # Domestic resolvers only: foreign ones are easily interfered with on the direct path.
    'dns-server = https://223.5.5.5/dns-query, https://1.12.12.12/dns-query',
    'fallback-dns-server = 223.5.5.5, 119.29.29.29',
    # IPv6 first: AAAA answers win where the network has IPv6, IPv4 is used where it has none. Server logs confirmed
    # both on 2026-10-28 (the dual-stack node went over IPv6 on IPv6 broadband, over IPv4 with the Mac's IPv6 off).
    'ipv6 = true', 'prefer-ipv6 = true', 'dns-direct-system = false',
    'icmp-auto-reply = true', 'always-reject-url-rewrite = false',
    'private-ip-answer = true', 'dns-direct-fallback-proxy = false',
    'udp-policy-not-supported-behaviour = REJECT',
    # QUIC / HTTP/3 (UDP 443) is refused on the device for every connection, direct or proxied, so browsers and apps go
    # straight to TCP; the owner's server drops UDP 443 anyway (since 2026-10-28). This built-in option keeps [Rule] free
    # of REJECT; it replaced the equivalent first rule AND,((PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP on 2026-11-02.
    'block-quic = all',
    # Off here. The owner's phone and Mac turn it on in a local module that also maps the airport's entry domains to
    # nearer entries (2026-11-27). Those domains are given to paying users only, so they never go into this public
    # profile, and its [Host] maps nothing but localhost (validate.py), so the switch cannot reroute any shared rule.
    'use-local-host-item-for-proxy = false',
]
URL_REWRITE = ["'^https?://(www.)?g.cn($|/.*)' 'https://www.google.com$2' 302",
               "'^https?://(www.)?google.cn($|/.*)' 'https://www.google.com$2' 302"]


def rule_list(path, policy):
    """Read a verbatim rule list; every active line must use the expected policy."""
    rows = []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(',')
        if len(parts) < 3 or parts[0] not in RULE_TYPES or parts[2] != policy:
            raise ValueError(f'{path.name}: unexpected rule: {line}')
        rows.append(line)
    if len(rows) != len(set(rows)):
        raise ValueError(f'{path.name}: duplicate rule')
    return rows


def sections(root):
    """Ordered [Rule] sections. Explicit PROXY rules always precede every domestic DIRECT group."""
    data = read_json(root / 'data/routing.json')
    seen_domains = {}
    before_ssh, proxy_groups, direct_groups = [], [], []
    for group in data['groups']:
        if group['policy'] not in {'PROXY', 'DIRECT'}:
            raise ValueError('invalid public routing policy')
        for host in group['domains']:
            domain(host)
            if host in seen_domains:
                raise ValueError('duplicate public routing domain: ' + host)
            seen_domains[host] = group['policy']
        rows = [f"DOMAIN-SUFFIX,{host},{group['policy']}" for host in group['domains']]
        if group.get('before_ssh'):
            # Ahead of the manual section's DST-PORT,22,DIRECT: WRDS needs its fixed exit for SSH too (2026-11-29).
            if group['policy'] != 'PROXY':
                raise ValueError('only PROXY groups may precede the SSH rule')
            before_ssh.append((group['name'], rows))
        else:
            (proxy_groups if group['policy'] == 'PROXY' else direct_groups).append((group['name'], rows))
    for host in data['former_direct_now_proxy']['domains']:
        domain(host)
        if host in seen_domains:
            raise ValueError('former direct domain is still listed in a routing group: ' + host)
    asn = [f"IP-ASN,{int(item['asn'])},DIRECT,no-resolve" for item in data['asn_direct']]
    lan = [f'IP-CIDR,{n},DIRECT' for n in ORIGINAL_LAN]
    lan += [f'IP-CIDR,{n},DIRECT,no-resolve' for n in LAN_ROUTES if n not in ORIGINAL_LAN]
    result = [*before_ssh,
              (MANUAL_TITLE, rule_list(root / 'data/manual-direct.list', 'DIRECT')),
              (LEGACY_TITLE, rule_list(root / 'data/legacy-proxy.list', 'PROXY')),
              *proxy_groups, *direct_groups,
              # Mainland sites go direct by name, without a local lookup for GEOIP (which failed while DoH was given by host
              # name, 2026-11-29). This repository's set (tools/build.py) names them; it follows every PROXY rule.
              ('国内常见域名直连（本仓库生成的域名表，排在全部代理规则之后）', [f'DOMAIN-SET,{repo_base(root)}/{CN_DIRECT},DIRECT']),
              ('腾讯 IP 直连', asn), ('其余 .cn 域名', ['DOMAIN-SUFFIX,cn,DIRECT']), ('局域网', lan),
              ('中国大陆 IP 直连', ['GEOIP,CN,DIRECT']), ('其余流量走代理', ['FINAL,PROXY'])]
    # Drop exact repeats so an explicit legacy rule and a curated group never emit the same line twice.
    emitted, out = set(), []
    for title, rows in result:
        rows = [r for r in rows if not (r in emitted or emitted.add(r))]
        out.append((title, rows))
    return out


def profile(root, base):
    rows = [
        '#!name=分流主配置（手机 + Mac 共用）',
        '#!desc=iPhone/iPad/Mac 共用分流；国内直连、国外代理；手机去广告另加模块',
        '# SPDX-License-Identifier: GPL-3.0-only',
        '# 公开配置：不含节点、账号、证书或私人服务器地址。首页继续选择自己的节点，路由选「配置」。',
        '# 远程更新会覆盖本地修改；HTTPS 解密证书请放在手机本地的证书模块里。',
        '', '[General]', *GENERAL, f'update-url = {base}/dist/config/main.conf', '', '[Rule]']
    for title, rules in sections(root):
        if rules:
            rows += [f'# {title}', *rules, '']
    rows += ['[Host]', 'localhost = 127.0.0.1', '', '[URL Rewrite]', *URL_REWRITE, '']
    return '\n'.join(rows)


def route_for_test(text, host, port=443, destination_ip=None, country=None, user_agent='', asn=None, root=ROOT):
    """Small static policy evaluator, not a Shadowrocket or DNS emulator.

    GEOIP matches when the request has an address: an IP host, or a name whose local lookup the caller supplies as
    destination_ip. On the owner's Mac (2026-11-29) a name resolving to a mainland address went to the proxy while DoH
    was given by host name, and the same test went direct after DoH was given by IP: GEOIP for a name works only when
    the local lookup does. A name without destination_ip models a failed lookup.
    DOMAIN-SET reads the local file of this repository that the URL names."""
    section = None
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    address = ipaddress.ip_address(destination_ip) if destination_ip else literal
    def domain_set_matches(url):
        base = repo_base(root) + '/'
        rel = url[len(base):] if url.startswith(base) else ''
        if not rel.startswith('dist/rules/') or '..' in rel.split('/'):
            raise ValueError('static tests only read this repository\'s own domain sets: ' + url)
        exact, covering = domain_set(root / rel)
        return host in exact or any(s in covering for s in suffixes(host))
    def matches(parts):
        kind, value = parts[:2]
        if kind == 'DST-PORT':
            return port == int(value)
        if kind == 'DOMAIN':
            return host == value
        if kind == 'DOMAIN-SUFFIX':
            return within(host, value)
        if kind == 'DOMAIN-KEYWORD':
            return value in host
        if kind == 'USER-AGENT':
            return fnmatch.fnmatchcase(user_agent, value)
        if kind in {'IP-CIDR', 'IP-CIDR6'}:
            network = ipaddress.ip_network(value)
            return bool(address and address.version == network.version and address in network)
        if kind == 'IP-ASN':
            return asn == int(value)
        if kind == 'GEOIP':
            return address is not None and country == value
        if kind == 'DOMAIN-SET':
            return literal is None and domain_set_matches(value)
        raise ValueError('unsupported static test rule: ' + kind)
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('['):
            section = line
        if section != '[Rule]' or not line or line.startswith(('#', '[')):
            continue
        parts = line.split(',')
        kind = parts[0]
        if kind == 'FINAL':
            return parts[1]
        if matches(parts):
            return parts[2]
    raise ValueError('profile lacks FINAL')
