import base64
import hashlib
import json
from test_review_browser import ReviewBrowserFixture


class ReviewMaterialsBrowser(ReviewBrowserFixture):
    def test_reading_security_switch_comparison_and_failure(self):
        embedded = base64.b64encode(self.image).decode()
        content = ('<!doctype html><h1>中文材料</h1><table><tr><th>标题</th><th>值</th></tr>'
                   '<tr><td>苹果</td><td>42</td></tr></table><figure><img src="data:image/png;base64,' + embedded + '">'
                   '<figcaption>示例</figcaption></figure><script>window.evil=1</script>'
                   '<img src="/api/leak"><iframe src="/api/leak"></iframe>'
                   '<style>@import url(/api/leak)</style><svg onload="window.evil=2"></svg>'
                   '<form action="/api/leak"><input autofocus onfocus="window.evil=3"></form>'
                   '<meta http-equiv="refresh" content="0;url=/api/leak"><a href="/api/leak">Unsafe link text</a>')
        (self.root / 'material.html').write_text(content, encoding='utf-8')
        (self.root / 'other.md').write_text('# 另一份\n\n| 列 | 值 |\n| --- | --- |\n| 一 | 二 |\n' + '\n'.join('正文 %d' % i for i in range(500)), encoding='utf-8')
        refs = [{'label': 'HTML original', 'url': 'material.html', 'sha256': hashlib.sha256(content.encode()).hexdigest()},
                {'label': 'Markdown original', 'url': 'other.md'},
                {'label': 'Bad hash', 'url': 'other.md', 'sha256': '0' * 64},
                {'label': 'External', 'url': 'https://example.invalid/external.html'},
                {'label': 'API', 'url': '/api/leak.html'}]
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'materials', 'round': 1, 'language': 'zh-CN'}, 'items': [
            {'id': 'q', 'title': '问题', 'refs': refs, 'reviewRequest': {'kind': 'decision', 'blocks': '下一步'}, 'question': {'position': '建议', 'options': [], 'impact': '影响'}}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
        requests = []
        self.page.on('request', lambda req: requests.append(req.url))
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('.qm-document table').wait_for()
        self.assertIn('苹果', self.page.locator('.qm-output').inner_text())
        self.assertEqual(self.page.locator('.qm-document img').count(), 1)
        self.assertEqual(self.page.locator('.qm-document a, .qm-document script, .qm-document iframe, .qm-document svg, .qm-document form').count(), 0)
        self.assertIsNone(self.page.evaluate('window.evil'))
        self.assertEqual(self.page.locator('.qm-pane > select option').count(), 3)
        self.assertEqual(self.page.locator('.question-view a').count(), 5)
        self.page.get_by_role('button', name='并排对照').click()
        self.page.locator('.qm-pane').nth(1).locator('table').wait_for()
        self.assertIn('正文 499', self.page.locator('.qm-pane').nth(1).inner_text())
        self.page.locator('.qm-pane').nth(1).locator(':scope > select').select_option('2')
        self.page.locator('.qm-pane').nth(1).get_by_text('无法显示此材料，请打开原始链接查看。').wait_for()
        self.page.locator('.qm-pane').first.locator(':scope > select').select_option('1')
        self.page.locator('.qm-pane').first.get_by_text('正文 499').wait_for()
        self.page.set_viewport_size({'width': 375, 'height': 800})
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 375)
        self.assertFalse(any('/api/leak' in url or 'example.invalid' in url for url in requests))
        self.assertIsNone(self.page.evaluate('window.evil'))

    def test_loading_is_scoped_bounded_and_rejects_redirects(self):
        (self.root / 'ten.html').write_text('<h1>材料</h1>' + ''.join('<figure><img src="data:image/png;base64,%s"><figcaption>图片 %d</figcaption></figure>' % (base64.b64encode(self.image).decode(), i) for i in range(10)) + '<p>' + '中' * 250000 + '</p>', encoding='utf-8')
        (self.root / 'oversize.txt').write_bytes(b'x' * (4 * 1024 * 1024 + 1))
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'scope', 'round': 1, 'language': 'en'}, 'items': [
            {'id': 'q', 'title': 'First', 'refs': [{'url': 'ten.html'}, {'url': 'redirect.html'}, {'url': 'oversize.txt'}, {'url': 'image.png'}], 'question': {'position': 'Position', 'options': [], 'impact': ''}},
            {'id': 'other', 'title': 'Second', 'refs': [{'url': 'other.txt'}], 'question': {'position': '', 'options': [], 'impact': ''}}]}
        (self.root / 'other.txt').write_text('Second question', encoding='utf-8')
        (self.root / 'review-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        requests = []
        self.page.on('request', lambda req: requests.append(req.url))
        self.page.route('**/redirect.html', lambda route: route.fulfill(status=302, headers={'Location': '/api/secret'}))
        self.page.route('**/oversize.txt', lambda route: route.fulfill(status=200, headers={'Content-Length': str(4 * 1024 * 1024 + 1)}, body=b'x'))
        self.page.goto(self.origin + '/#item=q')
        self.page.locator('.qm-document img').nth(9).wait_for()
        self.assertEqual(self.page.locator('.qm-document img').count(), 10)
        self.assertFalse(any(url.endswith('/other.txt') or url.endswith('/image.png') for url in requests))
        select = self.page.locator('.qm-pane select').first
        select.select_option('1')
        self.page.get_by_text('Unable to display this material. Open the original link to inspect it.').wait_for()
        self.assertFalse(any('/api/secret' in url for url in requests))
        select.select_option('2')
        self.page.get_by_text('Unable to display this material. Open the original link to inspect it.').wait_for()
        select.select_option('3')
        self.page.locator('.qm-output > img').wait_for()
        blob = self.page.locator('.qm-output > img').get_attribute('src')
        select.select_option('0')
        self.page.locator('.qm-document img').nth(9).wait_for()
        self.assertFalse(self.page.evaluate('(url) => fetch(url).then(() => true, () => false)', blob))
        self.page.locator('[data-index="1"]').click()
        self.page.get_by_text('Second question', exact=True).wait_for()
        self.assertTrue(any(url.endswith('/other.txt') for url in requests))

    def test_embedded_formats_limits_anchor_and_zoom(self):
        images = self.page.evaluate('''() => {
          const c = document.createElement('canvas'); c.width=8; c.height=8;
          c.getContext('2d').fillRect(0,0,8,8);
          return [c.toDataURL('image/png'),c.toDataURL('image/jpeg'),c.toDataURL('image/webp')];
        }''')
        single_gif = base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
        animated_gif = single_gif[:19] + single_gif[19:-1] * 2 + single_gif[-1:]
        gif = 'data:image/gif;base64,' + base64.b64encode(animated_gif).decode()
        body = '<h1 id="target">Heading</h1>' + ''.join('<figure><img src="%s"></figure>' % img for img in [*images, gif])
        body += '<img src="data:image/jpeg;base64,' + base64.b64encode(self.image).decode() + '"><svg><circle/></svg><img src="remote.png">'
        (self.root / 'formats.html').write_text(body, encoding='utf-8')
        (self.root / 'deep.html').write_text('<div>' * 100 + 'unsafe depth' + '</div>' * 100, encoding='utf-8')
        (self.root / 'long.md').write_text('line\n' * 12001, encoding='utf-8')
        manifest = {'schema': 'gamecaden.review-manifest.v1', 'review': {'id': 'formats', 'round': 1, 'language': 'en'}, 'items': [
            {'id': 'q', 'title': 'Formats', 'refs': [{'url': 'formats.html#target'}, {'url': 'deep.html'}, {'url': 'long.md'}],
             'question': {'position': 'Position', 'options': [], 'impact': ''}}]}
        (self.root / 'review-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.page.goto(self.origin + '/#item=q')
        images_view = self.page.locator('.qm-document img')
        images_view.nth(3).wait_for()
        self.assertEqual(images_view.count(), 4)
        rendered_gif = self.page.evaluate("async () => Array.from(new Uint8Array(await (await fetch(document.querySelectorAll('.qm-document img')[3].src)).arrayBuffer()))")
        self.assertEqual(bytes(rendered_gif), animated_gif)
        self.page.wait_for_function("Array.from(document.querySelectorAll('.qm-document img')).every(i => i.complete && i.naturalWidth > 0)")
        self.assertIn('Some images or graphics were omitted', self.page.locator('.qm-output').inner_text())
        self.page.locator('[data-anchor="target"]').wait_for()
        self.assertNotIn('Showing the full document', self.page.locator('.qm-output').inner_text())
        self.assertTrue(self.page.locator('.qm-links a').first.get_attribute('href').endswith('#target'))
        original_width = images_view.first.bounding_box()['width']
        self.page.get_by_role('button', name='A+').click()
        self.assertGreater(images_view.first.bounding_box()['width'], original_width)
        select = self.page.locator('.qm-pane select').first
        select.select_option('1')
        self.page.get_by_text('This document exceeds the 2 MiB or complexity limit').wait_for()
        self.page.get_by_role('button', name='Compare side by side').click()
        self.page.locator('.qm-pane').nth(1).locator('h1').wait_for()
        self.assertEqual(self.page.locator('.qm-pane').nth(1).locator(':scope > select').input_value(), '0')
        select.select_option('2')
        self.page.locator('.qm-pane').first.get_by_text('This document exceeds the 2 MiB or complexity limit').wait_for()
