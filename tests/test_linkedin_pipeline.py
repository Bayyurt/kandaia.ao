import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_NL = ROOT / "scripts" / "newsletter"
if str(SCRIPTS_NL) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_NL))

import build_ig_pack
import build_linkedin_pack
import publish_ig
import publish_linkedin


class LinkedInPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_edition = {
            "edition": "38",
            "date": "2026-12-28",
            "date_pt": "seg 28 dez 2026",
            "window_pt": "24 – 28 dez 2026",
            "ig_hook_pt": "",
            "ig_also_pt": "",
            "li_caption_pt": "",
            "li_hook_pt": "",
            "li_also_pt": "",
            "li_doc_title_pt": "",
            "li_first_comment_pt": "",
            "stories": [
                {
                    "num": "01",
                    "tape": "b",
                    "region_pt": "Angola",
                    "title_pt": "OGE 2027 corta verba de cibersegurança em Angola",
                    "source_name": "Portal de TI",
                    "source_cap_pt": "Portal de TI · 24 dez 2026",
                    "url": "https://example.com/1",
                    "brief_pt": "Resumo da história um.",
                    "why_lines": ["Nota um."],
                    "ig_layout": "gazeta",
                },
                {
                    "num": "02",
                    "tape": "p",
                    "region_pt": "África",
                    "title_pt": "Gana investe em centro de IA e 4G rural",
                    "source_name": "DNE Africa",
                    "source_cap_pt": "DNE Africa · 27 dez 2026",
                    "url": "https://example.com/2",
                    "brief_pt": "Resumo da história dois.",
                    "why_lines": ["Nota dois."],
                    "ig_layout": "cartaz",
                },
                {
                    "num": "03",
                    "tape": "y",
                    "region_pt": "Mundo",
                    "title_pt": "China debate lei de IA",
                    "source_name": "Zaobao",
                    "source_cap_pt": "Zaobao · 28 dez 2026",
                    "url": "https://example.com/3",
                    "brief_pt": "Resumo três.",
                    "why_lines": ["Nota três."],
                    "ig_layout": "blueprint",
                },
                {
                    "num": "04",
                    "tape": "b",
                    "region_pt": "Mundo",
                    "title_pt": "DeepMind reforça limites em criptografia",
                    "source_name": "DeepMind",
                    "source_cap_pt": "DeepMind · 27 dez 2026",
                    "url": "https://example.com/4",
                    "brief_pt": "Resumo quatro.",
                    "why_lines": ["Nota quatro."],
                    "ig_layout": "frontpage",
                },
                {
                    "num": "05",
                    "tape": "p",
                    "region_pt": "Mundo",
                    "title_pt": "Ataques visam pagamentos digitais",
                    "source_name": "AA",
                    "source_cap_pt": "AA · 27 dez 2026",
                    "url": "https://example.com/5",
                    "brief_pt": "Resumo cinco.",
                    "why_lines": ["Nota cinco."],
                    "ig_layout": "cartaz",
                },
                {
                    "num": "06",
                    "tape": "y",
                    "region_pt": "Mundo",
                    "title_pt": "Agentes reescrevem galeria de fotos",
                    "source_name": "Windows Latest",
                    "source_cap_pt": "Windows Latest · 27 dez 2026",
                    "url": "https://example.com/6",
                    "brief_pt": "Resumo seis.",
                    "why_lines": ["Nota seis."],
                    "ig_layout": "gazeta",
                },
            ],
        }

    def test_build_linkedin_doc_title_default_and_override(self) -> None:
        self.assertEqual(
            build_linkedin_pack.build_linkedin_doc_title(self.sample_edition),
            "AI Newsletter by Kanda IA · Ed. 38 (28 Dez 2026)",
        )
        custom = dict(self.sample_edition, li_doc_title_pt="Título Custom Ed. 38")
        self.assertEqual(
            build_linkedin_pack.build_linkedin_doc_title(custom),
            "Título Custom Ed. 38",
        )

    def test_build_linkedin_caption_default_and_no_hook_repeat(self) -> None:
        cap = build_linkedin_pack.build_linkedin_caption(self.sample_edition)
        self.assertIn("OGE 2027 corta verba de cibersegurança em Angola.", cap)
        self.assertNotIn("→ Angola: OGE 2027", cap)
        self.assertIn("→ África: Gana investe em centro de IA e 4G rural", cap)
        self.assertIn("→ China debate lei de IA", cap)
        self.assertIn("E mais 1 história no carrossel abaixo.", cap)
        self.assertIn("https://kandaia.ao/newsletter/2026-12-28/", cap)
        self.assertNotIn("link na bio", cap.lower())
        self.assertNotIn("kandaia.ao/ig", cap.lower())
        self.assertNotIn("@kandaia.ao", cap.lower())
        self.assertNotIn("[Mundo]", cap)
        self.assertIn("#KandaIA #IAemAngola #IAparaTodos", cap)

    def test_build_linkedin_caption_with_custom_hook(self) -> None:
        ed = dict(self.sample_edition, li_hook_pt="Semana forte para cibersegurança e redes em África")
        cap = build_linkedin_pack.build_linkedin_caption(ed)
        self.assertTrue(cap.startswith("Semana forte para cibersegurança e redes em África.\n"))
        self.assertIn("→ Angola: OGE 2027 corta verba de cibersegurança em Angola", cap)
        self.assertIn("→ África: Gana investe em centro de IA e 4G rural", cap)

    def test_carousel_channel_isolation(self) -> None:
        fonts = ""
        build_ig_pack.assign_story_layouts(self.sample_edition["stories"])
        cover_ig = build_ig_pack.render_carousel_cover_html(self.sample_edition, fonts, channel="ig")
        cover_li = build_ig_pack.render_carousel_cover_html(self.sample_edition, fonts, channel="linkedin")
        self.assertIn("@kandaia.ao · kandaia.ao/ig", cover_ig)
        self.assertNotIn("linkedin.com/company/kandaia", cover_ig)
        self.assertIn("linkedin.com/company/kandaia · kandaia.ao", cover_li)
        self.assertNotIn("@kandaia.ao", cover_li)

        for idx, story in enumerate(self.sample_edition["stories"][:4], 2):
            s_ig = build_ig_pack.render_carousel_story_html(self.sample_edition, story, idx, 8, fonts, channel="ig")
            s_li = build_ig_pack.render_carousel_story_html(self.sample_edition, story, idx, 8, fonts, channel="linkedin")
            self.assertIn("kandaia.ao/ig", s_ig)
            self.assertNotIn("linkedin.com/company/kandaia", s_ig)
            self.assertIn("linkedin.com/company/kandaia", s_li)
            self.assertNotIn("@kandaia.ao", s_li)
            self.assertNotIn("kandaia.ao/ig", s_li)

        cta_ig = build_ig_pack.render_carousel_cta_html(self.sample_edition, fonts, channel="ig")
        cta_li = build_ig_pack.render_carousel_cta_html(self.sample_edition, fonts, channel="linkedin")
        self.assertIn("kandaia.ao/ig", cta_ig)
        self.assertIn("LINK NA BIO · @KANDAIA.AO", cta_ig)
        self.assertIn("kandaia.ao/newsletter", cta_li)
        self.assertIn("LINK NO POST · SEGUE A PÁGINA NO LINKEDIN", cta_li)
        self.assertIn("linkedin.com/company/kandaia", cta_li)
        self.assertNotIn("kandaia.ao/ig", cta_li)
        self.assertNotIn("LINK NA BIO", cta_li)

    def test_build_linkedin_post_input_modes(self) -> None:
        pdf_payload = publish_linkedin.build_linkedin_post_input(
            channel_id="ch-1",
            text="Post text",
            mode="draft",
            document_asset=("asset-pdf-1", "AI Newsletter Ed. 38"),
            first_comment="Fontes no post.",
        )
        self.assertEqual(pdf_payload["channelId"], "ch-1")
        self.assertEqual(pdf_payload["schedulingType"], "automatic")
        self.assertEqual(pdf_payload["mode"], "addToQueue")
        self.assertTrue(pdf_payload["saveToDraft"])
        self.assertFalse(pdf_payload["needsApproval"])
        self.assertEqual(pdf_payload["assets"], [{"document": {"id": "asset-pdf-1", "title": "AI Newsletter Ed. 38"}}])
        self.assertEqual(pdf_payload["metadata"], {"linkedin": {"firstComment": "Fontes no post."}})

        now_img_payload = publish_linkedin.build_linkedin_post_input(
            channel_id="ch-1",
            text="Post text",
            mode="now",
            image_asset_ids=["img-1", "img-2"],
        )
        self.assertEqual(now_img_payload["mode"], "shareNow")
        self.assertFalse(now_img_payload["saveToDraft"])
        self.assertEqual(now_img_payload["assets"], [{"image": {"id": "img-1"}}, {"image": {"id": "img-2"}}])
        self.assertNotIn("metadata", now_img_payload)

        text_payload = publish_linkedin.build_linkedin_post_input(
            channel_id="ch-1",
            text="Text only",
            mode="queue",
        )
        self.assertEqual(text_payload["assets"], [])
        self.assertEqual(text_payload["mode"], "addToQueue")
        self.assertFalse(text_payload["saveToDraft"])

    def test_pdf_mime_mapping(self) -> None:
        self.assertEqual(publish_ig.MIME_BY_EXT["pdf"], "application/pdf")
        self.assertEqual(publish_ig.MIME_BY_EXT["png"], "image/png")
        self.assertEqual(publish_ig.MIME_BY_EXT["jpg"], "image/jpeg")

    def test_smoke_build_no_render(self) -> None:
        example_json = SCRIPTS_NL / "example_edition.json"
        edition = build_ig_pack.load_from_json(example_json)
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "li-pack"
            rc = build_linkedin_pack.render_linkedin_pack(edition, out_dir, no_render=True, no_fetch=True)
            self.assertEqual(rc, 0)
            self.assertTrue((out_dir / "caption.txt").is_file())
            self.assertTrue((out_dir / "meta.json").is_file())
            self.assertTrue((out_dir / "index.html").is_file())
            self.assertTrue((out_dir / "preview.html").is_file())
            self.assertFalse((out_dir / "media").exists())
            meta = json.loads((out_dir / "meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["channel"], "linkedin")
            self.assertEqual(meta["slide_count"], 4)
            self.assertIn("noindex", (out_dir / "index.html").read_text(encoding="utf-8"))

    def test_wait_for_asset_ready_connection_polling(self) -> None:
        from unittest.mock import patch

        responses = [
            {"assets": {"edges": [{"node": {"id": "a1", "status": "processing"}}]}},
            {"assets": {"edges": [{"node": {"id": "a1", "status": "ready"}}]}},
        ]
        with (
            patch.object(publish_ig, "buffer_gql", side_effect=responses) as mock_gql,
            patch.object(publish_ig.time, "sleep") as mock_sleep,
        ):
            status = publish_ig.wait_for_asset_ready("tok", "org1", "a1", max_polls=5, interval=0.1)
        self.assertEqual(status, "ready")
        self.assertEqual(mock_gql.call_count, 2)
        self.assertEqual(mock_sleep.call_count, 1)

    def test_wait_for_asset_ready_raises_on_failed(self) -> None:
        from unittest.mock import patch

        failed = {"assets": {"edges": [{"node": {"id": "a1", "status": "failed"}}]}}
        with (
            patch.object(publish_ig, "buffer_gql", return_value=failed),
            patch.object(publish_ig.time, "sleep"),
        ):
            with self.assertRaises(RuntimeError):
                publish_ig.wait_for_asset_ready("tok", "org1", "a1", max_polls=3, interval=0.1)


if __name__ == "__main__":
    unittest.main()
