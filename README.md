# FairSpeech

**Measuring and Mitigating ASR (Automatic Speech Recognition) Bias Propagation in AI-Based Interview Feedback for Non-Native Speakers**

FairSpeech investigates how errors made by automatic speech recognition (ASR) systems can lead to incorrect or unfair feedback for speakers with different accents (RQ1). It also evaluates approaches for reducing ASR-induced false feedback, including a confidence-threshold baseline and trained feedback-gate models (RQ2). The project uses the Edinburgh International Accents of English Corpus (EdAcc) and includes a Streamlit application for interview practice.

Repository: <https://github.com/fairspeech-tsi/fairspeech>

Proposal and plan: see [`docs/proposal/`](docs/proposal/).

## Team

| Member | Name | Role |
|---|---|---|
| A | Jaswanth Maradani | Data & Statistics lead |
| B | Sanjay Eshwaradurai Vasantthisri | ASR lead |
| C | Dize Demirtas | Feedback & App lead |
| D | Okojie Juliet | Project Management & Documentation lead |

## Repository structure

```
fairspeech/
├── data/                # Project data; not committed, except data/mock/
│   ├── raw/             # EdAcc source data
│   ├── interim/         # Intermediate data and segment tables
│   ├── processed/       # ASR outputs, feedback records and labels
│   └── mock/            # Hand-written example files for tests and the app
├── docs/                # Shared formats, minutes, MO2, proposal and project plan
├── schemas/             # JSON schema for the feedback format
├── notebooks/           # A: data preparation (01–05) and RQ1/RQ2 analysis (07–09); B: ASR and gate Colab template
├── scripts/             # C: run feedback on all segments, compute metrics, apply gate decisions
├── outputs/             # Figures and result tables; not committed
├── src/
│   ├── data/            # A: EdAcc loading, cleaning and segmentation
│   ├── asr/             # B: Whisper, CrisperWhisper, Vosk and WER utilities
│   ├── gate/            # B: Gate features, confidence-threshold baseline and model utilities
│   ├── feedback/        # C: Grammar, fluency, filler, alignment and feedback metrics
│   └── app/             # C: Streamlit application
└── tests/
```

## Setup

