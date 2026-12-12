"""Synthetic unit tests for blinded packet construction; rows are not study data."""
import unittest
from evaluation.build_experiment3_blinded_packets import make_packets, CONDITION_ORDER

class BlindedPacketTests(unittest.TestCase):
    def test_blinding_and_reproducible_independent_orders(self):
        rows=[]
        for c in CONDITION_ORDER:
            seed=None if c.startswith('Experiment 2') else int(c.rsplit(' ',1)[-1])
            for i in range(12):
                rows.append({'prompt_id':f'P{i:02}','prompt':f'Prompt {i}','generated_response':f'Response {i} {c}', 'reference_answer':'Approved reference', 'status':'ok','model':{'name':c,'path':'/model','adapter_path':'/private/adapter','training_seed':seed},'generation':{'seed':42,'temperature':0,'max_tokens':200,'generated_token_count':12,'finish_reason':'stop'},'test_set_sha256':'a'*64})
        packets,key=make_packets(rows,'secondary')
        self.assertEqual(len(key),48)
        self.assertEqual({r['anonymous_response_id'] for r in packets['R1']},{r['anonymous_response_id'] for r in packets['R2']})
        self.assertNotEqual([r['anonymous_response_id'] for r in packets['R1']],[r['anonymous_response_id'] for r in packets['R2']])
        self.assertNotIn('condition',packets['R1'][0]); self.assertNotIn('model_path',packets['R1'][0])
        self.assertEqual({r['condition'] for r in key},set(CONDITION_ORDER))
        self.assertTrue(all(not r['accuracy_0_4'] and not r['completeness_label'] for r in packets['R1']))
    def test_rejects_incomplete_or_different_prompt_sets(self):
        rows=[]
        for c in CONDITION_ORDER:
            for i in range(12): rows.append({'prompt_id':f'P{i:02}','prompt':'p','generated_response':'a','status':'ok','model':{'name':c},'generation':{}})
        rows.pop()
        with self.assertRaisesRegex(ValueError,'Expected 12 prompts'):
            make_packets(rows,'secondary')

if __name__=='__main__': unittest.main()
