import unittest
import subprocess
from runner import COMPILER
import sys
import tempfile
from pathlib import Path
from miniusd.lexer import lex
from miniusd.parser import parse
from miniusd.ast import Location, Value, UNAUTHORED
from miniusd.stage import Stage, ComposedPrim, ComposedProperty
from miniusd.writer import flatten
from miniusd.errors import CompileError

ROOT=Path(__file__).resolve().parents[1]
H='#usda 1.0\n'

def tree(text): return parse(lex(text,'test.usda'),'test.usda')

class FrontendTests(unittest.TestCase):
    def test_easy(self):
        ts=lex(H+'def Sphere "Ball" { double radius = 2.0 }')
        self.assertEqual((ts[1].kind,ts[1].line,ts[1].col),('KW_DEF',2,1))
        self.assertEqual(tree(H+'def Sphere "Ball" { double radius = 2.0 }').prims[0].props[0].value.data,2.0)
    def test_medium(self):
        p=ROOT/'examples/scene.usda'; a=tree(p.read_text())
        ball=a.prims[0].children[0]
        self.assertEqual(ball.meta[0].value.target,'/Ball')
        self.assertEqual(ball.variant_sets[0].variants[1].body.props[0].value.data,4.0)
        self.assertEqual(ball.props[1].target,'/World/Mat')
    def test_types_and_arrays(self):
        a=tree(H+'def Xform "A" { uniform bool active = true float3[] points = [(1,-2,3e1)] double empty rel material:binding }')
        self.assertTrue(a.prims[0].props[0].value.data)
        self.assertEqual(a.prims[0].props[1].value.data[0].data[2].data,30.)
        self.assertIs(a.prims[0].props[2].value,UNAUTHORED)
    def test_duplicate_entries_preserved_for_semantic(self):
        a=tree(H+'def Xform "A" { double x = 1 double x = 2 }')
        self.assertEqual(len(a.prims[0].props),2)
    def test_lex_errors(self):
        for code,source in [('LEX001','?'),('LEX002','"oops'),('LEX003','@oops'),('LEX004','</oops'),('LEX005','2.0.1')]:
            with self.subTest(code=code),self.assertRaises(CompileError) as e: lex(H+source,'bad.usda')
            self.assertEqual(e.exception.code,code)
            self.assertEqual((e.exception.line,e.exception.col),(2,1))
    def test_parse_errors(self):
        for code,source in [('PAR001',H+'def 4'),('PAR002',H+'def Sphere "B" {'),('PAR003',''),('PAR001',H+'def Sphere "B" { double x = 1e999 }')]:
            with self.subTest(code=code),self.assertRaises(CompileError) as e: tree(source)
            self.assertEqual(e.exception.code,code)
    def test_writer_mock_stage(self):
        loc=Location('scene.usda',1,1)
        def prop(name,ty,v,kind='attribute'):
            return ComposedProperty(name,kind,ty,v,False,'scene.usda','local',loc)
        ball=ComposedPrim('/World/Ball','def','Sphere',{
            'radius':prop('radius','double',Value('number',3.,'3.0',loc)),
            'material:binding':prop('material:binding',None,'/World/Mat','relationship')},[])
        stage=Stage('/World',[ComposedPrim('/World','def','Xform',{},[ball,ComposedPrim('/World/Mat','def','Material',{},[])])])
        out=flatten(stage); a=tree(out)
        self.assertEqual(a.prims[0].children[0].props[1].target,'/World/Mat')
        self.assertIn('double radius = 3.0',out)
        self.assertNotIn('references',out)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            for phase,src,code in [('lex',H,0),('parse',H,0),('ir','',2),('ir','???',2),('parse',H+'def Sphere "B" {',2)]:
                p=Path(d)/'input.src'; p.write_text(src)
                r=subprocess.run([*COMPILER,'--phase',phase,str(p)],capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stderr)
                if code==2: self.assertIn('error[',r.stderr); self.assertNotIn('Traceback',r.stderr)
            r=subprocess.run([*COMPILER,'--phase','parse',str(Path(d)/'missing.src')],capture_output=True,text=True)
            self.assertEqual(r.returncode,2); self.assertIn('IO001',r.stderr)
    def test_deep_nesting(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'deep.src'; p.write_text(H+'def Xform "A" {'*1500+'}'*1500)
            r=subprocess.run([*COMPILER,'--phase','parse',str(p)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2); self.assertIn('PAR004',r.stderr)

if __name__=='__main__': unittest.main()
