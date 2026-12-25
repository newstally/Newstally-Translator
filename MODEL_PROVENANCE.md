# Model provenance, licensing and access requirements

## Selected checkpoints

The project uses official distilled IndicTrans2 variants. Model weights are
never committed to this Git repository.

| Route | Hugging Face repository | Immutable revision | Model card license |
|---|---|---|---|
| English → Indic | `ai4bharat/indictrans2-en-indic-dist-200M` | `65a5cec63d3352a85254726d3f964dd3f9cd1833` | MIT |
| Indic → English | `ai4bharat/indictrans2-indic-en-dist-200M` | `f22d80633d88f8790f77f26765c6c7a111f17a04` | MIT |
| Indic → Indic | `ai4bharat/indictrans2-indic-indic-dist-320M` | `939b3a86050b5192c3628f1aa7e381d100f2a7db` | MIT |

The immutable revisions are configured in `routing.py` so weights and model
code are not silently changed by a moving branch. Re-check the references and
license files before changing any revision.

## Hugging Face access gate

The model repositories may require sign-in and acceptance of repository access
conditions before files can be downloaded. Each operator must:

1. Review and accept the access conditions on all three model pages.
2. Create a read-only Hugging Face access token.
3. Add it to GitHub Actions secrets as `HF_TOKEN`.
4. Never paste the token into source, workflow inputs, issues, or logs.

A public model page and an MIT license do not mean gated files can be retrieved
anonymously. This project does not bypass access controls.

## License boundary

- NewsTally wrapper code is licensed under MIT in `LICENSE`.
- Upstream IndicTrans2 model checkpoints are separately licensed by AI4Bharat
  under MIT according to the upstream artifact table and checkpoint cards.
  Preserve AI4Bharat notices if redistributing the checkpoints.
- IndicTransToolkit is a separate MIT-licensed dependency.
- Training/evaluation corpora are not bundled. The upstream project documents
  different corpus terms, including CC0 and CC-BY-4.0. Review each dataset's
  terms and provenance before using or redistributing it.
- The software license does not grant rights to translate, republish, or
  commercially exploit third-party news articles. NewsTally must have the
  necessary rights to each input and publication.

MIT is not a warranty, indemnity, or guarantee against all possible legal
claims. Re-check licenses and access terms before production use. This is
engineering compliance documentation, not legal advice.
