"""Open the precise prior item through a pair of prepared, registered services."""
import json
import subprocess
import sys

from test_review_browser import ReviewBrowserFixture
from test_workflow_overview_entry import free_port
from test_workflow_review_cycles import make_round, register, cycle


class ReviewCycleBrowser(ReviewBrowserFixture):
    def test_prior_item_and_current_draft_remain_separate(self):
        root = self.root.resolve()
        first = make_round(root, 1, {'subject': 'readability', 'type': 'initial'}, port=free_port())
        script = first / 'review_entry.py'

        def launch(entry):
            return json.loads(subprocess.check_output(
                [sys.executable, '-B', str(script), 'open', '--entry', str(entry), '--no-browser']))['url']

        launch(first)
        second = make_round(root, 2, cycle(feedback='Move the <marker>.'), port=free_port(), language='zh-CN')
        register(root, [first, second])
        page = self.page
        page.set_default_timeout(9000)
        page.goto(launch(second) + '#item=Q%2F2')
        origin = page.locator('.question-view [data-act=previous]')
        origin.wait_for()
        trail = page.locator('.question-view .cycle-context')
        self.assertIn('返修复审', trail.inner_text())
        self.assertIn('Move the <marker>.', trail.inner_text())
        self.assertIn('Adjusted the outline.', trail.inner_text())
        self.assertIn('Can you find it now?', trail.inner_text())
        self.assertEqual(trail.locator('marker').count(), 0)
        page.locator('[data-act=note]').fill('Only in round two')
        with page.expect_popup() as result:
            origin.click()
        prior = result.value
        prior.locator('.question-view').wait_for(timeout=9000)
        self.assertIn('#item=Q%2F2', prior.url)
        self.assertIn('Marker 1', prior.locator('.question-view').inner_text())
        self.assertEqual(prior.locator('[data-act=note]').input_value(), '')
        self.assertEqual(page.locator('[data-act=note]').input_value(), 'Only in round two')
        page.set_viewport_size({'width': 375, 'height': 760})
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 375)
        page.evaluate("location.hash='item=Q1'")
        page.wait_for_function("() => document.querySelector('.question-view h2').textContent === 'Another issue'")
        self.assertFalse(page.locator('.cycle-context').is_visible())
        self.assertFalse(list(root.rglob('feedback.json')))
