"""The review presentation never owns a second selection or a second draft."""
import hashlib
import json

from test_review_browser import ReviewBrowserFixture, png


class ReviewViews(ReviewBrowserFixture):
    def prepare_views(self):
        (self.root / 'other.png').write_bytes(png((15, 30, 210, 255)))
        self.manifest({'kind': 'image', 'url': 'image.png'})
        path = self.root / 'review-manifest.json'
        data = json.loads(path.read_bytes())
        data['items'][0]['candidates'].append({'id':'before', 'label':'Old',
            'reviewPolicy':'reference', 'media':{'kind':'image', 'url':'other.png'},
            'sha256':hashlib.sha256((self.root/'other.png').read_bytes()).hexdigest()})
        data['items'][0]['meta'] = {'note':'Check the edge on dark backgrounds.'}
        data['items'].append({'id':'next','title':'Harbour','candidates':[
            {'id':'v2','media':{'kind':'image','url':'other.png'}}]})
        path.write_text(json.dumps(data), encoding='utf8')
        self.project='a'*64
        def prepared(route):
            route.fulfill(path=path, content_type='application/json', headers={
                'X-Gamecaden-View':'simple','X-Gamecaden-Project':self.project})
        self.page.route('**/review-manifest.json', prepared)
        self.page.set_default_timeout(6000)
        self.opened()

    def test_new_entry_avoids_hidden_work_and_keeps_filter_selection_and_draft(self):
        from playwright.sync_api import expect
        seen=[]
        self.page.on('request',lambda request:seen.append(request.url))
        self.prepare_views()
        page=self.page
        full=page.locator('[data-level=full]')
        quick=page.locator('[data-level=simple]')
        note=page.locator('[data-act=note]')
        expect(quick).to_have_attribute('aria-pressed','true')
        expect(page.locator('.queue')).to_be_hidden()
        expect(page.locator('.versions')).to_be_hidden()
        expect(page.locator('.view-brief')).to_contain_text('Check the edge')
        self.assertFalse(any('other.png' in u for u in seen))
        note.fill('One view, one opinion')
        page.locator('[data-decision=accept]').click()
        original=page.url
        full.click()
        expect(note).to_have_value('One view, one opinion')
        expect(page.locator('.queue')).to_be_visible()
        page.locator('[data-act=search]').fill('Sample')
        quick.click()
        expect(page.locator('[data-quick=next]')).to_be_disabled()
        expect(page.locator('.quick-position')).to_have_text('Filtered · 1 / 1')
        self.assertEqual(page.url,original)
        expect(page.locator('[data-decision=accept]')).to_have_attribute('aria-pressed','true')
        full.click()
        expect(page.locator('[data-act=search]')).to_have_value('Sample')
        page.locator('[data-act=search]').fill('')
        quick.click()
        page.locator('[data-quick=next]').click()
        self.assertIn('item=next',page.url)
        page.locator('[data-quick=previous]').click()
        expect(note).to_have_value('One view, one opinion')
        self.assertEqual(self.feedback()['note'],'One view, one opinion')
        full.click()
        page.reload()
        expect(full).to_have_attribute('aria-pressed','true')
        self.project='b'*64
        page.reload()
        expect(quick).to_have_attribute('aria-pressed','true')

    def test_temporary_reference_never_changes_the_answer_target(self):
        from playwright.sync_api import expect
        self.prepare_views()
        page=self.page
        original=page.url
        note=page.locator('[data-act=note]')
        note.fill('Keep this on the active version')
        hold=page.locator('[data-quick=hold]')
        hold.hover()
        page.mouse.down()
        expect(page.locator('.reference-preview canvas')).to_be_visible()
        pixels = """canvas => {
            const ctx=canvas.getContext('2d');
            const pixel=(x,y)=>Array.from(ctx.getImageData(x,y,1,1).data);
            return [canvas.width,canvas.height,pixel(0,0),pixel(canvas.width/2,canvas.height/2)];
        }"""
        active=page.locator('.stage-canvas').evaluate(pixels)
        other=page.locator('.reference-preview canvas').evaluate(pixels)
        self.assertEqual(active[:3],other[:3])
        self.assertEqual(active[-1],[30,120,200,255])
        self.assertEqual(other[-1],[15,30,210,255])
        page.keyboard.press('a')
        page.mouse.up()
        expect(page.locator('.reference-preview')).to_be_hidden()
        expect(page.locator('[data-decision][aria-pressed=true]')).to_have_count(0)
        self.assertEqual(original,page.url)
        hold.focus()
        page.keyboard.down('Space')
        expect(page.locator('.reference-preview canvas')).to_be_visible()
        page.keyboard.press('Escape')
        page.keyboard.up('Space')
        expect(page.locator('.reference-preview')).to_be_hidden()
        page.locator('[data-quick=versions]').select_option('1')
        expect(page.locator('[data-section=decision]')).to_have_count(0)
        for view in ('full','simple'):
            page.locator(f'[data-level={view}]').click()
            self.assertIn('candidate=before',page.url)
            expect(page.locator('[data-section=decision]')).to_have_count(0)
        page.locator('[data-quick=versions]').select_option('0')
        expect(note).to_have_value('Keep this on the active version')
        self.assertEqual(self.feedback()['candidateId'],'v1')

    def test_late_reference_is_never_painted_after_release(self):
        from playwright.sync_api import expect
        self.prepare_views()
        page=self.page
        pending=[]
        page.route('**/other.png', lambda route:pending.append(route), times=1)
        hold=page.locator('[data-quick=hold]')
        hold.focus()
        with page.expect_request('**/other.png'):
            page.keyboard.down('Space')
        expect(hold).to_have_attribute('aria-pressed','true')
        page.keyboard.up('Space')
        with page.expect_response('**/other.png'):
            pending[0].continue_()
        page.evaluate("""async()=>{
            const {loadImage}=await import('./media.mjs');
            await loadImage(new URL('other.png',location.href).href);
        }""")
        expect(page.locator('.reference-preview canvas')).to_have_count(0)
        expect(hold).to_have_attribute('aria-pressed','false')
        expect(page.locator('[data-decision=accept]')).to_be_enabled()

    def test_full_comparison_is_suspended_and_restored_for_the_same_version(self):
        from playwright.sync_api import expect
        self.prepare_views()
        page=self.page
        page.locator('[data-level=full]').click()
        page.locator('[data-compare=side]').click()
        labels=page.locator('.comparison-labels')
        expect(labels).to_be_visible()
        page.locator('[data-level=simple]').click()
        page.keyboard.press('c')
        expect(labels).to_be_hidden()
        page.locator('[data-level=full]').click()
        expect(labels).to_be_visible()
        expect(page.locator('[data-compare=side]')).to_have_attribute('aria-pressed','true')

    def test_simple_single_bad_image_preserves_a_visible_recheck(self):
        from playwright.sync_api import expect
        self.manifest({'kind':'image','url':'image.png','sha256':'f'*64})
        page=self.page
        page.set_default_timeout(6000)
        page.goto(self.origin)
        page.locator('[data-level=simple]').click()
        checks=page.locator('[data-quick=checks]')
        checks.click()
        expect(page.locator('[data-section=checks] [data-act=rerun]')).to_be_visible()
        expect(page.locator('[data-decision=accept]')).to_be_disabled()

    def test_frame_strip_stays_usable_on_a_phone_and_keeps_its_selected_frame(self):
        from playwright.sync_api import expect
        self.manifest({'kind':'sprite','url':'image.png','frameWidth':1,'frameHeight':1,'frameCount':64,'fps':4})
        page=self.page
        self.opened()
        page.locator('[data-level=simple]').click()
        page.locator('[data-frame="58"]').click()
        page.set_viewport_size({'width':360,'height':780})
        page.wait_for_function("""() => {
            const strip=document.querySelector('.frames').getBoundingClientRect();
            const frame=document.querySelector('.frames button.on').getBoundingClientRect();
            return strip.width>300 && strip.width<=innerWidth && frame.left>=strip.left && frame.right<=strip.right;
        }""", timeout=5000)
        expect(page.locator('.frames button.on')).to_have_text('59')
        page.locator('[data-time=next]').click()
        expect(page.locator('.frames button.on')).to_have_text('60')
        expect(page.locator('[data-bg=graphite]')).to_have_attribute('aria-pressed','true')
        page.locator('[data-bg=neutral]').click()
        page.locator('[data-level=full]').click()
        expect(page.locator('[data-bg=neutral]')).to_have_attribute('aria-pressed','true')
        expect(page.locator('.frames button.on')).to_have_text('60')

    def test_large_simple_review_only_fetches_the_chosen_media_and_reveals_its_version(self):
        from playwright.sync_api import expect
        page=self.page
        page.set_default_timeout(10000)
        manifest={'schema':'gamecaden.review-manifest.v1','review':{'id':'large','language':'en'},
                  'items':[{'id':f'row-{i}','title':f'Asset {i}',
                            'candidates':[{'id':'v','media':{'kind':'image','url':f'item-{i}.png'}}]}
                           for i in range(1200)]}
        row=manifest['items'][-1]
        row['reviewRequest']={'kind':'recheck'}
        row['candidates']=[{'id':f'v{i}','media':{'kind':'image','url':f'revision-{i}.png'}} for i in range(500)]
        page.route('**/review-manifest.json',lambda route:route.fulfill(json=manifest,headers={
            'X-Gamecaden-View':'simple','X-Gamecaden-Project':'e'*64}))
        seen=set()
        def respond(route):
            seen.add(route.request.url.rsplit('/',1)[1])
            route.fulfill(body=self.image,content_type='image/png')
        page.route('**/*.png',respond)
        self.opened()
        self.assertIn('item=row-1199',page.url)
        expect(page.locator('.view-brief')).to_contain_text('Recheck')
        expect(page.locator('.progress .count')).to_have_text('0/1')
        self.assertEqual(seen,{'revision-0.png'})
        page.locator('[data-quick=versions]').select_option('499')
        expect(page.locator('[data-decision=accept]')).to_be_enabled()
        self.assertEqual(seen,{'revision-0.png','revision-499.png'})
        page.locator('[data-level=full]').click()
        expect(page.locator('.version.on')).to_have_attribute('data-candidate','499')
        expect(page.locator('.version.on')).to_be_in_viewport()
        self.assertLess(page.locator('.row').count(),30)
        page.locator('[data-level=simple]').click()
        page.locator('[data-quick=versions]').select_option('250')
        page.locator('[data-level=full]').click()
        expect(page.locator('.version.on')).to_have_attribute('data-candidate','250')
        expect(page.locator('.version.on')).to_be_in_viewport()
        self.assertLess(len(seen),120)

    def test_compact_review_is_navigable_on_a_narrow_screen_without_storage(self):
        from playwright.sync_api import expect
        self.page.set_viewport_size({'width':360,'height':740})
        self.prepare_views()
        page=self.page
        page.evaluate("() => {Storage.prototype.setItem=()=>{throw Error('no storage')};}")
        page.locator('[data-level=full]').click()
        expect(page.locator('.view-storage')).to_contain_text('this tab')
        page.locator('[data-level=simple]').click()
        page.locator('[data-quick=next]').click()
        expect(page.locator('[data-quick=items]')).to_have_value('1')
        expect(page.locator('[data-act=note]')).to_be_visible()
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
