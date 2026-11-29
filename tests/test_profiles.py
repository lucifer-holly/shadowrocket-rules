import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from common import ROOT, repo_base, read_json, load_policy, optimize, is_blocked, within
from build import blocking_inputs
from profiles import LEGACY_TITLE, profile, route_for_test, rule_list, sections
from validate import check_public_profile


class SharedProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = repo_base()
        cls.text = profile(ROOT, cls.base)
        cls.legacy = rule_list(ROOT / 'data/legacy-proxy.list', 'PROXY')
        cls.manual = rule_list(ROOT / 'data/manual-direct.list', 'DIRECT')
        cls.rules = [l.strip() for l in cls.text.split('[Rule]')[1].split('[Host]')[0].splitlines()
                     if l.strip() and not l.startswith('#')]

    def route(self, host, *args, **kwargs):
        return route_for_test(self.text, host, *args, **kwargs)

    def test_original_proxy_rules_kept_in_order_before_domestic_direct(self):
        # 257 originally; DOMAIN-KEYWORD,aka also caught mainland names such as kakamobi.com and chinakaoyan.com and
        # was narrowed to Akamai's own domains with the owner's consent (2026-11-29).
        self.assertEqual(len(self.legacy), 256)
        # DOMAIN-SUFFIX,github.com,PROXY is emitted once, ahead of the SSH rule (owner's choice, 2026-11-29); the
        # rest keep their original order.
        early = set(self.rules[:self.rules.index(self.manual[0])])
        self.assertTrue(all(row in self.rules for row in self.legacy))
        positions = [self.rules.index(row) for row in self.legacy if row not in early]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn('DOMAIN-KEYWORD,aka,PROXY', self.rules)
        self.assertFalse([r for r in self.rules if r.startswith('DOMAIN-KEYWORD,') and 'aka' in r.split(',')[1]])
        for host in ['a248.e.akamai.net', 'e1234.dscb.akamaiedge.net', 'example.akamaihd.net', 'example.akamaized.net',
                     'www.akamai.com', 'a1.akadns.net']:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='CN'), 'PROXY')
        self.assertLess(positions[-1], self.rules.index('DOMAIN-SUFFIX,apple.com,DIRECT'))
        self.assertLess(positions[-1], self.rules.index('DOMAIN-SUFFIX,qq.com,DIRECT'))

    def test_original_proxy_rules_win_even_for_mainland_addresses(self):
        for row in self.legacy:
            kind, value = row.split(',')[:2]
            kwargs = {'country': 'CN'}
            if kind == 'DOMAIN':
                host = value
            elif kind == 'DOMAIN-SUFFIX':
                host = 'www.' + value
            elif kind == 'DOMAIN-KEYWORD':
                host = value + '.example.cn'
            elif kind == 'USER-AGENT':
                host, kwargs['user_agent'] = 'www.qq.com', value.replace('*', '/1.0')
            else:
                network = value.split('/')[0]
                host, kwargs['destination_ip'] = network, network
            with self.subTest(rule=row):
                self.assertEqual(self.route(host, **kwargs), 'PROXY')

    def test_manual_direct_exceptions_stay_first(self):
        # Only the Penn/WRDS and GitHub proxy rules (before_ssh, 2026-11-29) come ahead of the manual exceptions.
        start = self.rules.index(self.manual[0])
        self.assertEqual(self.rules[:start], ['DOMAIN-SUFFIX,upenn.edu,PROXY', 'DOMAIN-SUFFIX,duosecurity.com,PROXY',
                                              'DOMAIN-SUFFIX,github.com,PROXY'])
        self.assertEqual(self.rules[start:start + len(self.manual)], self.manual)
        for host in ['update.code.visualstudio.com', 'vscode.download.prss.microsoft.com',
                     'www.tsinghua.edu.cn', 'meeting.tencentmeeting.cn', 'mail.yeah.net', 'www.xiaohongshu.com']:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='US'), 'DIRECT')

    def test_ai_google_youtube_and_wrds_use_proxy_ahead_of_mainland_routing(self):
        hosts = ['chatgpt.com', 'api.openai.com', 'api.anthropic.com', 'claude.ai',
                 'gemini.google.com', 'generativelanguage.googleapis.com', 'www.google.com', 'www.google.cn',
                 'www.youtube.com', 'r1.googlevideo.com', 'copilot.microsoft.com',
                 'wrds-www.wharton.upenn.edu', 'wrds-rstudio.wharton.upenn.edu']
        for host in hosts:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='CN'), 'PROXY')

    def test_ssh_goes_direct_except_penn_wrds_and_github(self):
        # WRDS needs its fixed exit for SSH as well (server-side check, 2026-11-29), and the owner chose the proxy for
        # GitHub's SSH the same day: their rules precede DST-PORT,22. Other servers' SSH stays direct.
        self.assertEqual(self.route('wrds-cloud.wharton.upenn.edu', 22), 'PROXY')
        self.assertEqual(self.route('github.com', 22), 'PROXY')
        self.assertEqual(self.route('ssh.github.com', 443), 'PROXY')
        self.assertEqual(self.route('example.net', 22), 'DIRECT')
        self.assertEqual(self.route('raw.githubusercontent.com', 22), 'DIRECT')
        self.assertEqual(self.route('wrds-pgdata.wharton.upenn.edu', 9737), 'PROXY')
        # A server reached by IP on a custom SSH port: mainland addresses go direct via GEOIP, others use the proxy.
        self.assertEqual(self.route('192.0.2.10', 2222, destination_ip='192.0.2.10', country='CN'), 'DIRECT')
        self.assertEqual(self.route('192.0.2.10', 2222, destination_ip='192.0.2.10', country='US'), 'PROXY')

    def test_paypal_always_uses_proxy(self):
        for host in ['www.paypal.com', 'www.paypalobjects.com', 'paypal.me']:
            self.assertEqual(self.route(host, country='CN'), 'PROXY')

    def test_apple_and_microsoft_split(self):
        direct = ['apps.apple.com', 'iosapps.itunes.apple.com', 'updates.cdn-apple.com', 'is1-ssl.mzstatic.com',
                  'www.icloud.com', 'www.apple.com.cn', 'download.windowsupdate.com', 'www.microsoft.com',
                  'marketplace.visualstudio.com', 'gallerycdn.vsassets.io']
        proxy = ['apple-relay.apple.com', 'www.apple.news', 'copilot.microsoft.com', 'www.bing.com',
                 'login.microsoftonline.com', 'outlook.office365.com', 'login.live.com']
        for host in direct:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='US'), 'DIRECT')
        for host in proxy:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='CN'), 'PROXY')

    def test_domestic_payment_lan_and_fallback(self):
        for host in ['weixin.qq.com', 'www.bilibili.com', 'i0.hdslb.com', 'www.taobao.com', 'www.alipay.com',
                     'wx.tenpay.com', 'www.abchina.com', 'www.zhihu.com', 'unlisted.cn']:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='US'), 'DIRECT')
        self.assertEqual(self.route('203.0.113.5', destination_ip='203.0.113.5', asn=132203), 'DIRECT')
        # GEOIP decides requests made to an address. A name no rule lists goes to the proxy even when it resolves to a
        # mainland address (device, 2026-11-29); mainland names are listed in the domain set (test_cn_direct.py).
        self.assertEqual(self.route('198.51.100.7', destination_ip='198.51.100.7', country='CN'), 'DIRECT')
        self.assertEqual(self.route('198.51.100.7', destination_ip='198.51.100.7', country='US'), 'PROXY')
        self.assertEqual(self.route('unlisted.example', country='US'), 'PROXY')
        for address in ['192.168.1.2', '10.1.2.3', 'fd00::123', 'fe80::1']:
            self.assertEqual(self.route('internal.example', destination_ip=address), 'DIRECT')

    def test_former_foreign_direct_entries_now_use_proxy_abroad(self):
        for host in read_json(ROOT / 'data/routing.json')['former_direct_now_proxy']['domains']:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='US'), 'PROXY')

    def test_must_proxy_services_have_explicit_rules(self):
        # Server-side check 2026-11-29: these must never depend on GEOIP or FINAL.
        hosts = ['www.upenn.edu', 'wrds-www.wharton.upenn.edu', 'api-1a2b3c4d.duosecurity.com',
                 'arxiv.org', 'www.jstor.org', 'www.nature.com', 'www.sciencedirect.com', 'link.springer.com',
                 'www.springerlink.com', 'ieeexplore.ieee.org', 'onlinelibrary.wiley.com',
                 'www.netflix.com', 'api.netflix.net', 'occ-0-1-2.1.nflxso.net', 'assets.nflxext.com',
                 'art-s.nflximg.net', 'nflximg.com', 'ipv4-c001.1.nflxvideo.net',
                 'cursor.com', 'api2.cursor.sh', 'api.cursorapi.com', 'example.claudemcpcontent.com',
                 'api.githubcopilot.com']
        rules = [r for title, rows in sections(ROOT) for r in rows]
        for host in hosts:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='CN'), 'PROXY')
                self.assertTrue(any(r.endswith(',PROXY') and r.startswith('DOMAIN-SUFFIX,')
                                    and within(host, r.split(',')[1]) for r in rules))

    def test_direct_groups_are_not_shadowed_by_earlier_proxy_rules(self):
        titles = [title for title, rows in sections(ROOT)]
        for title, rows in sections(ROOT)[titles.index(LEGACY_TITLE) + 1:]:
            for row in rows:
                kind, value, policy = (row.split(',') + ['', ''])[:3]
                if kind == 'DOMAIN-SUFFIX' and policy == 'DIRECT':
                    with self.subTest(group=title, rule=row):
                        self.assertEqual(self.route('www.' + value, country='US'), 'DIRECT')

    def test_public_profile_boundaries(self):
        check_public_profile(self.text, self.base)
        # No proxy group either: a fallback group did not switch over when the main server was blocked (2026-10-28),
        # so every proxied rule follows the node picked on the home screen.
        for section in ['[MITM]', '[Script]', '[Proxy]', '[Proxy Group]', 'RULE-SET', 'REJECT,']:
            self.assertNotIn(section, self.text)
        bad = [self.text.replace('DST-PORT,22,DIRECT', 'DST-PORT,22,DIRECT\nIP-CIDR,1.1.1.1/32,DIRECT,no-resolve'),
               self.text.replace('[Rule]', '[Proxy Group]\n自动切换 = fallback,节点A,节点B\n\n[Rule]', 1),
               self.text.replace('update-url = ' + self.base, 'update-url = https://example.com'),
               self.text + '\n[MITM]\nhostname = *\n',
               self.text.replace('GEOIP,CN,DIRECT', 'RULE-SET,https://example.com/r.list,DIRECT\nGEOIP,CN,DIRECT'),
               self.text.replace(self.legacy[-1] + '\n', '').replace('FINAL,PROXY', self.legacy[-1] + '\nFINAL,PROXY'),
               # QUIC is refused by block-quic, never by a rule: the 2026-11-02 rule form is not allowed back.
               self.text.replace('[Rule]\n', '[Rule]\nAND,((PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP\n', 1),
               self.text.replace('DST-PORT,22,DIRECT', 'DST-PORT,22,DIRECT\nDOMAIN,ads.example.com,REJECT'),
               # Airport entry mappings stay in a local module on the device (2026-11-27); [Host] maps localhost only.
               self.text.replace('localhost = 127.0.0.1', 'localhost = 127.0.0.1\nnode.example.org = entry.example.net'),
               self.text.replace('localhost = 127.0.0.1', 'localhost = 127.0.0.1\nexample.com = 203.0.113.7')]
        for changed in bad:
            with self.assertRaises(ValueError):
                check_public_profile(changed, self.base)

    def test_quic_refused_by_the_general_option(self):
        # Owner's request 2026-11-02: refuse all UDP 443 on the device (direct and proxied) so apps go straight to TCP;
        # the server drops it anyway. The built-in option does it, so no rule rejects anything.
        general = self.text.split('[General]\n')[1].split('\n\n')[0].splitlines()
        self.assertEqual([line for line in general if line.startswith('block-quic')], ['block-quic = all'])
        self.assertFalse([r for r in self.rules if 'REJECT' in r or r.startswith(('AND,', 'OR,', 'NOT,'))])

    def test_domestic_dns_without_the_carrier_resolver(self):
        # The carrier DNS timed out for proxy servers' names on mobile data (2026-11-02): AliDNS and DNSPod, over DoH
        # since 2026-11-29, queried directly, never through a proxy. DoH servers by IP and a plain AliDNS/DNSPod
        # fallback, so nothing waits on the carrier's DNS (server-side check, 2026-11-29).
        self.assertIn('\ndns-server = https://223.5.5.5/dns-query, https://1.12.12.12/dns-query\n', self.text)
        self.assertIn('\nfallback-dns-server = 223.5.5.5, 119.29.29.29\n', self.text)
        general = self.text.split('[General]\n')[1].split('\n\n')[0]
        self.assertNotIn('#proxy', general)
        self.assertNotIn('system', [v.strip() for l in general.splitlines() if l.startswith(('dns-server', 'fallback-dns'))
                                    for v in l.split('=', 1)[1].split(',')])
        for foreign in ['1.1.1.1', '8.8.8.8', '8.8.4.4', '9.9.9.9', '208.67.222.222',
                        'dns.google', 'cloudflare-dns.com', 'dns.quad9.net']:
            self.assertNotIn(foreign, general)

    def test_ipv6_enabled_and_preferred(self):
        # AAAA answers first where the network has IPv6; networks without it fall back to IPv4 (server logs, 2026-10-28).
        self.assertIn('\nipv6 = true\n', self.text)
        self.assertIn('\nprefer-ipv6 = true\n', self.text)

    def test_phone_ad_module_preserves_known_ai_feature_hosts(self):
        rules = optimize(blocking_inputs()[0], load_policy())[0]
        # The second line onwards were blocked by upstream lists until the server-side check of 2026-11-29.
        for host in ['chatgpt.com', 'api.openai.com', 'claude.ai', 'featuregates.org', 'events.statsigapi.net',
                     'statsig.anthropic.com', 'metrics.anthropic.com', 'bzr.openai.com', 'bzrcdn.openai.com',
                     'o33249.ingest.sentry.io', 'api.claude.com', 'ab.chatgpt.com',
                     'szlong.weixin.qq.com', 'www.upenn.edu', 'api-1a2b3c4d.duosecurity.com',
                     'arxiv.org', 'www.jstor.org', 'www.nature.com', 'www.sciencedirect.com', 'link.springer.com',
                     'www.springerlink.com', 'ieeexplore.ieee.org', 'onlinelibrary.wiley.com']:
            with self.subTest(host=host):
                self.assertFalse(is_blocked(host, rules))

    def test_push_and_realtime_message_services_are_not_blocked(self):
        # Hard rule 5 (no blocking of messages): apps register for notifications through these SDK services, which
        # upstream lists blocked as whole domains until 2026-11-29.
        rules = optimize(blocking_inputs()[0], load_policy())[0]
        for host in ['api.jpush.cn', 'device.jpush.cn', 'sdk.jpush.io', 'sdk.open.phone.igexin.com', 'c-hzgt2.getui.com',
                     'getui.net', 'api.onesignal.com', 'ps.pubnub.com']:
            with self.subTest(host=host):
                self.assertFalse(is_blocked(host, rules))


if __name__ == '__main__':
    unittest.main()
