"""Offline tests. Run with Python 3.10+, or the Python distributed with Blender."""
from pathlib import Path
from contextlib import redirect_stdout
import io as textio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]/'blender-character-forge'
sys.path.insert(0,str(ROOT/'scripts'))
import project_io as io
import workflow
import components
import session_check
for part in ('studio','host'):
    components.activate(part)
import astra
import atelier
import install_forge as setup
import portable_check as check
import transfer

class Portable(unittest.TestCase):
    def setUp(self):
        self.scratch=tempfile.TemporaryDirectory(prefix='forge local ')
        self.base=Path(self.scratch.name).resolve()
        self.addCleanup(self.scratch.cleanup)

    def test_integrity(self):
        n,sha=check.scan()
        self.assertGreater(n,100)
        self.assertEqual(len(sha),64)
        check.virtual_paths()
        with redirect_stdout(textio.StringIO()):
            check.validate_catalog()
        self.assertEqual(n,163)
        self.assertFalse(components.present('examples'))
        self.assertFalse(any(Path(p).suffix.lower() in ('.png','.webp','.jpg','.blend','.glb')
                             for p in components.all_files()))
        self.assertEqual(atelier.recipe_data(None),(None,()))
        with self.assertRaises(ValueError):
            components.activate('examples')

    def test_independent_case(self):
        guide=(ROOT/'references'/'cases.md').read_text(encoding='utf8')
        self.assertIn('references/cases.md',components.catalog('core'))
        self.assertIn('references/cases.md',(ROOT/'SKILL.md').read_text(encoding='utf8'))
        self.assertIn('打开小雪案例',(ROOT/'SKILL.md').read_text(encoding='utf8').split('---')[1])
        page=(ROOT.parent/'docs/cases/xiaoxue/README.md').read_text(encoding='utf8')
        for item in ['Xiaoxue-Clay.blend','Xiaoxue-Color.blend']:
            link='https://github.com/anchen9808-cyber/blender-character-forge/releases/download/v2.2.0-rc.3/'+item
            self.assertIn(link,guide)
            self.assertIn(link,page)
        self.assertFalse(any('xiaoxue' in p.casefold() or p.endswith(('.blend','.glb')) for p in components.all_files()))
        for script in (ROOT/'scripts').glob('*.py'):
            self.assertNotIn('xiaoxue',script.read_text(encoding='utf8').casefold())

    def test_module_distribution(self):
        import zipfile
        self.assertEqual(components.closure(['studio']),['face','atelier','studio'])
        self.assertEqual(components.closure(['face','host']),['face','host'])
        self.assertEqual(components.closure(['core']),[])
        self.assertEqual({p['id']:p['files'] for p in components.status()},
                         dict(core=55,face=9,atelier=82,examples=0,studio=14,host=3))
        output=self.base/'core.zip'
        with redirect_stdout(textio.StringIO()):
            components.split(output,'core')
        with zipfile.ZipFile(output) as package:
            self.assertEqual(set(package.namelist()),{ROOT.name+'/'+f for f in components.catalog('core')})
            self.assertIsNone(package.testzip())
            self.assertIn('强还原',package.read(ROOT.name+'/SKILL.md').decode().split('---')[1])
            package.extractall(self.base)
        child=self.base/ROOT.name/'scripts'
        for args in (['portable_check.py'],['workflow.py','init','--help']):
            result=subprocess.run([sys.executable,'-I','-B','-X','utf8',str(child/args[0]),*args[1:]],
                                  capture_output=True,timeout=45)
            self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
            if args[0]=='workflow.py':self.assertIn(b'--strong',result.stdout)

    def test_session_advisory(self):
        for model in ['gpt-6.3','gpt-6.3-astra','other',None]:
            for effort in ('ultra','max','persistent','xhigh',None):
                result=session_check.assess(model,effort)
                state=('mismatch' if model=='other' or effort not in (None,'ultra')
                       else 'unknown' if None in (model,effort) else 'match')
                self.assertEqual(result['status'],state)
                self.assertEqual(bool(result['message']),state!='match')
                if state!='match':self.assertIn('ultra',result['message'])

    def test_paths_and_archive(self):
        dst=self.base/'包含 空格'
        dst.mkdir()
        self.assertEqual(io.child(dst,'work/job.json'),dst/'work'/'job.json')
        for rel in ('../job','a/../../job','..','.',str(self.base),'..\\job'):
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                io.child(dst,rel)
        (dst/'settings.json').write_text('{}')
        (dst/'scene.png').write_bytes(b'unexpected')
        with self.assertRaises(ValueError):transfer.tree(dst)

    def test_discovery(self):
        with patch.object(Path,'home',return_value=self.base),patch.dict(os.environ,{'CODEX_HOME':str(self.base/'.test')},clear=False):
            self.assertEqual(setup.choose_root(None),self.base/'.agents'/'skills')
            old=self.base/'.test'/'skills'
            (old/setup.NAME).mkdir(parents=True)
            self.assertEqual(setup.choose_root(None),old)
            (self.base/'.agents'/'skills'/setup.NAME).mkdir(parents=True)
            with self.assertRaises(ValueError):setup.choose_root(None)
            self.assertEqual(setup.choose_root(old),old)

    def test_approval_gate(self):
        items={'images':{'clay.front':'头顶与脚底落在画内','clay.side':'鼻尖高于收尖的唇线'},
               'decision':'accept','fix_kind':'none'}
        items.update({k:'gate-test-'+k for k in workflow.NOTES})
        report={'renders':dict.fromkeys(items['images']),'scenes':{'clay':{}}}
        with self.assertRaises(ValueError):workflow.check_review(items,report,accept_ok=False)
        workflow.check_review(items,report,accept_ok=True)
        with self.assertRaises(ValueError):
            workflow.check_review(dict(items,decision='revise',fix_kind='material'),report,accept_ok=True)
        with self.assertRaises(ValueError):
            workflow.check_review(dict(items,images=dict.fromkeys(items['images'],'generic filler')),report,accept_ok=True)
        with self.assertRaises(ValueError):
            workflow.check_review(dict(items,images={}),report,accept_ok=True)
        from types import SimpleNamespace
        j=SimpleNamespace(data={'looks':'clay'},history={'done':[1,2,3]})
        self.assertEqual(io.scope(j),'clay')
        j.history['paint_from']=3
        self.assertEqual(io.scope(j,2),'clay')
        self.assertEqual(io.scope(j,3),'both')

    def test_astra_arguments(self):
        picture=self.base/'素材 example.png'
        picture.touch()
        prompt='keep this text literal & quoted'
        args=astra.arguments('codex',self.base,prompt,[picture])
        self.assertEqual(args[1:5],['--model','gpt-6.3-astra','-c','model_reasoning_effort="max"'])
        self.assertEqual(args[-3:-1],[str(picture),'--'])
        self.assertIn('$blender-character-forge',args[-1])
        self.assertTrue(args[-1].endswith(prompt))
        self.assertFalse(any('sandbox' in a or 'danger' in a for a in args[:6]))
        with self.assertRaises(ValueError):astra.arguments('codex',ROOT,'x',[])
        def mock_catalog(levels):
            data={'models':[{'slug':astra.MODEL,'supported_reasoning_levels':[{'effort':x} for x in levels]}]}
            return subprocess.CompletedProcess([],0,json.dumps(data).encode())
        with patch.object(subprocess,'run',return_value=mock_catalog(['low','max'])) as run:
            self.assertIn('max',astra.local_model('codex'))
            self.assertEqual(run.call_args.args[0],['codex','debug','models','--bundled'])
        with patch.object(subprocess,'run',return_value=mock_catalog(['low','high'])):
            with self.assertRaises(ValueError):astra.local_model('codex')

    def test_no_overwrite_and_upgrade(self):
        root=self.base/'新机器'/'skills'
        target=root/setup.NAME
        with redirect_stdout(textio.StringIO()):
            setup.install(root,plan=True)
            self.assertFalse(target.exists())
            setup.install(root)
            self.assertEqual(io.tree_hash(ROOT),io.tree_hash(target))
            setup.install(root)
            self.assertFalse((root.parent/'backups').exists())
            (target/'local-note.md').write_text('keep this')
            before=io.tree_hash(target)
            with self.assertRaises(ValueError):setup.install(root)
            self.assertEqual(before,io.tree_hash(target))
            setup.install(root,upgrade=True)
            backup=list((root.parent/'backups'/'character-forge').glob('*/'+setup.NAME))
            self.assertEqual(len(backup),1)
            self.assertEqual(before,io.tree_hash(backup[0]))
            self.assertEqual(io.tree_hash(ROOT),io.tree_hash(target))
            with self.assertRaises(ValueError):setup.install(ROOT/'private',plan=True)

    def test_unrelated_directory(self):
        root=self.base/'skills'
        target=root/setup.NAME
        target.mkdir(parents=True)
        (target/'SKILL.md').write_text('---\nname: another-tool\n---\n')
        with redirect_stdout(textio.StringIO()),self.assertRaises(ValueError):
            setup.install(root,upgrade=True)
        self.assertIn('another-tool',(target/'SKILL.md').read_text())

    def test_cyclic_faces_and_winding(self):
        try:
            import numpy as np
            import surface_proof as surf
        except ImportError:self.skipTest('Use Blender Python with NumPy for surface tests')
        a=surf.polygons([0,2,1,3,4,5,6],[3,4])
        self.assertEqual(a,surf.polygons([1,0,2,4,5,6,3],[3,4]))
        self.assertNotEqual(a,surf.polygons([0,1,2,4,5,6,3],[3,4]))
        self.assertNotEqual(a,surf.polygons([0,2,1,4,5,7,3],[3,4]))
        pts=np.arange(24,dtype=np.float32).reshape(-1,3)/9.
        raw=surf.encode(pts)
        np.testing.assert_array_equal(pts,surf.decode(raw,len(pts)))
        with self.assertRaises(ValueError):surf.decode(raw,len(pts)-1)

    def test_adaptation(self):
        left=[119,85]
        right=[165,85]
        marks={'top':0,'bottom':430,'axis_x':141,'points':{'eye_l':left,'eye_r':right,'chin':[141,134]}}
        def design():
            return atelier.plan({'measure':marks},'bob','track','wary',False,False,True,123)
        a=design()
        right[1]=72
        marks['points']['chin'][1]=142
        b=design()
        self.assertNotEqual(a['head_scale'],b['head_scale'])
        self.assertNotEqual(a['face']['tilt'],b['face']['tilt'])
        self.assertEqual(b['lighting'],'neutral')
        self.assertNotIn('board',b)
        right[0]=left[0]-5
        with self.assertRaises(ValueError):design()

