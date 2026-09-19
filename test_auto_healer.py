import unittest
from auto_healer import AutoHealer
from proposals_store import ProposalStore

class TestAutoHealer(unittest.TestCase):
    def setUp(self):
        self.healer = AutoHealer()
        self.store = ProposalStore()

    def test_inspect_and_heal(self):
        # Trigger heal
        res = self.healer.heal()
        self.assertIn(res['status'], ('success', 'noop'))
        self.assertIn('created_count', res)

    def test_execute_healing_policy(self):
        # Submit a draft
        p = self.store.submit(
            agent_id="test-agent",
            proposal_type="self_healing",
            title="Test unapproved proposal",
            description="Testing policy gate",
            payload={"actions": ["test action"]}
        )
        p_id = p["id"]
        # Executing before approval should be rejected by policy
        rej = self.healer.execute_healing_sandbox(p_id)
        self.assertEqual(rej["status"], "rejected_by_policy")

        # Now approve it
        self.store.adjudicate(p_id, "approved", "Approved for testing", adjudicator="Principal")
        ok = self.healer.execute_healing_sandbox(p_id)
        self.assertEqual(ok["status"], "executed")
        self.assertEqual(ok["proposal_id"], p_id)

if __name__ == '__main__':
    unittest.main()
