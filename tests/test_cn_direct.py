"""Mainland domain set (dist/rules/cn-direct.txt): source format, first import, filters, placement, routing, validator."""
import datetime as dt
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from common import ROOT, CN_DIRECT, read_json, json_text, sha256, repo_base, parse_rules, dnsmasq_domains, domain_set, suffixes
import upstream
from build import filter_cn_direct
from profiles import profile, route_for_test
from validate import check_public_profile


def cn_source(root=ROOT):
    return next(s for s in read_json(root/'sources/upstreams.json')['sources'] if s.get('role') == 'cn-direct')


class DnsmasqFormatTests(unittest.TestCase):
    def test_only_names_are_read_and_whole_top_level_domains_are_left_out(self):
        body = (b'server=/Example.com/114.114.114.114\n#server=/off.example.net/114.114.114.114 # Disabled: issue\n\n'
                b'server=/top/114.114.114.114\nserver=/xn--fiqs8s/114.114.114.114\nserver=/b.example.org/223.5.5.5\n')
        self.assertEqual(dnsmasq_domains(body), ({'example.com', 'b.example.org'}, ['top', 'xn--fiqs8s']))
        self.assertEqual(parse_rules(body, 'dnsmasq-server'),
                         {('DOMAIN-SUFFIX', 'example.com'), ('DOMAIN-SUFFIX', 'b.example.org')})

    def test_any_other_line_is_a_format_change(self):
        for body in [b'<html>404</html>', b'address=/example.com/0.0.0.0', b'server=/a.example.com/b.example.com/114.114.114.114',
                     b'example.com', b'server=/a.example.com/', b'# only comments\n', b'server=/top/114.114.114.114\n']:
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_rules(body, 'dnsmasq-server')


