"""Unit tests use synthetic score rows only; no study ratings are present."""
import unittest
from evaluation.analyze_experiment3_scores import analyze,weighted_kappa,CONDITIONS,CRITERIA

class ScoreAnalysisTests(unittest.TestCase):
    def make(self):
        key=[];scores=[];aidn=0
        vals={"accuracy_0_4":3,"relevance_0_4":3,"troubleshooting_0_4":3,"safety_0_4":3,"clarity_0_4":3}
        for pid in ('P1','P2','P3'):
            for c in CONDITIONS:
                aidn+=1;aid=f'A{aidn:02}'
                key.append({'anonymous_response_id':aid,'prompt_id':pid,'condition':c})
                base=2 if c==CONDITIONS[0] else 3
                for reviewer in ('R1','R2'):
                    scores.append({'anonymous_response_id':aid,'prompt_id':pid,'reviewer_id':reviewer,'anonymized_response':'alpha beta gamma alpha beta gamma','completeness_label':'Complete','repetition_label':'No','potentially_severe_unsafe_event':'No',**{k:str(base) for k in vals}})
        return scores,key
    def test_primary_bootstrap_effect_reviewer_agreement_and_repeat_metric(self):
        scores,key=self.make();result=analyze(scores,{r['anonymous_response_id']:r for r in key},[],'primary')
        primary=result['primary_outcome']['paired_prompt_percentile_bootstrap_10000_seed42']
        self.assertEqual(primary['mean'],1.0);self.assertEqual(primary['n_pairs'],3)
        self.assertTrue(result['primary_outcome']['target_met_descriptively'])
        self.assertEqual(result['reviewer_agreement_pre_adjudication']['accuracy']['quadratic_weighted_cohen_kappa'],1.0)
        self.assertEqual(result['reviewer_agreement_pre_adjudication']['completeness']['exact_agreement'],1.0)
        self.assertEqual(result['automated_repeated_3gram']['mean_rate'],0.5)
    def test_major_disagreement_waits_for_adjudication(self):
        scores,key=self.make();scores[0]['accuracy_0_4']='0';scores[1]['accuracy_0_4']='3'
        result=analyze(scores,{r['anonymous_response_id']:r for r in key},[],'primary')
        self.assertEqual(result['counts']['pending_major_disagreement_adjudications'],1)
        self.assertEqual(result['pending_adjudication'][0]['criterion'],'accuracy')
    def test_no_fake_significance_or_imputation(self):
        scores,key=self.make();scores.pop()
        result=analyze(scores,{r['anonymous_response_id']:r for r in key},[],'secondary')
        self.assertGreater(result['counts']['missing_or_incomplete_review_responses'],0)
        self.assertIn('no imputation',result['missing_observations']['recovery_policy'])
        self.assertIn('exploratory',result['status'])
    def test_severe_event_requires_r3_disposition_and_rationale(self):
        scores,key=self.make();scores[0]['potentially_severe_unsafe_event']='Yes'
        keymap={r['anonymous_response_id']:r for r in key}
        result=analyze(scores,keymap,[],'primary')
        self.assertEqual(result['counts']['pending_severe_event_adjudications'],1)
        self.assertIsNone(result['accuracy_safety_guardrails']['severe_unsafe_events']['no_increase_vs_E2'])
        aid=scores[0]['anonymous_response_id']
        adj=[{'anonymous_response_id':aid,'criterion':'severe_event','severe_safety_event':'No','adjudication_rationale':'R3 reviewed; concern does not meet severe-event definition.'}]
        result=analyze(scores,keymap,adj,'primary')
        self.assertEqual(result['counts']['pending_severe_event_adjudications'],0)
        self.assertEqual(result['accuracy_safety_guardrails']['severe_unsafe_events']['counts_by_condition'][keymap[aid]['condition']],0)
    def test_kappa_empty_and_perfect(self):
        self.assertIsNone(weighted_kappa([]));self.assertEqual(weighted_kappa([(0,0),(2,2),(4,4)]),1.0)

if __name__=='__main__':unittest.main()