class StudioRegression(unittest.TestCase):
    def test_unproject_hair(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('Run in Blender Python to test the guide transform')
        core=components.folder('atelier')/'assets'/'atelier'/'core'
        with patch.object(sys,'path',[str(core),*sys.path]):
            from surface_details import guide_from_front
        matrix=np.array([[.002,0,.001,.12],[0,.003,0,-.08],[-.001,0,.002,.41],[0,0,0,1.]])
        points=np.array([[-24,-18,8,1],[1,11,29,1],[17,3,21,1]])
        x,y,z,_=(matrix@points.T)
        for angle in (0,2.3,-8,27):
            tilt=np.deg2rad(angle)
            v=y*np.sin(tilt)+(z-.5)*np.cos(tilt)+.5
            samples=np.column_stack([330+x*900,1090-v*900,points[:,1]])
            reconstructed=guide_from_front(samples,matrix,330,1090,900,angle,.5)
            np.testing.assert_allclose(reconstructed,points[:,:3],atol=1e-8)
        with self.assertRaises(ValueError):guide_from_front(samples,matrix,330,1090,0)

    def test_actual_attachment_center(self):
        import studio_transfer as studio
        bounds=dict(lo=[-1,0,-1],hi=[1,2,1])
        plan={'crown':dict(target=[0,0,1.9],span=.32,az=20,el=22)}
        centers={'cap':(.5,-.5,1.7)}
        anchors={'pin':['Clip','cap','mean']}
        q,=studio.detail_views(plan,bounds,centers,anchors)
        self.assertEqual(q['center'],[.75,.85,.75])
        self.assertEqual(q['angles'],[20,22])
        self.assertEqual(q['name'],'Clip')
        self.assertLessEqual(q['zoom'],11)
        with self.assertRaises(ValueError):studio.detail_views(plan,bounds,{},anchors)

    def test_incompatible_viewer(self):
        import studio_transfer as studio
        for html in ('<p>empty</p>','<script>function lights(){}</script>'):
            with self.assertRaises(ValueError):studio.adapt(html)

    def test_reference_image_type(self):
        import reference_match as ref
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'preview.png'
            p.write_bytes(b'<html>Wrong reference type</html>')
            with self.assertRaises(ValueError):ref.picture(p)
        p=ROOT.parent/'docs'/'xiaoxue.png'
        self.assertTrue(ref.picture(p).startswith('data:image/png;base64,'))

if __name__=='__main__':
    unittest.main(verbosity=2)
