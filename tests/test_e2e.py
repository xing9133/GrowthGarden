import json
import os
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
KEY = 'growthGarden-v1-local'

class GrowthGardenE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/'
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.server.shutdown(); cls.server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(accept_downloads=True)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on('pageerror', lambda err: self.errors.append(str(err)))
        self.page.on('dialog', lambda dialog: dialog.accept())
        self.page.goto((ROOT / 'index.html').as_uri() if os.getenv('TEST_FILE_MODE') == '1' else self.url)

    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors, [])

    def start(self, module, kind=None, steps=None):
        self.page.locator('.module').filter(has_text=module).click()
        if kind: self.page.locator('#kind').select_option(kind)
        if steps: self.page.locator('#steps').select_option(steps)
        self.page.locator('#count').select_option('3')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.wait_for_function('photoScoringReady()')

    def records(self):
        return self.page.evaluate(f"JSON.parse(localStorage.getItem('{KEY}')).records")

    def answer(self):
        return self.page.evaluate('byId[qNow().correct].name')

    def test_v331_real_photos_and_comic_gallery(self):
        self.page.get_by_role('button', name='开始真实照片训练').click()
        expect(self.page.locator('.opt')).to_have_count(3)
        expect(self.page.locator('.opt img[data-starter-photo]')).to_have_count(3)
        self.page.wait_for_function('photoScoringReady()')
        self.assertTrue(self.page.evaluate("qNow().opts.every(hasTrainingPhoto)"))
        self.page.locator('[data-nav=comiclibrary]').click()
        expect(self.page.locator('.comic-cover')).to_have_count(50)
        self.page.locator('.comic-cover').first.click()
        expect(self.page.locator('.book-page img')).to_be_visible()
        self.page.get_by_role('button', name='下一页').click()
        expect(self.page.locator('.book-page img')).to_be_visible()
        self.page.get_by_role('button', name='返回漫画库').click()
        expect(self.page.locator('.comic-cover')).to_have_count(50)
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#childVoice')).to_be_visible()
        expect(self.page.get_by_role('button', name='试听鼓励语音')).to_be_visible()

    def test_home_and_mobile(self):
        expect(self.page.locator('.module')).to_have_count(6)
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.start('看图认物')
        expect(self.page.locator('.opt')).to_have_count(3)
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))

    def test_recognition_and_persistence(self):
        self.start('看图认物')
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        expect(self.page.get_by_text('太棒了，你自己完成了！', exact=False)).to_be_visible()
        self.assertEqual(self.records()[-1]['status'], 'independent')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('.stat b').first).to_have_text('1')

    def test_wrong_then_correct_and_review(self):
        self.page.locator('.module').filter(has_text='听懂问题').click()
        self.page.locator('#skill').select_option('基础分类')
        self.page.get_by_role('button', name='开始游戏').click()
        answer = self.answer()
        wrong = next(b for b in self.page.locator('.opt').all() if b.get_attribute('aria-label') != answer)
        wrong.click()
        self.page.get_by_role('button', name=answer, exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'prompted')
        self.page.locator('[data-nav=review]').click()
        expect(self.page.get_by_role('heading', name='今天有 1 个可复习内容')).to_be_visible()
        self.page.get_by_role('button', name='开始短时复习').click()
        expect(self.page.locator('.question h1')).to_be_visible()

    def test_manual_expression(self):
        self.page.locator('.module').filter(has_text='看图说话').click()
        self.page.locator('#expressSkill').select_option('完整句子')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.get_by_role('button', name='提示后回答').click()
        self.assertEqual(self.records()[-1]['status'], 'prompted')
        self.page.get_by_role('button', name='下一题').click()
        self.page.get_by_role('button', name='暂时不会').click()
        self.assertEqual(self.records()[-1]['status'], 'learning')

    def test_two_step_instruction(self):
        self.start('指令小游戏', steps='2')
        names = self.page.evaluate('qNow().seq.map(id=>byId[id].name)')
        self.page.get_by_role('button', name=names[0], exact=True).click()
        expect(self.page.get_by_text('已选择 1 / 2', exact=False)).to_be_visible()
        self.page.get_by_role('button', name=names[1], exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')
        self.assertEqual(self.records()[-1]['attempts'], 2)

    def test_daily_break_skip_and_finish(self):
        self.page.get_by_role('button', name='开始今日小游戏', exact=False).click()
        self.page.get_by_role('button', name='休息一下').click()
        expect(self.page.get_by_role('heading', name='休息一下吧！')).to_be_visible()
        self.page.get_by_role('button', name='我准备好了').click()
        self.page.get_by_role('button', name='暂时跳过').click()
        self.assertEqual(self.records()[-1]['status'], 'skipped')
        self.page.get_by_role('button', name='结束本轮').click()
        expect(self.page.get_by_role('heading', name='今天又长大了一点！')).to_be_visible()

    def test_export_import_and_settings(self):
        self.start('看图认物', kind='name')
        self.page.get_by_role('button', name='独立回答').click()
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#limit').select_option('3')
        self.page.get_by_role('button', name='保存设置').click()
        expect(self.page.locator('#saved')).to_have_text('已保存')
        with self.page.expect_download() as d:
            self.page.get_by_role('button', name='备份JSON').click()
        path = d.value.path()
        data = json.loads(path.read_text())
        self.assertEqual(len(data['records']), 1)
        self.assertEqual(data['settings']['limit'], 3)
        with self.page.expect_download() as d2:
            self.page.get_by_role('button', name='导出CSV').click()
        self.assertIn('独立完成', d2.value.path().read_text(encoding='utf-8-sig'))
        self.page.get_by_role('button', name='清空记录').click()
        self.assertEqual(self.records(), [])
        self.page.locator('input[onchange="importJSON(this)"]').set_input_files(str(path))
        expect(self.page.locator('.stat b').first).to_have_text('1')
        self.assertEqual(self.records()[0]['status'], 'independent')

    def test_comprehension_spatial(self):
        self.page.locator('.module').filter(has_text='听懂问题').click()
        self.page.locator('#skill').select_option('空间方位')
        self.page.locator('#level').select_option('2')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.spatial-pic')).to_have_count(3)
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')
        self.assertEqual(self.records()[-1]['skill'], '空间方位')

    def test_cognition_memory(self):
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('短时记忆')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.sample-strip')).to_be_visible()
        expect(self.page.locator('.opt')).to_have_count(0)
        self.page.get_by_role('button', name='我记住了').click()
        expect(self.page.locator('.sample-strip')).to_have_count(0)
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.records()[-1]['mode'], 'cognition')

    def test_life_and_weekly_summary(self):
        self.page.locator('.module').filter(has_text='生活小课堂').click()
        self.page.locator('#lifeSkill').select_option('精细动作')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.get_by_role('button', name='提示后回答').click()
        self.assertEqual(self.records()[-1]['mode'], 'life')
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('.week-row')).to_have_count(7)
        expect(self.page.get_by_role('heading', name='近期建议巩固的内容')).to_be_visible()

    def test_focus_setting_and_short_daily(self):
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#limit').select_option('1')
        self.page.locator('#focus').select_option('understand')
        self.page.get_by_role('button', name='保存设置').click()
        self.page.reload()
        self.page.locator('[data-nav=home]').click()
        self.page.get_by_role('button', name='开始今日小游戏', exact=False).click()
        self.assertEqual(self.page.evaluate('qNow().mode'), 'understand')
        self.assertEqual(self.page.evaluate('session.qs.length'), 1)

    def test_skipped_not_in_same_day_review(self):
        self.start('看图认物')
        self.page.get_by_role('button', name='暂时跳过').click()
        self.assertEqual(self.records()[-1]['status'], 'skipped')
        self.page.locator('[data-nav=review]').click()
        expect(self.page.get_by_role('heading', name='今天有 0 个可复习内容')).to_be_visible()

    def test_live_vocabulary(self):
        self.page.locator('.module').filter(has_text='看图认物').click()
        self.page.locator('#kind').select_option('live')
        self.page.locator('#cat').select_option('空间与方位')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.get_by_role('button', name='独立回答').click()
        self.assertIn('现实应用', self.records()[-1]['title'])

    def test_offline_instructions(self):
        self.page.locator('.module').filter(has_text='指令小游戏').click()
        self.page.locator('#instrType').select_option('offline')
        self.page.locator('#steps').select_option('2')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.get_by_role('button', name='提示后回答').click()
        self.assertEqual(self.records()[-1]['skill'], '真实生活指令')

    def test_three_step_screen(self):
        self.start('指令小游戏', steps='3')
        names = self.page.evaluate('qNow().seq.map(id=>byId[id].name)')
        self.assertEqual(len(names), 3)
        for name in names:
            self.page.get_by_role('button', name=name, exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')
        self.assertEqual(self.records()[-1]['attempts'], 3)

    def test_indexeddb_legacy_photo_migration_and_reload(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('IndexedDB persistence requires stable HTTP origin')
        self.page.wait_for_function("photoDB !== null && photoStatus === 'IndexedDB 已就绪'")
        self.page.evaluate("""async () => {
            photoDB.close();
            await new Promise((resolve,reject) => {const r=indexedDB.deleteDatabase('growthgarden-media-v1');r.onsuccess=resolve;r.onerror=reject;r.onblocked=reject});
            localStorage.setItem('growthGarden-photos-v1',JSON.stringify({garbage:['data:image/jpeg;base64,YQ==']}));
        }""")
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.assertEqual(self.page.evaluate("photoList('garbage').length"),1)
        self.assertIsNone(self.page.evaluate("localStorage.getItem('growthGarden-photos-v1')"))
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.assertEqual(self.page.evaluate("photoList('garbage').length"),1)

    def test_indexeddb_1000_photo_capacity_and_review_persistence(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('IndexedDB persistence requires stable HTTP origin')
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        result = self.page.evaluate("""async () => {
            const canvas=document.createElement('canvas');canvas.width=canvas.height=2;const ctx=canvas.getContext('2d');
            const items={};
            for(let n=0;n<1000;n++){const id=W[Math.floor(n/20)].id;ctx.fillStyle='rgb('+n%256+','+Math.floor(n/256)+',100)';ctx.fillRect(0,0,2,2);(items[id]??=[]).push(canvas.toDataURL('image/png'))}
            await writePhotoDB(Object.entries(items).map(([id,a])=>photoWordRecord(id,a,{})),[],true);
            hydratePhotoRecords(await readPhotoDB());
            const row={word:'garbage',file:'Example.jpg',author:'Test',license:'CC0 1.0',license_url:'https://creativecommons.org/publicdomain/zero/1.0/',source:'https://commons.wikimedia.org/wiki/File:Example.jpg',data:'data:image/jpeg;base64,YQ=='};
            await queuePhotoRows([row]);return [photoCount(),pendingPack.length];
        }""")
        self.assertEqual(result,[1000,1])
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.assertEqual(self.page.evaluate("[photoCount(),pendingPack.length]"),[1000,1])
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#packPreview')).to_contain_text('已存 1000/1000 张')
        self.page.get_by_role('button',name='拒绝',exact=True).click()
        expect(self.page.locator('#packPreview')).to_contain_text('待审核 0 张')
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.assertEqual(self.page.evaluate("[photoCount(),pendingPack.length,photoDecisions.size]"),[1000,0,1])

    def test_blob_photo_index_render_and_cleanup(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('IndexedDB requires stable HTTP origin')
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        info = self.page.evaluate("""async () => {
            const canvas=document.createElement('canvas');canvas.width=canvas.height=100;
            const ctx=canvas.getContext('2d');ctx.fillStyle='green';ctx.fillRect(0,0,100,100);
            const data=canvas.toDataURL('image/png');
            await saveWordPhoto('garbage',[data],{});
            const ref=photoList('garbage')[0],blob=await readPhotoBlob(ref);
            return {ref,size:blob.size,metadataOnly:!(JSON.stringify(await readPhotoDB()).includes('base64,'))};
        }""")
        self.assertTrue(info['ref'].startswith('gg-photo:'))
        self.assertTrue(info['metadataOnly'])
        self.assertGreater(info['size'],0)
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#photoSearch').fill('垃圾车')
        self.page.wait_for_function("document.querySelector('#photoPreview img[data-photo-ref]')?.dataset.photoReady === 'yes'")
        self.assertTrue(self.page.locator('#photoPreview img[data-photo-ref]').get_attribute('src').startswith('blob:'))
        self.page.locator('#photoPreview').get_by_role('button',name='删除').click()
        self.page.wait_for_function("photoList('garbage').length === 0")
        self.assertTrue(self.page.evaluate("(async ref=>{try{await readPhotoBlob(ref);return false}catch(e){return true}})",info['ref']))

    def test_public_catalog_lazy_loading_and_offline_approval(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('Public catalog requires HTTP')
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.page.evaluate("navigator.serviceWorker.ready")
        self.page.wait_for_function("!!navigator.serviceWorker.controller")
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#photoSearch').fill('垃圾车')
        self.page.evaluate("loadPublicPhotoPack()")
        self.assertGreater(self.page.evaluate("publicPhotoCatalog.count"),0)
        self.assertEqual(self.page.evaluate("pendingPack.length"),0)
        self.page.evaluate("loadPublicPhotoCategory(true)")
        self.assertGreater(self.page.evaluate("pendingPack.length"),0)
        self.assertTrue(self.page.evaluate("pendingPack.every(r=>r.word==='garbage' && r.data.startsWith('assets/photos/v3/thumb/'))"))
        self.assertFalse(self.page.evaluate("visualReady('garbage')"))
        self.page.locator('#packPreview img').first.scroll_into_view_if_needed()
        self.page.wait_for_function("document.querySelector('#packPreview img')?.naturalWidth>0")
        self.page.evaluate("approvePack(0)")
        self.assertTrue(self.page.evaluate("visualReady('garbage')"))
        self.assertTrue(self.page.evaluate("validPhotoRef(photoList('garbage')[0])"))
        self.context.set_offline(True)
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#photoSearch').fill('垃圾车')
        self.page.wait_for_function("document.querySelector('#photoPreview img[data-photo-ref]')?.dataset.photoReady==='yes'")
        self.context.set_offline(False)

    def test_photo_runtime_1000_full_size_generated_thumbnails(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('IndexedDB requires HTTP')
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        result=self.page.evaluate("""async () => {
            const canvas=document.createElement('canvas');canvas.width=canvas.height=320;
            const ctx=canvas.getContext('2d'),items={};
            let total=0;
            for(let n=0;n<1000;n++){
                const gradient=ctx.createLinearGradient(0,0,320,320);
                gradient.addColorStop(0,'rgb('+n%256+','+Math.floor(n/256)+',100)');
                gradient.addColorStop(1,'#eeeeaa');
                ctx.fillStyle=gradient;ctx.fillRect(0,0,320,320);
                ctx.fillStyle='black';ctx.font='36px sans-serif';ctx.fillText('fixture '+n,20,160);
                const data=canvas.toDataURL('image/jpeg',.8);
                total+=data.length;
                (items[W[Math.floor(n/20)].id]??=[]).push(data);
            }
            const prepared=await preparePhotoRecords(Object.entries(items).map(([id,a])=>photoWordRecord(id,a,{})));
            await writePhotoDB(prepared,[],true);
            const rows=await readPhotoDB();
            hydratePhotoRecords(rows);
            return {count:photoCount(),refs:Object.values(photos).flat().every(validPhotoRef),indexBytes:JSON.stringify(rows).length,encodedBytes:total};
        }""")
        self.assertEqual(result['count'],1000)
        self.assertTrue(result['refs'])
        self.assertLess(result['indexBytes'],result['encodedBytes']/10)
        self.page.reload()
        self.page.wait_for_function("photoStatus === 'IndexedDB 已就绪'")
        self.assertEqual(self.page.evaluate("photoCount()"),1000)
        self.assertTrue(self.page.evaluate("Object.values(photos).flat().every(validPhotoRef)"))

    def test_photo_coverage_and_search(self):
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.get_by_role('heading', name='词汇库与图片覆盖')).to_be_visible()
        self.page.locator('#photoSearch').fill('高铁')
        expect(self.page.locator('#photoWord option')).to_have_count(1)
        expect(self.page.locator('#photoWord')).to_have_value('highspeed')
        expect(self.page.get_by_role('heading', name='公共素材审核')).to_be_visible()

    def test_retrieval_cues(self):
        self.start('看图认物', kind='retrieve')
        self.page.get_by_role('button', name='语义提示').click()
        self.page.get_by_role('button', name='首音提示').click()
        self.page.get_by_role('button', name='独立回答').click()
        self.assertEqual(self.records()[-1]['status'], 'prompted')
        self.assertEqual(self.records()[-1]['cueType'], 'phonemic')
        self.page.get_by_role('button', name='下一题').click()
        self.page.get_by_role('button', name='示范名称').click()
        self.page.get_by_role('button', name='提示后回答').click()
        self.assertEqual(self.records()[-1]['status'], 'learning')
        self.assertEqual(self.records()[-1]['cueType'], 'model')

    def test_listening_comprehension(self):
        self.page.locator('.module').filter(has_text='听懂问题').click()
        self.page.locator('#skill').select_option('听短句与故事')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.opt')).to_have_count(0)
        self.page.get_by_role('button', name='听小故事').click()
        self.page.get_by_role('button', name='独立回答').click()
        self.assertEqual(self.records()[-1]['skill'], '听短句与故事')
        self.assertEqual(self.records()[-1]['replays'], 1)

    def test_story_ordering(self):
        self.page.locator('.module').filter(has_text='看图说话').click()
        self.page.locator('#expressSkill').select_option('故事图卡排序')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.story-pic')).to_have_count(3)
        names = self.page.evaluate('qNow().seq.map(id=>byId[id].name)')
        for name in names:
            self.page.get_by_role('button', name=name, exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_story_retelling(self):
        self.page.locator('.module').filter(has_text='看图说话').click()
        self.page.locator('#expressSkill').select_option('连续图卡复述')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.story-strip .story-pic')).to_have_count(3)
        self.page.get_by_role('button', name='提示后回答').click()
        self.assertEqual(self.records()[-1]['skill'], '连续图卡复述')

    def test_four_week_course(self):
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#courseWeek').select_option('3')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#courseWeek')).to_have_value('3')
        self.page.get_by_role('button', name='开始本周小练习').click()
        self.assertTrue(self.page.evaluate("session.title.startsWith('第3周')"))
        self.assertLessEqual(self.page.evaluate('session.qs.length'), 3)

    def test_visual_search(self):
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('视觉搜索')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.opt')).to_have_count(6)
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_rule_switch(self):
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('规则切换')
        self.page.get_by_role('button', name='开始游戏').click()
        names = self.page.evaluate('qNow().targets.map(id=>byId[id].name)')
        self.page.get_by_role('button', name=names[0], exact=True).click()
        expect(self.page.get_by_text('现在换一个规则。', exact=True)).to_be_visible()
        self.page.get_by_role('button', name=names[1], exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_stopgo(self):
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('停走控制')
        self.page.get_by_role('button', name='开始游戏').click()
        signals = self.page.evaluate('qNow().signals')
        for signal in signals:
            self.page.locator('.opt').get_by_text('出发' if signal == 'go' else '停一下', exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_audio_focus(self):
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('听觉注意')
        self.page.get_by_role('button', name='开始游戏').click()
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        expect(self.page.get_by_text('先听一下声音提示。')).to_be_visible()
        self.page.get_by_text('家长朗读提示', exact=True).click()
        self.page.get_by_role('button', name='家长已朗读').click()
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_request_card_pauses_without_score(self):
        self.start('看图认物')
        self.page.locator('.request-panel summary').click()
        self.page.get_by_role('button', name='我想喝水').click()
        expect(self.page.get_by_role('heading', name='休息一下吧！')).to_be_visible()
        self.assertEqual(self.page.evaluate('db.records.length'), 0)
        self.page.get_by_role('button', name='我准备好了').click()
        expect(self.page.locator('.opt')).to_have_count(3)

    def test_routine_and_observations(self):
        self.page.locator('.routine-card').nth(1).get_by_role('button', name='跳过').click()
        self.page.locator('.routine-card').nth(2).get_by_role('button', name='做过了').click()
        self.page.reload()
        expect(self.page.locator('.routine-card').nth(1)).to_contain_text('今天跳过')
        expect(self.page.locator('.routine-card').nth(2)).to_contain_text('做过了')
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#obsWill').select_option('3')
        self.page.locator('#obsTransfer').select_option('3')
        self.page.get_by_role('button', name='保存本次观察').click()
        expect(self.page.locator('#obsStatus')).to_have_text('观察已保存')
        data = self.page.evaluate("JSON.parse(localStorage.getItem('growthGarden-v1-local'))")
        self.assertEqual(data['records'], [])
        self.assertEqual(data['observations'][-1]['will'], '想休息或停止')

    def test_offline_shell_and_local_records(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('Service workers require a secure HTTP origin')
        self.page.evaluate("navigator.serviceWorker.ready")
        self.page.wait_for_function("!!navigator.serviceWorker.controller")
        self.start('看图认物')
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.context.set_offline(True)
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('.stat b').first).to_have_text('1')
        offline_panel = self.page.locator('section.panel').filter(has=self.page.get_by_role('heading', name='安装与离线使用', exact=True))
        offline_panel.get_by_role('button', name='检查离线资源', exact=True).click()
        expect(self.page.locator('#pwaState')).to_contain_text('已缓存')
        self.context.set_offline(False)

    def test_target_words_and_teaching_symbol(self):
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#targetSearch').fill('高铁')
        self.page.locator('#targetResults button').filter(has_text='高铁').click()
        expect(self.page.locator('#targetList')).to_contain_text('高铁')
        self.page.locator('#photoSearch').fill('自行车')
        self.page.locator('#photoWord').select_option('bike')
        expect(self.page.locator('#photoPreview')).to_contain_text('CC BY-SA 4.0')
        self.page.locator('#photoPreview img[src="assets/symbols/bike.svg"]').wait_for()
        self.page.get_by_role('button', name='现实应用', exact=True).click()
        self.assertEqual(self.page.evaluate('qNow().word'), 'highspeed')
        self.page.get_by_role('button', name='独立回答').click()
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_environment_audio_catalog_and_persistent_approval(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('Audio catalog requires HTTP')
        self.page.wait_for_function("!!envDB")
        self.page.locator('[data-nav=parent]').click()
        self.page.evaluate("loadEnvironmentPack()")
        self.assertGreaterEqual(self.page.evaluate("environmentCandidates.length"),50)
        self.assertFalse(self.page.evaluate("environmentEligible(environmentCandidates.find(r=>r.id==='commons-694447'))"))
        self.page.evaluate("changeEnvironment(environmentCandidates.findIndex(r=>r.category==='dog'),true)")
        self.page.wait_for_function("approvedEnvironment.some(r=>r.category==='dog')")
        self.page.reload()
        self.page.wait_for_function("!!envDB && approvedEnvironment.some(r=>r.category==='dog')")
        self.assertGreater(self.page.evaluate("environmentQuestions().length"),0)
        self.assertTrue(self.page.evaluate("!localStorage.getItem(ENV_KEY)"))
        self.page.locator('[data-nav=parent]').click()
        self.page.evaluate("loadEnvironmentPack()")
        self.page.evaluate("changeEnvironment(environmentCandidates.findIndex(r=>r.id===approvedEnvironment[0].id),false)")
        self.page.wait_for_function("approvedEnvironment.length===0")

    def test_recorded_animal_audio(self):
        if os.getenv('TEST_FILE_MODE') == '1':
            self.skipTest('Recorded audio pack requires an HTTP origin')
        self.page.locator('.module').filter(has_text='动动脑筋').click()
        self.page.locator('#cogSkill').select_option('真实动物声音')
        self.page.get_by_role('button', name='开始游戏').click()
        expect(self.page.locator('.opt')).to_have_count(2)
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.page.evaluate('db.records.length'), 0)
        self.page.get_by_role('button', name='播放真实声音').click()
        self.page.wait_for_function('session.state.audioPlayed', timeout=10000)
        self.page.get_by_role('button', name=self.answer(), exact=True).click()
        self.assertEqual(self.records()[-1]['skill'], '真实动物声音')
        self.assertEqual(self.records()[-1]['status'], 'independent')

    def test_bundled_story_comics(self):
        self.page.evaluate("start([E.find(q=>q.id==='e-retell-apple')],'test')")
        expect(self.page.locator('.story-strip .story-pic')).to_have_count(3)
        expect(self.page.locator('.story-strip img.comic-pic')).to_have_count(3)
        self.page.wait_for_function("Array.from(document.querySelectorAll('.story-strip img.comic-pic')).every(img=>img.complete&&img.naturalWidth===512)")
        self.page.get_by_role('button', name='独立回答').click()
        self.assertEqual(self.records()[-1]['skill'], '连续图卡复述')

    def test_comic_pack_import_and_book(self):
        self.page.locator('[data-nav=parent]').click()
        pack = self.page.evaluate("""() => {
            const c = document.createElement('canvas'); c.width=128; c.height=128;
            const g=c.getContext('2d'); g.fillStyle='#f0b46a'; g.fillRect(0,0,128,128);
            const data=c.toDataURL('image/jpeg',0.8);
            return JSON.stringify({format:'growthgarden-comics-v1',frames:Object.fromEntries([1,2,3].map(i=>['sf-apple-'+i,data]))});
        }""")
        self.page.locator('input[onchange="importComics(this)"]').set_input_files({"name":"comic.json","mimeType":"application/json","buffer":pack.encode("utf-8")})
        self.page.wait_for_function("comicCount() === 3")
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        self.page.get_by_role('button', name='打开绘本共读').click()
        expect(self.page.locator('.book-page .comic-pic')).to_be_visible()
        self.page.get_by_role('button', name='下一页', exact=True).click()
        expect(self.page.get_by_text('2 / 3 · 漫画图卡')).to_be_visible()
        self.page.get_by_role('button', name='显示文字').click()
        expect(self.page.locator('.book-caption')).to_have_text('小朋友用水洗苹果。')
        self.assertEqual(self.page.evaluate('db.records.length'), 0)
        self.page.get_by_role('button', name='玩故事排序').click()
        expect(self.page.locator('.opt .comic-pic')).to_have_count(3)
        names = self.page.evaluate('qNow().seq.map(id=>byId[id].name)')
        for name in names:
            self.page.get_by_role('button', name=name, exact=True).click()
        self.assertEqual(self.records()[-1]['storyMedia'], 'comic')

    def test_new_comic_stories_and_report(self):
        for story in self.page.evaluate('STORY_BANK.map(s=>s[0])'):
            self.page.evaluate("(story)=>openStoryBook(story)", story)
            for i in range(3):
                self.page.wait_for_function("document.querySelector('.book-page img.comic-pic')?.naturalWidth >= 100")
                if i < 2:
                    self.page.get_by_role('button', name='下一页', exact=True).click()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.get_by_role('heading', name='近28天练习观察')).to_be_visible()
        expect(self.page.get_by_text('暂无符合条件的巩固项目。')).to_be_visible()

    def test_guided_parent_plan(self):
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.get_by_role('heading', name='今天的建议安排')).to_be_visible()
        self.page.get_by_role('button', name='开始建议练习').click()
        self.assertGreaterEqual(self.page.evaluate('session.qs.length'), 1)
        self.assertLessEqual(self.page.evaluate('session.qs.length'), 3)
        self.assertEqual(self.page.evaluate('db.records.length'), 0)

    def test_expanded_story_library(self):
        self.page.evaluate("openStoryBook('joinplay')")
        expect(self.page.locator('.book-page img.comic-pic')).to_be_visible()
        self.page.locator('.book-library summary').click()
        self.page.locator('#bookCategory').select_option('幼儿园与课堂')
        expect(self.page.locator('#bookResults')).to_contain_text('老师，我没听清')
        self.page.locator('#bookSearch').fill('幼儿园')
        expect(self.page.locator('#bookResults')).to_contain_text('去幼儿园')
        self.page.locator('summary').filter(has_text='家长分层提问').click()
        expect(self.page.get_by_text('一级 · 人物与物品')).to_be_visible()
        self.assertEqual(self.page.evaluate('db.records.length'), 0)
        pack = self.page.evaluate("""() => {
            const canvas = document.createElement('canvas');
            canvas.width = 160; canvas.height = 160;
            const ctx = canvas.getContext('2d');
            const frames = {};
            for (let i=1; i<=3; i++) {
                ctx.fillStyle = ['#e5a064','#7ab689','#729cca'][i-1];
                ctx.fillRect(0,0,160,160);
                frames['sf-joinplay-'+i] = canvas.toDataURL('image/jpeg',.8);
            }
            return JSON.stringify({format:'growthgarden-comics-v1',frames});
        }""")
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('input[onchange="importComics(this)"]').set_input_files({"name":"comic.json","mimeType":"application/json","buffer":pack.encode("utf-8")})
        self.page.wait_for_function("storyComplete('joinplay')")
        self.page.evaluate("openStoryBook('joinplay')")
        expect(self.page.locator('.book-page img.comic-pic')).to_be_visible()
        self.page.get_by_role('button', name='玩故事排序').click()
        self.assertEqual(self.page.evaluate('qNow().id'), 'e-seq-joinplay')
        names = self.page.evaluate('qNow().seq.map(id=>byId[id].name)')
        for name in names:
            self.page.get_by_role('button', name=name, exact=True).click()
        self.assertEqual(self.records()[-1]['status'], 'independent')


    def test_ai_parent_generation_review_and_privacy(self):
        self.page.locator('[data-nav=parent]').click()
        panel = self.page.locator('#aiPanel')
        expect(panel).to_be_visible()
        self.page.evaluate("""() => {
            const original = window.fetch.bind(window);
            window.aiTestCalls = [];
            window.fetch = async (url, options) => {
                if (String(url) !== 'https://example.test/v1/chat/completions') return original(url, options);
                window.aiTestCalls.push(JSON.parse(options.body));
                return new Response(JSON.stringify({choices:[{message:{content:JSON.stringify({items:[{
                    title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看看桌上',activity:'用真实杯子示范'
                }]})}}]}), {status:200,headers:{'Content-Type':'application/json'}});
            };
        }""")
        self.page.locator('#aiProvider').select_option('custom')
        self.page.locator('#aiUrl').fill('https://example.test/v1/chat/completions')
        self.page.locator('#aiModel').fill('test-model')
        self.page.locator('#aiKey').fill('test-key')
        self.page.locator('#aiCount').select_option('1')
        panel.get_by_role('button', name='生成训练草稿').click()
        expect(self.page.locator('#aiStatus')).to_contain_text('联网授权')
        self.assertEqual(self.page.evaluate('window.aiTestCalls.length'), 0)
        self.page.locator('#aiConsent').check()
        panel.get_by_role('button', name='生成训练草稿').click()
        expect(self.page.locator('#aiStatus')).to_contain_text('生成成功')
        expect(self.page.locator('#aiKey')).to_have_value('')
        self.assertEqual(self.page.evaluate('window.aiTestCalls.length'), 1)
        self.assertEqual(self.page.evaluate('Object.keys(JSON.parse(window.aiTestCalls[0].messages[1].content)).sort()'), ['count','domain','level','theme'])
        self.assertFalse(self.page.evaluate("JSON.stringify(localStorage).includes('test-key')"))
        expect(panel.get_by_role('button', name='开始家长陪伴练习')).to_have_count(0)
        panel.get_by_role('button', name='审核通过并加入本次练习').click()
        panel.get_by_role('button', name='开始家长陪伴练习').click()
        expect(self.page.locator('#aiPractice')).to_contain_text('请找一个杯子')
        panel.get_by_role('button', name='查看家长提示').click()
        expect(self.page.locator('#aiPractice')).to_contain_text('看看桌上')
        panel.get_by_role('button', name='结束 / 休息').click()
        self.assertEqual(self.page.evaluate('db.records.length'), 0)
        panel.get_by_role('button', name='清除AI内容').click()
        expect(panel.get_by_role('button', name='开始家长陪伴练习')).to_have_count(0)


    def test_ai_library_reuse_edit_favorite_and_delete(self):
        self.page.locator('[data-nav=parent]').click()
        self.page.evaluate("""() => {
            aiDraft=[{title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看看桌上',activity:'用真实杯子示范',domain:'language',theme:'home',level:'easy'}];
            aiRender();
        }""")
        self.page.get_by_role('button',name='审核通过并加入本次练习').click()
        library=self.page.locator('#aiLibraryPanel')
        expect(library).to_contain_text('已保存 1 / 300')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(library).to_contain_text('找杯子')
        library.get_by_role('button',name='收藏',exact=True).click()
        self.page.locator('#aiLibraryFavorite').check()
        expect(library).to_contain_text('★ 找杯子')
        library.get_by_role('button',name='编辑',exact=True).click()
        editor=self.page.locator('#aiLibraryEdit')
        editor.get_by_label('标题',exact=True).fill('寻找水杯')
        editor.get_by_role('button',name='保存修改').click()
        expect(self.page.locator('#aiLibraryStatus')).to_contain_text('重新审核')
        editor.get_by_role('checkbox').check()
        editor.get_by_role('button',name='保存修改').click()
        expect(library).to_contain_text('寻找水杯')
        self.page.locator('#aiLibrarySearch').fill('没有匹配')
        expect(library).to_contain_text('符合筛选 0 项')
        self.page.locator('#aiLibrarySearch').fill('')
        library.get_by_role('button',name='加入本次练习',exact=True).click()
        self.page.get_by_role('button',name='开始家长陪伴练习').click()
        expect(self.page.locator('#aiPractice')).to_contain_text('寻找水杯')
        self.page.get_by_role('button',name='结束 / 休息').click()
        self.page.get_by_role('button',name='清除AI内容').click()
        expect(library).to_contain_text('寻找水杯')
        library.get_by_role('button',name='删除',exact=True).click()
        expect(library).to_contain_text('暂无已保存题目')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(library).to_contain_text('暂无已保存题目')
        self.assertEqual(self.page.evaluate('db.records.length'),0)


    def test_ai_specialized_story_generation_and_reuse(self):
        self.page.locator('[data-nav=parent]').click()
        self.page.evaluate("""() => {
            const original=window.fetch.bind(window);
            window.aiSpecialPayload=null;
            window.fetch=async(url,opts)=>{
                if(String(url)!=='https://example.test/v1/chat/completions')return original(url,opts);
                window.aiSpecialPayload=JSON.parse(opts.body);
                const item={title:'整理积木',prompt:'先做了什么？',answer:'拿出积木。',hint:'想想第一句。',activity:'用积木复述。',context:['小朋友拿出积木。','搭好一座小桥。','玩完放回盒子。'],followups:[{prompt:'积木放在哪里？',answer:'盒子里。',hint:'想想最后一句。'},{prompt:'怎样整理玩具？',answer:'放回原处。',hint:'看看玩具盒。'}]};
                return new Response(JSON.stringify({choices:[{message:{content:JSON.stringify({items:[item]})}}]}),{status:200});
            };
        }""")
        self.page.locator('#aiProvider').select_option('custom')
        self.page.locator('#aiUrl').fill('https://example.test/v1/chat/completions')
        self.page.locator('#aiModel').fill('test-model')
        self.page.locator('#aiKey').fill('test-key')
        self.page.locator('#aiKind').select_option('story')
        self.page.locator('#aiCount').select_option('1')
        self.page.locator('#aiConsent').check()
        self.page.get_by_role('button',name='生成训练草稿').click()
        expect(self.page.locator('#aiStatus')).to_contain_text('生成成功')
        self.assertEqual(self.page.evaluate('JSON.parse(window.aiSpecialPayload.messages[1].content).kind'),'连续故事与复述')
        expect(self.page.locator('#aiResults')).to_contain_text('搭好一座小桥。')
        expect(self.page.locator('#aiResults')).to_contain_text('怎样整理玩具？')
        self.page.get_by_role('button',name='审核通过并加入本次练习').click()
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        library=self.page.locator('#aiLibraryPanel')
        self.page.locator('#aiLibraryKind').select_option('general')
        expect(library).to_contain_text('符合筛选 0 项')
        self.page.locator('#aiLibraryKind').select_option('story')
        expect(library).to_contain_text('整理积木')
        library.get_by_role('button',name='编辑',exact=True).click()
        editor=self.page.locator('#aiLibraryEdit')
        editor.get_by_label('情境 2',exact=True).fill('搭好一座小屋。')
        editor.get_by_role('checkbox').check()
        editor.get_by_role('button',name='保存修改').click()
        expect(library).to_contain_text('搭好一座小屋。')
        library.get_by_role('button',name='加入本次练习',exact=True).click()
        self.page.get_by_role('button',name='开始家长陪伴练习').click()
        practice=self.page.locator('#aiPractice')
        expect(practice).to_contain_text('搭好一座小屋。')
        practice.get_by_text('展开两道追问',exact=True).click()
        expect(practice.get_by_text('追问 2：怎样整理玩具？',exact=True)).to_be_visible()
        self.assertEqual(self.page.evaluate('db.records.length'),0)


    def test_ai_diagnostic_config_backup_and_restore(self):
        self.page.locator('[data-nav=parent]').click()
        panel=self.page.locator('#aiPanel')
        self.page.evaluate("""() => {
            const original=window.fetch.bind(window);
            window.aiDiagnosticCalls=0;
            window.fetch=async(url,opts)=>{
                if(String(url)!=='https://example.test/v1/chat/completions')return original(url,opts);
                window.aiDiagnosticCalls++;
                const item={title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看看桌上',activity:'用杯子示范'};
                return new Response(JSON.stringify({choices:[{message:{content:JSON.stringify({items:[item]})}}]}),{status:200});
            };
        }""")
        self.page.locator('#aiProvider').select_option('custom')
        self.page.locator('#aiUrl').fill('https://example.test/v1/chat/completions')
        self.page.locator('#aiModel').fill('test-model')
        self.page.locator('#aiKey').fill('test-key')
        panel.get_by_role('button',name='保存模型配置（不含密钥）').click()
        expect(self.page.locator('#aiStatus')).to_contain_text('已保存非密钥配置')
        self.page.locator('#aiConsent').check()
        panel.get_by_role('button',name='测试接口',exact=True).click()
        expect(self.page.locator('#aiStatus')).to_contain_text('接口测试通过')
        self.assertEqual(self.page.evaluate('window.aiDiagnosticCalls'),1)
        self.assertEqual(self.page.evaluate('aiDraft.length'),0)
        self.assertEqual(self.page.evaluate('aiLibraryRead().length'),0)
        expect(self.page.locator('#aiKey')).to_have_value('')
        self.page.evaluate("""() => aiLibraryAdd({title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看看桌上',activity:'用杯子示范'})""")
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#aiModel')).to_have_value('test-model')
        expect(self.page.locator('#aiKey')).to_have_value('')
        self.assertFalse(self.page.evaluate("JSON.stringify(localStorage).includes('test-key')"))
        library=self.page.locator('#aiLibraryPanel')
        with self.page.expect_download() as download:
            library.get_by_role('button',name='导出AI题库').click()
        backup=download.value.path().read_bytes()
        library.get_by_role('button',name='删除',exact=True).click()
        expect(library).to_contain_text('暂无已保存题目')
        library.get_by_label('导入AI题库',exact=True).set_input_files({'name':'library.json','mimeType':'application/json','buffer':backup})
        review=self.page.locator('#aiImportReview')
        expect(review).to_contain_text('导入待审核：1项')
        review.get_by_role('button',name='确认合并备份').click()
        expect(self.page.locator('#aiLibraryStatus')).to_contain_text('请先审核')
        review.get_by_role('checkbox').check()
        review.get_by_role('button',name='确认合并备份').click()
        expect(library).to_contain_text('已保存 1 / 300')
        self.assertEqual(self.page.evaluate('db.records.length'),0)


    def test_v32_personalized_daily_plan_and_ai_record(self):
        self.page.locator('[data-nav=parent]').click()
        panel=self.page.locator('#p32Panel')
        self.page.evaluate("""() => aiLibraryAdd({title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看看桌上',activity:'用杯子示范',domain:'language',theme:'home',level:'easy'})""")
        self.page.locator('#p32Source').select_option('ai')
        self.page.locator('#p32Energy').select_option('rest')
        panel.get_by_role('button',name='生成今日个性化计划').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('今天休息，不安排答题')
        self.page.locator('#p32Energy').select_option('short')
        panel.get_by_role('button',name='生成今日个性化计划').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('找杯子')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('找杯子')
        expect(self.page.locator('#p32Source')).to_have_value('ai')
        self.page.locator('#p32Plan').get_by_role('button',name='开始此项').click()
        practice=self.page.locator('#p32Practice')
        expect(practice).to_contain_text('请找一个杯子')
        practice.get_by_role('button',name='结束，不记录').click()
        self.assertEqual(self.page.evaluate('p32AIRecords().length'),0)
        self.page.locator('#p32Plan').get_by_role('button',name='开始此项').click()
        practice.get_by_role('button',name='提示后完成',exact=True).click()
        expect(practice).to_contain_text('已保存本地参与记录')
        expect(self.page.locator('#p32Plan')).to_contain_text('今日已有记录')
        self.assertEqual(self.page.evaluate('db.records.length'),0)
        self.assertEqual(self.page.evaluate('p32AIRecords().length'),1)
        expect(self.page.locator('#p32Report')).to_contain_text('AI题库 1次')
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('今日已有记录')
        expect(self.page.locator('#p32Report')).to_contain_text('AI题库 1次')

    def test_v32_local_training_plan_and_report_export(self):
        self.page.locator('[data-nav=parent]').click()
        panel=self.page.locator('#p32Panel')
        self.page.locator('#p32Source').select_option('local')
        self.page.locator('#p32Focus').select_option('understand')
        self.page.locator('#p32Energy').select_option('short')
        panel.get_by_role('button',name='生成今日个性化计划').click()
        self.page.locator('#p32Plan').get_by_role('button',name='开始此项').click()
        self.page.evaluate("mark('skipped')")
        self.page.evaluate("finish()")
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('今日已有记录')
        self.assertEqual(self.page.evaluate('db.records.length'),1)
        self.assertEqual(self.page.evaluate("db.records[0].status"),'skipped')
        with self.page.expect_download() as download:
            panel.get_by_role('button',name='导出家长趋势报告').click()
        import json
        report=json.loads(download.value.path().read_text(encoding='utf-8'))
        self.assertEqual(report['format'],'growthgarden-training-summary-v1')
        self.assertEqual(next(r for r in report['analysis'] if r['mode']=='understand')['current']['skipped'],1)


    def test_v33_mobile_parent_and_offline_personalization(self):
        self.page.set_viewport_size({'width': 360, 'height': 800})
        self.page.locator('[data-nav=parent]').click()
        expect(self.page.locator('#releaseHealth')).to_contain_text('V3.3.1')
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.page.wait_for_function('navigator.serviceWorker.controller !== null', timeout=60000)
        self.page.evaluate("aiLibraryAdd({title:'找杯子',prompt:'请找一个杯子',answer:'指向杯子',hint:'看桌上',activity:'用杯子练习',domain:'language',level:'easy'})")
        self.context.set_offline(True)
        self.page.reload()
        self.page.locator('[data-nav=parent]').click()
        self.page.locator('#p32Source').select_option('ai')
        self.page.locator('#p32Energy').select_option('short')
        self.page.get_by_role('button',name='生成今日个性化计划').click()
        expect(self.page.locator('#p32Plan')).to_contain_text('找杯子')
        self.page.locator('#p32Plan').get_by_role('button',name='开始此项').click()
        self.page.locator('#p32Practice').get_by_role('button',name='提示后完成').click()
        expect(self.page.locator('#p32Practice')).to_contain_text('已保存本地参与记录')
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.context.set_offline(False)

    def test_v33_invalid_backup_does_not_overwrite(self):
        self.start('看图认物',kind='name')
        self.page.get_by_role('button',name='独立回答').click()
        self.page.locator('[data-nav=parent]').click()
        before=self.page.evaluate("localStorage.getItem('growthGarden-v1-local')")
        self.page.locator('input[onchange="importJSON(this)"]').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"version":1,"records":[],"aiPracticeRecords":[{"id":"bad"}]}'})
        self.page.wait_for_timeout(250)
        self.assertEqual(self.page.evaluate("localStorage.getItem('growthGarden-v1-local')"),before)
        expect(self.page.locator('.stat b').first).to_have_text('1')

if __name__ == '__main__': unittest.main(verbosity=2)







