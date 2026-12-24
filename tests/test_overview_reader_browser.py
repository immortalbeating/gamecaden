"""Optional Chromium checks for the isolated, read-only Markdown component."""
from functools import partial
import http.server
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / 'plugins/gamecaden/panels/overview'


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript'}
    def log_message(self, *args):
        pass


@unittest.skipUnless(importlib.util.find_spec('playwright'), 'Optional Playwright environment required')
class ReaderBrowser(unittest.TestCase):
    def test_reading_and_safe_links_at_wide_and_narrow_sizes(self):
        from playwright.sync_api import Error, sync_playwright
        source = '''# 设计资料

说明 <script>window.pwned=1</script> 和 <img src="https://example.invalid/leak">。

## 路线

[打开任务](./task.md#next) [未授权](./task.md#other) [外部](https://example.invalid/)
![图片](https://example.invalid/img.png)

- 第一项
- 第二项

| 名称 | 状态 |
| --- | --- |
| 渡口 | 待审 |

```html
<script>window.pwned=2</script>
```

## 路线

结束。
'''
        with tempfile.TemporaryDirectory(prefix='reader-browser-') as directory:
            temp = Path(directory)
            shutil.copy(PANEL / 'reader.mjs', temp)
            shutil.copy(PANEL / 'reader.css', temp)
            (temp / 'index.html').write_text('''<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="reader.css">
<style>:root{--line:#555;--muted:#aaa;--text:#eee;--panel:#222;--blue:#8bf}body{margin:0;padding:16px;background:#111;color:#eee;font:16px system-ui}</style>
<div id="reader"></div><script type="module">import {renderReader} from './reader.mjs'; window.renderReader=renderReader; window.ready=true;</script>''', encoding='utf8')
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=directory))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.server_close)
            self.addCleanup(thread.join, 3)
            self.addCleanup(server.shutdown)
            with sync_playwright() as playwright:
                try:
                    browser = playwright.chromium.launch(headless=True)
                except Error as exc:
                    self.skipTest('Optional Chromium unavailable: ' + str(exc))
                for width in (1280, 360):
                    with self.subTest(width=width):
                        page = browser.new_page(viewport={'width': width, 'height': 720})
                        requests, errors = [], []
                        page.on('request', lambda request: requests.append(request.url))
                        page.on('pageerror', lambda error: errors.append(str(error)))
                        page.goto(f'http://127.0.0.1:{server.server_port}/')
                        page.wait_for_function('window.ready')
                        page.evaluate('''source => {
                          window.original = source; window.opened = [];
                          const scroll = Element.prototype.scrollIntoView;
                          Element.prototype.scrollIntoView = function(options) { window.initialTarget = this; return scroll.call(this, options); };
                          window.renderReader(document.querySelector('#reader'), {
                            text: source, lang:'zh-CN', fragment:'#路线-1',
                            links:[{id:'task',label:'Task',href:'./task.md#next'}],
                            onOpen: link => window.opened.push(link)
                          });
                          Element.prototype.scrollIntoView = scroll;
                        }''', source)
                        self.assertEqual(page.locator('.reader-toc button').all_text_contents(), ['设计资料', '路线', '路线'])
                        self.assertEqual(page.locator('.reader-body h2').nth(1).inner_text(), '路线')
                        self.assertTrue(page.locator('.reader-body h2').nth(1).evaluate('e => window.initialTarget === e'))
                        page.locator('.reader-toc button').nth(1).click()
                        self.assertTrue(page.locator('.reader-body h2').first.evaluate('e => document.activeElement === e'))
                        page.locator('.reader-link').click()
                        self.assertEqual(page.evaluate('window.opened'), [{'id': 'task', 'label': 'Task', 'href': './task.md#next'}])
                        self.assertEqual(page.locator('.reader-link').count(), 1)
                        self.assertIn('未授权 (./task.md#other)', page.locator('.reader-body').inner_text())
                        self.assertIn('外部 (https://example.invalid/)', page.locator('.reader-body').inner_text())
                        self.assertIn('<script>window.pwned=1</script>', page.locator('.reader-body').inner_text())
                        self.assertEqual(page.locator('.reader-body script, .reader-body img, .reader-body a').count(), 0)
                        self.assertIsNone(page.evaluate('window.pwned'))
                        self.assertEqual(page.locator('.reader-body table td').all_text_contents(), ['渡口', '待审'])
                        self.assertEqual(page.locator('.reader-body pre code').inner_text(), '<script>window.pwned=2</script>')
                        self.assertEqual(page.evaluate('window.original'), source)
                        self.assertFalse(any('example.invalid' in url for url in requests))
                        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                        self.assertEqual(errors, [])
                        screenshot = os.environ.get('GAMECADEN_READER_SCREENSHOTS')
                        if screenshot:
                            page.screenshot(path=str(Path(screenshot) / f'reader-{width}.png'), full_page=True)
                        page.evaluate("window.renderReader(document.querySelector('#reader'), {text:'',lang:'zh'})")
                        self.assertIn('没有可显示的内容', page.locator('.reader-empty').inner_text())
                        self.assertTrue(page.locator('.reader-toc').is_hidden())
                        page.close()
                browser.close()
