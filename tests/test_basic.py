import unittest

from agentffm.tools.extraction_io import parse_fasta_to_sequence, validate_extraction_payload


class TestBasic(unittest.TestCase):
    def test_parse_fasta_to_sequence(self):
        fasta = ">sp|P10415|BCL2_HUMAN\nMAHAG\nRTGYD\n"
        self.assertEqual(parse_fasta_to_sequence(fasta), "MAHAGRTGYD")

    def test_validate_extraction_payload(self):
        report = validate_extraction_payload(
            {
                "protein": "BCL-2",
                "uniprot_id": "P10415",
                "fasta": "MAHAG",
                "SMILES": "CCO",
            }
        )
        self.assertTrue(report["ok"])


if __name__ == "__main__":
    unittest.main()
