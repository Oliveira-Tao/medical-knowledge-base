import unittest

from langchain_core.documents import Document

from knowledge_base import reciprocal_rank_fusion, safe_upload_name


class RetrievalTests(unittest.TestCase):
    def test_upload_name_discards_client_paths_on_all_platforms(self):
        self.assertEqual(safe_upload_name("../../secrets/report.pdf"), "report.pdf")
        self.assertEqual(safe_upload_name(r"C:\Users\name\report.pdf"), "report.pdf")

    def test_hybrid_fusion_rewards_documents_found_by_both_retrievers(self):
        shared = Document(page_content="EDTA 抗凝全血应轻柔混匀", metadata={"source": "sop.pdf"})
        semantic_only = Document(page_content="检验项目说明", metadata={"source": "catalog.pdf"})
        lexical_only = Document(page_content="EDTA 采血管要求", metadata={"source": "guide.pdf"})

        results = reciprocal_rank_fusion(
            [[semantic_only, shared], [lexical_only, shared]],
            limit=3,
        )

        self.assertEqual(results[0].page_content, shared.page_content)
        self.assertEqual(len(results), 3)


if __name__ == "__main__":
    unittest.main()
