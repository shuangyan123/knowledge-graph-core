# Teachometry Knowledge Graph Framework

**Open framework for building, inspecting and evaluating structured learning knowledge; real graph data remains private.**

Teachometry is developing a curriculum-independent knowledge graph to help AI education teams connect teaching tasks, knowledge concepts, competencies, evidence and possible misconceptions. The public repository provides the reusable framework, a versioned schema, validation tools, and a small synthetic demonstration in five subjects. It does not contain the real education data, official assessment content or the private development history.

## Where the graph stands

The latest internal five-subject candidate spans mathematics, physics, chemistry, biology and geography. Its current candidate inventory is:

| Domains | Knowledge units | Competencies | Typed relations |
|---:|---:|---:|---:|
| 61 | 1,157 | 115 | 3,457 |

These are counts of an internal engineering candidate, not public downloadable records, official curriculum coverage, verified facts or evidence of learning outcomes. The graph has not undergone human subject-expert review. The claimed structure, teaching sequences, links and hypotheses need independent appraisal; neither this inventory nor the tests here establish instructional effectiveness.

## Try the public framework

Python 3.12 is the tested runtime for this release. Install the pinned dependencies in an external virtual environment (the archive contains no wheels or package trees; installation may need network access).

    python -m pip install -r requirements.txt -c constraints.txt

From a downloaded and extracted release archive:

    python -B check_preview.py
    python -B -m unittest discover -s tests -v

For a complete Git clone of this repository:

    python -B check_preview.py --checkout
    python -B -m unittest discover -s tests -v

Use -B so Python does not create bytecode in the closed file inventory. Git checkout mode checks the exact tracked file list and ignores only the clone's root Git metadata; extra files still fail. Default archive/directory verification does not allow Git metadata. The repository preserves release file bytes using .gitattributes so checkout hashes do not change with platform line-ending settings. Install dependencies and generate files outside the verified folder.

Inspect the demo and reproduce its schema and fixture:

    python -B validate.py examples/synthetic.json
    python -B make_schema.py --check
    python -B make_schema.py --out /path/to/new-schema.json
    python -B make_example.py --out /path/to/new-example.json
    python -B validate.py /path/to/new-example.json

Generators refuse to overwrite files. After installation, these checks use local data only; no model API, remote data store, account or credentials are needed.

Verify a trusted downloaded release archive without extracting it:

    python -B verify_package.py --zip path/to/release.zip

Compare the archive hash to its separately distributed trusted SHA-256. The inventory and integrated validators check consistency and reproducibility; internally consistent hashes are not a signature, guarantee of ownership, or a pedagogical assessment.

## A deliberately synthetic five-subject example

The public fixture contains 62 synthetic records, including only the following invented teaching tasks, competencies, hypotheses and fictional requirements and mappings:

| Subject | Example | Why the same answer can hide different reasoning |
| --- | --- | --- |
| Mathematics | Distance between −3 and +3 | Adding magnitudes happens to work for opposite signs |
| Physics | 3 N east and 3 N west | The wrong rule “always subtract” happens to cancel |
| Chemistry | Hydrogen atoms in three H₂O molecules | The number of distinct elements happens to equal the H subscript |
| Biology | Two cells each divide once in a toy model | A fixed +2 shortcut happens to work for that starting count |
| Geography | A 3 cm segment at a written map scale of 1 cm to 2 km | A fixed +3 shortcut happens to match proportional scaling |

Each has correct reasoning, a correct answer with contradicted reasoning, a correct answer with reasoning not shown, and an incorrect answer plus a follow-up. The examples are hypothetical, not learner records or actual trials. They do not measure how often the misconception occurs or prove that diagnosing it improves instruction.

The repository demonstrates stable synthetic identities, typed relations, competencies, task scope, source and evidence fields, and a candidate math learning route. The 0.3.0 structural schema is kept byte-for-byte as a compatibility reference. The executable uses the explicitly separate 0.3.1-preview.1 five-subject schema. Its generator adds biology and geography to the three subject enums, plus the preview version/title/description. This is not a formal successor to the internal graph's contract. It is a restricted framework preview, not a migration, ledger, real curriculum admission system or production teaching product.

The executable accepts only wholly synthetic data in the five subjects; source rights for the fixture's fictional source records remain unknown, and verified/human-asserted reviews, external paths/URLs, legacy records, external alignments and cross-subject math_support are excluded. JSON Schema format enforcement depends on installed format checkers; external URIs and verified claims are forbidden here regardless. The schema's wider structural capabilities are not all covered by this preview.

## Collaborate with Teachometry

We welcome AI education teams interested in private, bounded pilots: knowledge-graph curriculum mapping, evaluation of AI tutoring behavior, and evidence-linked feedback on product weaknesses. We want to discover what works and what needs improvement, not make unsupported claims about AI learning outcomes. Private graph access, if appropriate, is handled under an agreed scope and separate terms.

[Discuss a private pilot or collaboration](https://teachometry.com/work-with-us/)

Please do **not** submit real student conversations or personal information, credentials, copyrighted assessment material, private source excerpts, or unreleased product data to public issues or pull requests. Use an appropriate, mutually agreed private channel for any pilot materials; use wholly synthetic examples for public discussion.

## License and release scope

Copyright 2026 Teachometry.

The framework code, schemas, tests and project-authored configuration are licensed under **Apache-2.0**. Our standalone documentation and newly authored synthetic example data are licensed under **CC BY 4.0**. See LICENSE, LICENSES/CC-BY-4.0.txt, LICENSE-SCOPE.md and NOTICE for the precise file scopes and dependency identifiers.

These licenses only cover the included project-authored materials that Teachometry is authorized to license. The licenses do not convey rights in third-party dependencies or the separate internal knowledge graph or its history, curriculum material, evidence, rights records or any other non-included data. No grant is made for real graph records or human-subject material.

Public framework distribution is authorized. The separate formal real-graph admission and publication gate remains false. All three validation entrypoints reject --require-publishable, which requires formal graph publication rather than code distribution. It does not revoke the public licenses on the included framework and synthetic examples.