The following steps set up the Python environment and launch the Streamlit application.

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
streamlit run src/app/streamlit_app.py
```

The test command runs the project tests, including the mock feedback examples. LanguageTool requires Java 17 or later.

The ASR and gate experiments were run locally with the code in `src/asr/` and `src/gate/`. Their additional dependencies are listed in `requirements-asr.txt` and can be installed with `pip install -r requirements-asr.txt`. The Colab notebook `notebooks/asr_and_gate_colab.ipynb` is a template of this workflow; it was not used to produce the final results.

The research workflow and the Streamlit application are separate. The research experiments use the three evaluated ASR systems, while the application uses Whisper and the confidence-threshold baseline.

**macOS:** LightGBM, used in the research gate work, requires OpenMP. Install [Homebrew](https://brew.sh) and run `brew install libomp`. Without this dependency, `tests/test_gate.py` may fail to import. To run the other tests, use `pytest --ignore=tests/test_gate.py`.

The application has been tested on macOS using the project requirements. Other environments, including Chromebook/Linux configurations, have not been fully verified.

## Data source and licence

This project uses the **Edinburgh International Accents of English Corpus (EdAcc)**, released by the University of Edinburgh under the Creative Commons Attribution-ShareAlike 4.0 International licence ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). The project accessed the corpus through [Hugging Face (`edinburghcstr/edacc`)](https://huggingface.co/datasets/edinburghcstr/edacc).

Please cite the corpus research paper:

> Sanabria, R., Bogoychev, N., Markl, N., Carmantini, A., Klejch, O. and Bell, P. (2023) 'The Edinburgh International Accents of English Corpus: Towards the Democratization of English ASR', in *Proceedings of ICASSP 2023*. arXiv:2303.18110.

Dataset reference:

> Bell, P., Klejch, O., Carmantini, A., Markl, N., Bogoychev, N. and Sanabria Teixidor, R. (2025) *The Edinburgh International Accents of English Corpus*. Edinburgh DataShare. <https://doi.org/10.7488/ds/7914>

### What this repository contains

- **Current data files:** The current repository version does not contain the EdAcc audio or final project dataset tables. The `data/raw`, `data/interim` and `data/processed` folders are git-ignored. Working project data are stored separately in a restricted team folder.
- **Mock data:** Files in `data/mock/` contain hand-written example sentences. They are not real EdAcc participant data.
- **Earlier repository history:** Earlier commits include EdAcc-derived transcripts, pseudonymous speaker codes and accent labels. Removing files from the latest version does not remove them from Git history. Member B's public fork and its releases, which also contained project data, have been deleted. The data in this repository's own history are a separate issue that the team is still reviewing.

The EdAcc source is distributed under CC BY-SA 4.0 and should be acknowledged as described above. However, the licence alone does not confirm participant consent or resolve all data-protection requirements. These matters are being considered separately in the project's data-management documentation.

## Portfolio contents

This table provides an overview of the main project materials and their contributors.

| Item | Description | Contributor(s) |
|---|---|---|
| [Contributing guide](CONTRIBUTING.md) | Branch rules, review rotation and commit conventions | C |
| [Data contracts](docs/data_contracts.md) | Segment table and feedback JSON formats; metric definitions | A (segment table), C (feedback JSON); metrics A and C |
| [Proposal and plan](docs/proposal/) | Project proposal, project plan and team roles | Team |
| [Gold dataset](notebooks/) | EdAcc loading, segmentation and accent groups (notebooks 01–05) | A |
| [RQ1/RQ2 analysis](notebooks/) | Statistical analysis and figures (notebooks 07–09) | A |
| [ASR inference and evaluation](src/asr/README.md) | ASR processing utilities, supported systems and WER calculation | B |
| [Feedback gate](src/gate/README.md) | Gate feature extraction, confidence-threshold baseline and model-related utilities | B |
| [ASR and Gate Colab Notebook](notebooks/asr_and_gate_colab.ipynb) | Colab template of the ASR and feedback-gate workflow; the experiments were run locally with `src/asr/` and `src/gate/` | B |
| [Feedback modules](src/feedback/) | Grammar (LanguageTool), filler and fluency feedback | C |
| [Alignment and labels](src/feedback/alignment.py) | Labels each ASR flag genuine, false or ambiguous by comparing it with the human transcript; two manual checks (FS-028) | C |
| [Metrics scripts](scripts/) | False feedback rate and fairness gap per accent group; applying the gate decisions. Metric definitions agreed between C and A | C, A |
| [Streamlit app](src/app/README.md) | Practice app with data notice, consent and the 0.50 confidence gate | C |
| [MO2 documentation](docs/mo2/) | GDPR, EU AI Act and data management plan | D |
| Project management | Sprint plans, risk register, Kanban, app testing | D |

The project documentation also includes the dataset card, Data and Analysis README, ASR README and Model Card, Feedback and Ethics README, MO2 documentation and project-management records.

## Project limitations

The project has several limitations that should be considered when interpreting its results:

- The project uses four main accent groups. A fifth group, Other/Unknown, is reported but left out of the fairness gap. The number of speakers and segments differs across groups, which limits how reliable group comparisons are.
- The gold dataset itself has no train/validation/test split; the split was made in the gate work. The training, validation and test sets are speaker-disjoint (no speaker appears in more than one set), and grouped cross-validation by conversation was used during training. The test set is small (14 speakers), and one accent group has a single test speaker, so per-group results are uncertain.
- ASR errors can affect the feedback generated from transcripts, so automated feedback should not be treated as a definitive judgement of a speaker's language ability.
- The application uses a confidence-threshold baseline (flags below 0.50 confidence are hidden) rather than the trained gate models. No trained model file was released, and the trained gates use features from all three ASR systems, while the application runs only Whisper.
- CrisperWhisper outputs have no confidence scores, so the confidence gate cannot be applied to them.
- The current application and research workflows have different technical requirements and have not been tested across all operating systems.
- The original participant consent and some data-protection questions relating to the source dataset remain subject to clarification.

## Intended use

The Streamlit application is intended for personal interview practice and demonstration of the FairSpeech approach. It is not designed to grade candidates or make recruitment, employment or selection decisions.

Automated transcripts and feedback may contain errors. Users should treat the results as guidance rather than as a final assessment of their speaking ability.

## Acknowledgements

The team acknowledges the University of Edinburgh and the researchers responsible for the Edinburgh International Accents of English Corpus. The dataset is credited and cited above under its stated licence.

The project was developed collaboratively by the four team members, with responsibilities divided across data and statistics, ASR, feedback and application development, and project management and documentation.
