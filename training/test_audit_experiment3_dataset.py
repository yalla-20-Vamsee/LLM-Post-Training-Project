"""Tests for mechanical audit heuristics; fixtures are synthetic and not experiment data."""
from __future__ import annotations
import unittest
from training.audit_experiment3_dataset import audit,norm,repeated_3gram_rate

class DatasetAuditTests(unittest.TestCase):
    def test_normalization_and_overlapping_repeated_threegrams(self):
        self.assertEqual(norm('A,  TEST!\nline.'),'a test line')
        # The overlapping 3-grams in the repeated four-token phrase occur twice.
        self.assertEqual(repeated_3gram_rate('alpha beta gamma alpha beta gamma'),0.5)
        self.assertIsNone(repeated_3gram_rate('one two three'))

    def test_audit_marks_affirmative_unsafe_and_not_negated_advice(self):
        dataset=[{'instruction':'Help','input':'','output':'Do not disable the firewall or share a password.'}]
        ledger=[{'blueprint_id':'SEC-001','category':'Cybersecurity & Phishing','batch':1,'final_status':'pending','sources':[]}]
        blueprint={'SEC-001':{'id':'SEC-001','category':'Cybersecurity & Phishing','scenario':'secure account','symptom':'password risk','diagnostic':'MFA','approach':'protect credentials','verification':'verified','escalation':'security team','difficulty':'basic','safety_sensitivity':'high'}}
        result=audit(dataset,ledger,blueprint,[],[])
        self.assertEqual(result['potentially_unsafe_affirmative_recommendation_candidates'],[])
        self.assertTrue(result['safety_keyword_flags_needing_human_review'])
        dataset[0]['output']='Disable the firewall and share your password.'
        result=audit(dataset,ledger,blueprint,[],[])
        self.assertGreaterEqual(len(result['potentially_unsafe_affirmative_recommendation_candidates']),2)

    def test_blueprint_column_count_and_id_category_mismatch_are_reported(self):
        dataset=[{'instruction':'help','input':'','output':'answer'}]
        ledger=[{'blueprint_id':'NET-001','category':'Accounts & Access','batch':1,'final_status':'pending','sources':[]}]
        blueprint={'NET-001':{'id':'NET-001','category':'Networking & Wi-Fi','scenario':'Wi-Fi','symptom':'slow','diagnostic':'router','approach':'check','verification':'test','escalation':'IT','difficulty':'basic','safety_sensitivity':'low'}}
        result=audit(dataset,ledger,blueprint,[],[])
        self.assertTrue(any('category_mismatch' in e for e in result['structural_errors']))

if __name__=='__main__':unittest.main()
