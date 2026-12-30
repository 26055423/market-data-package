"""Collaboration references and portable overlays; all fixtures are synthetic."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
import mdp
from mdp.collaboration import NAME, SCHEMA, VERSION
from jsonschema import Draft202012Validator

BASE = Path(__file__).resolve().parents[1]/"examples"

class Collaboration(unittest.TestCase):
 def setUp(self):
  self.p=json.loads((BASE/"collaboration.json").read_text())
  self.data=self.p["modules"][NAME]["data"]
 def test_roundtrip_default_overlay_and_old_projection(self):
  Draft202012Validator.check_schema(SCHEMA)
  report=mdp.validate(self.p)
  self.assertNotIn(NAME,report['unsupported'])
  restored,_=mdp.loads(mdp.dumps(self.p,{}))
  self.assertEqual(restored,self.p)
  base=mdp.project(self.p,'lesson',6000)
  overlay=mdp.project_collaboration(self.p,'lesson',6000)
  self.assertEqual(set(base['drawings']),set(overlay['drawings']))
  self.assertEqual(overlay['drawings']['line-m5']['author_id'],'a')
  hidden=mdp.project_collaboration(self.p,'lesson',6000,hidden_layers=['layer-a'])
  self.assertEqual(set(hidden['drawings']),{'line-h1'})
  self.assertEqual(base['cells'],hidden['cells'])
  self.assertEqual(set(mdp.project_collaboration(self.p,'lesson',6000)['drawings']),set(base['drawings']))
 def test_wrong_scene_and_missing_references_rejected(self):
  for field,value in [('drawing_id','ghost'),('layer_id','ghost')]:
   p=deepcopy(self.p);p['modules'][NAME]['data']['drawing_bindings'][0][field]=value
   with self.assertRaises(ValueError):mdp.validate(p)
  scene=deepcopy(mdp.items(self.p,'scenes')[0]);scene['id']='other'
  scene['active_cell']='other-'+scene['active_cell']
  scene['layout']['rects']={'other-'+k:v for k,v in scene['layout']['rects'].items()}
  for cell in scene['cells']:cell['id']='other-'+cell['id']
  mdp.items(self.p,'scenes').append(scene)
  self.data['layers'][0]['scene_id']='other'
  with self.assertRaisesRegex(ValueError,'crosses scenes'):mdp.validate(self.p)
 def test_duplicate_author_layer_and_attribution(self):
  for key in ('authors','layers','drawing_bindings'):
   p=deepcopy(self.p);p['modules'][NAME]['data'][key].append(deepcopy(p['modules'][NAME]['data'][key][0]))
   with self.assertRaises(ValueError):mdp.validate(p)
 def test_unknown_optional_version_is_retained_but_not_understood(self):
  self.p['modules'][NAME]['version']='9.0.0'
  self.assertIn(NAME,mdp.validate(self.p)['unsupported'])
  restored,_=mdp.loads(mdp.dumps(self.p,{}));self.assertEqual(restored['modules'][NAME],self.p['modules'][NAME])
  self.p['modules'][NAME]['required']=True
  with self.assertRaises(ValueError):mdp.validate(self.p)
 def test_delete_keeps_attribution_without_resurrecting_drawing(self):
  r=mdp.items(self.p,'recordings')[0]
  r['events'].append(dict(type='drawing.delete',at_ms=19000,seq=99,payload={'id':'line-m5','cell_id':'m5'}))
  mdp.validate(self.p)
  self.assertNotIn('line-m5',mdp.project_collaboration(self.p,'lesson',19000)['drawings'])
  self.assertIn('line-m5',{b['drawing_id'] for b in self.data['drawing_bindings']})
 def add_voices(self):
  r=mdp.items(self.p,'recordings')[0]
  self.p['modules']['mdp.media']=dict(version='0.3.0',required=False,data={'items':[
   dict(id=key,delivery='embedded',mime='audio/wav',resource_key=key,duration_ms=1000) for key in ('host-audio','a-audio')]})
  r['asset_ids']=['host-audio','a-audio']
  r['tracks']=[dict(id='mixed-voice',role='voice',clips=[dict(asset_id=key,range_ms=[0,1000],in_ms=0) for key in r['asset_ids']])]
  r['defaults']={'voice':'mixed-voice'}
  self.data['voice_bindings']=[dict(recording_id=r['id'],track_id='mixed-voice',asset_id=key,author_id=author) for key,author in [('host-audio','host'),('a-audio','a')]]
 def test_overlapping_speakers_mute_independently(self):
  self.add_voices()
  both=mdp.project_collaboration(self.p,'lesson',500)
  self.assertEqual({v['author_id'] for v in both['voices']},{'host','a'})
  one=mdp.project_collaboration(self.p,'lesson',500,muted_authors=['a'])
  self.assertEqual([v['asset_id'] for v in one['voices']],['host-audio'])
  self.assertEqual(one['voices'][0]['offset_ms'],500)
  self.data['voice_bindings'][0]['track_id']='ghost'
  with self.assertRaises(ValueError):mdp.validate(self.p)
 def test_editions_preserve_only_reachable_voice_attribution(self):
  self.add_voices()
  second=deepcopy(mdp.items(self.p,'recordings')[0]);second['id']='other-recording';second['tracks'][0]['id']='other-voice';second['defaults']['voice']='other-voice'
  mdp.items(self.p,'recordings').append(second)
  self.data['voice_bindings'].append(dict(recording_id='other-recording',track_id='other-voice',asset_id='host-audio',author_id='host'))
  selected,_=mdp.edition(self.p,{'host-audio':b'synthetic','a-audio':b'synthetic'},keep=['lesson'])
  data=selected['modules'][NAME]['data']
  self.assertEqual(len(data['voice_bindings']),2)
  self.assertEqual(data['drawing_bindings'],self.data['drawing_bindings'])
  self.assertEqual(selected['modules'][NAME]['version'],VERSION)

if __name__=='__main__':unittest.main()