class FirstImportTests(unittest.TestCase):
    """A newly added source goes through the normal updater: reviewed licence copy, bounds, then the churn gate."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ['sources', 'vendor', 'licenses', 'data', 'reports']:
            (self.root/d).mkdir()
        self.lic = b'WTFPL test licence'
        (self.root/'licenses/china.txt').write_bytes(self.lic)
        self.names = [f'site{i}.example.com' for i in range(50)]
        self.body = self.release(self.names)
        self.s = {'id': 'china', 'repository': 'example/china', 'ref': 'master', 'path': 'list.conf', 'format': 'dnsmasq-server',
                  'role': 'cn-direct', 'snapshot': 'vendor/china.conf', 'license_path': 'LICENSE', 'license_file': 'licenses/china.txt',
                  'spdx': 'WTFPL', 'min_rules': 40, 'max_rules': 100, 'undated': True}
        self.write('sources/upstreams.json', {'sources': [self.s]})
        self.write('sources/upstreams.lock.json', {'sources': {}})
        self.write('sources/watch.json', {'sources': []})
        self.write('data/policy.json', {'never_block_suffixes': [], 'max_source_age_days': 14, 'max_source_change_ratio': 0.2})
        self.write('data/allowlist.json', {'entries': []})
        self.now = dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, data):
        (self.root/path).write_text(json_text(data))

    @staticmethod
    def release(names):
        return ''.join(f'server=/{n}/114.114.114.114\n' for n in names).encode()

    def update(self, body, accept=None, lic=None):
        fetcher = lambda url: (self.lic if lic is None else lic) if url.endswith('/LICENSE') else body
        return upstream.update(self.root, False, fetcher, self.now, accept=accept)

    def snapshot(self):
        path = self.root/'vendor/china.conf'
        return path.read_bytes() if path.exists() else None

    def test_first_import_waits_for_a_review_of_that_exact_file(self):
        with self.assertRaises(upstream.PartialFailure):
            self.update(self.body)
        self.assertIsNone(self.snapshot())
        self.assertEqual(read_json(self.root/'sources/upstreams.lock.json'), {'sources': {}})
        blocked = read_json(self.root/'.cache/update.json')['blocked'][0]
        self.assertEqual((blocked['initial_import'], blocked['rules'], blocked['sha256'], blocked['source_timestamp']),
                         (True, 50, sha256(self.body), None))
        self.assertIn('首次导入 50 条', (self.root/'.cache/update.md').read_text(encoding='utf-8'))
        with self.assertRaises(ValueError):
            self.update(self.body, {'china': sha256(self.body + b'#')})
        self.assertIsNone(self.snapshot())
        self.assertTrue(self.update(self.body, {'china': sha256(self.body)}))
        self.assertEqual(self.snapshot(), self.body)
        entry = read_json(self.root/'sources/upstreams.lock.json')['sources']['china']
        self.assertEqual((entry['sha256'], entry['license_sha256'], entry['bytes']), (sha256(self.body), sha256(self.lic), len(self.body)))
        self.assertEqual(entry['url'], 'https://raw.githubusercontent.com/example/china/master/list.conf')
        self.assertNotIn('source_timestamp', entry)  # the list carries none
        # The report names the import instead of listing every rule; the committed snapshot is the list.
        self.assertEqual(read_json(self.root/'reports/update.json')['changes'],
                         [{'source': 'china', 'accepted_after_review': True, 'initial_import': True, 'rules': 50}])

    def test_first_import_needs_the_licence_copy_reviewed_into_licenses(self):
        with self.assertRaises(upstream.PartialFailure):
            self.update(self.body, {'china': sha256(self.body)}, lic=b'another licence')
        (self.root/'licenses/china.txt').unlink()
        with self.assertRaises(upstream.PartialFailure):
            self.update(self.body, {'china': sha256(self.body)})
        self.assertIsNone(self.snapshot())

    def test_later_releases_pass_the_same_checks_as_the_other_sources(self):
        self.update(self.body, {'china': sha256(self.body)})
        small = self.release(self.names + ['new.example.com'])  # 2% change, no timestamp needed
        self.assertTrue(self.update(small))
        self.assertEqual(self.snapshot(), small)
        churn = self.release(self.names[:30] + [f'other{i}.example.net' for i in range(15)])  # -21/+15 against 51 rules
        too_few = self.release(self.names[:39])  # below min_rules
        for body in [churn, too_few, b'<html>Error</html>', b'address=/x.example.com/192.0.2.1\n']:
            with self.subTest(body=body[:30]), self.assertRaises(upstream.PartialFailure):
                self.update(body)
            self.assertEqual(self.snapshot(), small)
        self.assertEqual(read_json(self.root/'.cache/update.json')['blocked'], [])  # the last ones failed format checks
        with self.assertRaises(upstream.PartialFailure):
            self.update(churn)
        self.assertEqual(read_json(self.root/'.cache/update.json')['blocked'][0]['change_ratio'], round(36 / 51, 4))

    def test_source_option_leaves_the_other_sources_and_watched_files_alone(self):
        other = dict(self.s, id='other', repository='example/other', snapshot='vendor/other.conf')
        self.write('sources/upstreams.json', {'sources': [self.s, other]})
        self.write('sources/watch.json', {'sources': [{'id': 'pinned', 'url': 'https://raw.githubusercontent.com/a/b/main/s.js', 'sha256': '0' * 64}]})
        fetched = []
        def fetcher(url):
            fetched.append(url)
            return self.lic if url.endswith('/LICENSE') else self.body
        self.assertTrue(upstream.update(self.root, False, fetcher, self.now, accept={'china': sha256(self.body)}, only=['china']))
        self.assertEqual(sorted(read_json(self.root/'sources/upstreams.lock.json')['sources']), ['china'])
        self.assertEqual(fetched and sorted({u.split('/')[4] for u in fetched}), ['china'])
        self.assertEqual(read_json(self.root/'.cache/update.json')['reviews'], [])
        for only, accept in [(['missing'], {}), ([], {}), (['china'], {'other': sha256(self.body)})]:
            with self.subTest(only=only, accept=accept), self.assertRaises(ValueError):
                upstream.update(self.root, False, fetcher, self.now, accept=accept, only=only)


class FilterTests(unittest.TestCase):
    def test_set_keeps_only_names_no_explicit_rule_decides(self):
        names = {'a.cn', 'b.com.cn', 'cn.bing.com', 'bing.com', 'sub.example.org', 'example.org', 'x.example.org', 'daka.net',
                 'shop.google-cn.com', 'jetbrains.com', 'plugins.jetbrains.com', 'acs.org', 'mirror.acs.org', 'qq.com', 'im.qq.com',
                 'kept.com', 'deep.kept.com', 'other.net'}
        entries, counts = filter_cn_direct(names, explicit={'bing.com', 'qq.com', 'cn'}, keywords={'aka', 'google'},
                                           moved=['download.jetbrains.com', 'acs.org'])
        # jetbrains.com would cover download.jetbrains.com, which the owner moved to the proxy; its other subdomain stays.
        self.assertEqual(entries, ['example.org', 'kept.com', 'other.net', 'plugins.jetbrains.com'])
        self.assertEqual(counts, {'under_cn': 2, 'explicit': 7, 'keyword': 2, 'covered_by_parent': 3})


class MainlandDomainSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = repo_base()
        cls.text = profile(ROOT, cls.base)
        cls.line = f'DOMAIN-SET,{cls.base}/{CN_DIRECT},DIRECT'
        cls.rules = [l.strip() for l in cls.text.split('[Rule]')[1].split('[Host]')[0].splitlines()
                     if l.strip() and not l.startswith('#')]
        cls.lines = (ROOT/CN_DIRECT).read_text(encoding='utf-8').splitlines()
        cls.entries = [l[1:] for l in cls.lines if not l.startswith('#')]
        cls.upstream = dnsmasq_domains((ROOT/cn_source()['snapshot']).read_bytes())[0]

    def route(self, host, **kwargs):
        return route_for_test(self.text, host, **kwargs)

    def test_geoip_for_names_needs_the_local_lookup(self):
        # Owner's Mac, 2026-11-29. With DoH given by host name, http://220-181-38-148.sslip.io/ (a mainland address) went
        # to FINAL,PROXY: the local lookup failed. Retest at 10:00 UTC with DoH given by IP: http://223-109-82-212.sslip.io/
        # (a Baidu address) went direct through GEOIP,CN,DIRECT and http://1-0-0-1.sslip.io/ used the proxy.
        self.assertEqual(self.route('223-109-82-212.sslip.io', destination_ip='223.109.82.212', country='CN'), 'DIRECT')
        self.assertEqual(self.route('1-0-0-1.sslip.io', destination_ip='1.0.0.1', country='AU'), 'PROXY')
        self.assertEqual(self.route('220-181-38-148.sslip.io', country='CN'), 'PROXY')  # no address: the lookup failed
        self.assertEqual(self.route('220.181.38.148', country='CN'), 'DIRECT')
        # The domain set does not depend on that lookup at all.
        self.assertEqual(self.route('www.csdn.net', country='CN'), 'DIRECT')

    def test_mainland_sites_without_an_explicit_rule_go_direct_through_the_set(self):
        without = self.text.replace(self.line + '\n', '')
        for host in ['csdn.net', 'cnblogs.com', 'zhipin.com', 'gitee.com', '51cto.com', 'cnki.net']:
            with self.subTest(host=host):
                self.assertIn(host, self.upstream)
                # No explicit rule names them: without the set, and without a local lookup, they fall through to the proxy.
                self.assertEqual(route_for_test(without, 'www.' + host, country='CN'), 'PROXY')
                self.assertEqual(self.route(host, country='US'), 'DIRECT')
                self.assertEqual(self.route('www.' + host, country='US'), 'DIRECT')

    def test_proxied_services_stay_on_the_proxy(self):
        # cn.bing.com and ditu.live.com are in the upstream list; the explicit PROXY rules come first and the build drops them.
        for host in ['chatgpt.com', 'api.openai.com', 'claude.ai', 'api.anthropic.com', 'gemini.google.com', 'www.google.com',
                     'www.youtube.com', 'i.ytimg.com', 'r1.googlevideo.com', 'wrds-www.wharton.upenn.edu', 'www.paypal.com',
                     'paypal.me', 'github.com', 'raw.githubusercontent.com', 'cn.bing.com', 'ditu.live.com', 'copilot.microsoft.com']:
            with self.subTest(host=host):
                self.assertEqual(self.route(host, country='CN'), 'PROXY')

    def test_set_never_reaches_a_proxied_domain(self):
        fields = [r.split(',') for r in self.rules]
        proxied = {f[1] for f in fields if f[0] in {'DOMAIN', 'DOMAIN-SUFFIX'} and f[2] == 'PROXY'}
        keywords = [f[1] for f in fields if f[0] == 'DOMAIN-KEYWORD' and f[2] == 'PROXY']
        moved = read_json(ROOT/'data/routing.json')['former_direct_now_proxy']['domains']
        covering_moved = {s for m in moved for s in suffixes(m)}
        offenders = [n for n in self.entries if set(suffixes(n)) & (proxied | set(moved)) or n in covering_moved
                     or any(k in n for k in keywords)]
        self.assertEqual(offenders, [])

    def test_set_file_is_sorted_filtered_and_well_formed(self):
        self.assertEqual([l for l in self.lines if l.startswith('#')], self.lines[:2])  # short header only
        self.assertEqual(self.entries, sorted(set(self.entries)))
        exact, covering = domain_set(ROOT/CN_DIRECT)  # every entry is a valid domain with a leading dot
        self.assertEqual((len(exact), len(covering)), (0, len(self.entries)))
        explicit = {f[1] for f in (r.split(',') for r in self.rules) if f[0] in {'DOMAIN', 'DOMAIN-SUFFIX'}}
        entries = set(self.entries)
        self.assertEqual([n for n in self.entries if n.endswith('.cn') or set(suffixes(n)) & explicit], [])
        self.assertEqual([n for n in self.entries if any(s in entries for s in suffixes(n)[1:])], [])
        self.assertLessEqual(entries, self.upstream)
        self.assertEqual(read_json(ROOT/'reports/build.json')['cn_direct']['entries'], len(self.entries))

    def test_set_follows_every_proxy_rule_and_precedes_the_ip_rules(self):
        position = self.rules.index(self.line)
        self.assertEqual(self.rules.count(self.line), 1)
        self.assertLess(max(i for i, r in enumerate(self.rules) if r.split(',')[2:3] == ['PROXY']), position)
        groups = read_json(ROOT/'data/routing.json')['groups']
        direct = [f'DOMAIN-SUFFIX,{h},DIRECT' for g in groups if g['policy'] == 'DIRECT' for h in g['domains']]
        self.assertLess(max(self.rules.index(r) for r in direct if r in self.rules), position)
        for later in ['IP-ASN,', 'DOMAIN-SUFFIX,cn,DIRECT', 'IP-CIDR,192.168.0.0/16,', 'GEOIP,CN,DIRECT', 'FINAL,PROXY']:
            with self.subTest(rule=later):
                self.assertGreater(next(i for i, r in enumerate(self.rules) if r.startswith(later)), position)

    def test_validator_allows_only_this_repository_set_behind_every_proxy_rule(self):
        check_public_profile(self.text, self.base)
        # Not required: deleting the section is the emergency way out (docs/MAINTENANCE.md).
        check_public_profile(self.text.replace(self.line + '\n', ''), self.base)
        line, base = self.line, self.base
        foreign = 'must be self-contained'
        order = 'must come once, after every PROXY rule'
        reach = 'would send a proxied domain DIRECT'
        bad = {
            'foreign URL': (self.text.replace(line, 'DOMAIN-SET,https://example.com/cn-direct.txt,DIRECT'), foreign),
            'another file of this repository': (self.text.replace(line, f'DOMAIN-SET,{base}/dist/rules/base.list,DIRECT'), foreign),
            'PROXY policy': (self.text.replace(line, line.replace(',DIRECT', ',PROXY')), foreign),
            'extra option': (self.text.replace(line, line + ',no-resolve'), foreign),
            'RULE-SET': (self.text.replace(line, f'RULE-SET,{base}/{CN_DIRECT},DIRECT'), foreign),
            'before the PROXY rules': (self.text.replace(line + '\n', '').replace('DST-PORT,22,DIRECT', 'DST-PORT,22,DIRECT\n' + line), order),
            'PROXY rule after it': (self.text.replace(line, line + '\nDOMAIN-SUFFIX,example.org,PROXY'), order),
            'twice': (self.text.replace(line, line + '\n' + line), order),
            'entry under a proxied domain': (self.text.replace('DST-PORT,22,DIRECT', 'DST-PORT,22,DIRECT\nDOMAIN-SUFFIX,csdn.net,PROXY'), reach),
            'entry caught by a PROXY keyword': (self.text.replace('DST-PORT,22,DIRECT', 'DST-PORT,22,DIRECT\nDOMAIN-KEYWORD,cnblogs,PROXY'), reach),
        }
        for name, (changed, message) in bad.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, message):
                check_public_profile(changed, base)


class DailyUpdateTests(unittest.TestCase):
    def test_daily_workflow_refreshes_the_mainland_list_like_the_other_sources(self):
        source = cn_source()
        lock = read_json(ROOT/'sources/upstreams.lock.json')['sources'][source['id']]
        self.assertEqual(sha256((ROOT/source['snapshot']).read_bytes()), lock['sha256'])
        self.assertEqual(sha256((ROOT/source['license_file']).read_bytes()), lock['license_sha256'])
        self.assertTrue(source['snapshot'].startswith('vendor/'))
        workflow = (ROOT/'.github/workflows/update.yml').read_text(encoding='utf-8')
        # The plain updater call fetches every configured source; the snapshot, the lock and dist/ are committed.
        self.assertIn('python3 tools/upstream.py || upstream_rc=$?', workflow)
        self.assertIn('git add vendor sources/upstreams.lock.json dist reports', workflow)
        self.assertNotIn('--source', workflow)


if __name__ == '__main__':
    unittest.main()
