import unittest
from temporal_controls import build_manifests, validate_record

def fixture(n=7):
 return {"trial_id":"opaque-trial","session_id":"opaque-session","frames":[
  {"frame_id":f"asset-{i}","sha256":f"{i:064x}","source_index":i,"timestamp_ms":i*33.333} for i in range(n)]}

class TemporalControlTests(unittest.TestCase):
 def test_same_frame_multiset(self):
  p,_=build_manifests(fixture(),17); a=[x["asset"] for x in p["conditions"]["ordered"]]; b=[x["asset"] for x in p["conditions"]["shuffled"]]
  self.assertEqual(set(a),set(b)); self.assertNotEqual(a,b)
 def test_final_is_last_eligible(self):
  p,_=build_manifests(fixture(),17); self.assertEqual(p["conditions"]["final_frame_only"][0]["asset"],"asset-6")
 def test_seed_reproducible(self): self.assertEqual(build_manifests(fixture(),29),build_manifests(fixture(),29))
 def test_different_seed_changes_order(self):
  a,_=build_manifests(fixture(),3); b,_=build_manifests(fixture(),8); self.assertNotEqual(a["conditions"]["shuffled"],b["conditions"]["shuffled"])
 def test_model_view_hides_private_fields(self):
  p,_=build_manifests(fixture(),5); self.assertEqual(set(p),{"schema","trial_id","conditions","disclosure"})
  self.assertEqual(set(p["conditions"]),{"ordered","final_frame_only","shuffled"})
  self.assertTrue(all(set(x)=={"asset","sha256"} for k in p["conditions"].values() for x in k))
 def test_sealed_map_retains_alignment(self):
  p,s=build_manifests(fixture(),5); self.assertEqual(len(s["source"]),len(p["conditions"]["ordered"])); self.assertEqual(set(s["shuffled_source_indices"]),set(range(7)))
 def test_reject_duplicate_frame_ids(self):
  r=fixture(); r["frames"][1]["frame_id"]=r["frames"][0]["frame_id"]
  with self.assertRaises(ValueError): validate_record(r)
 def test_reject_duplicate_timestamps(self):
  r=fixture(); r["frames"][1]["timestamp_ms"]=0
  with self.assertRaises(ValueError): validate_record(r)
 def test_reject_short_clip(self):
  with self.assertRaises(ValueError): validate_record(fixture(1))
if __name__=="__main__": unittest.main()
