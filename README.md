# claim-check

Put a claim beside what the paper says.

You wrote a sentence for a script, a slide or a review. You have the DOI of the
paper it came from. This tool pulls the paper's abstract and shows your sentence
next to the abstract sentences that overlap it most, then lists the numbers in
your sentence that do not appear anywhere in the abstract.

```bash
$ python3 claim_check.py --claim "CRISPR-Cas9 needs both the crRNA and the tracrRNA to cut the target DNA" 10.1126/science.1225829
Claim:
  CRISPR-Cas9 needs both the crRNA and the tracrRNA to cut the target DNA

Paper: A Programmable Dual-RNA–Guided DNA Endonuclease in Adaptive Bacterial Immunity
Abstract from Crossref

Closest sentences in the abstract:
  [overlap 0.67] ... the CRISPR RNA (crRNA) as well as the trans-activating crRNA ... were both
      required to direct the Cas9 endonuclease to cleave the invading target DNA.
      shared words: both, cas9, crispr, crrna, dna, target
  ...
```

And with a number that drifted:

```bash
$ python3 claim_check.py --claim "CRISPR-Cas9 cut the target DNA in 90% of cells" 10.1126/science.1225829
Numbers in your claim: 90%
NOT in the abstract: 90%

This is not a verdict. Read the sentences above and decide for yourself.
```

## What this is and what it is not

It is a reading aid. It puts the two texts side by side, ranks the abstract
sentences by the words they share with your claim, and flags numbers in the
claim that the abstract does not contain. That catches the most common failure
in science writing: a figure that changed between the paper and the script.

It is **not** a fact-checker. It cannot tell you whether a sentence is
supported, because deciding that means reading what the paper did, how it
measured it and what it concluded. A tool that returned a verdict here would be
wrong often enough to be dangerous, so this one does not return one.

## Where the abstract comes from

Crossref first, then OpenAlex (whose abstracts are stored as an inverted index
and are rebuilt in order here). If neither has an abstract, the tool says so and
stops; it does not compare your sentence to a title and pretend that is a check.

## Usage

```bash
python3 claim_check.py --claim "your sentence" 10.1126/science.1225829
python3 claim_check.py --claim-file sentence.txt 10.1126/science.1225829
python3 claim_check.py --claim "your sentence" 10.1126/science.1225829 --sentences 5
python3 claim_check.py --claim "your sentence" 10.1126/science.1225829 --json
```

| Option | What it does |
| --- | --- |
| `--claim TEXT` | The sentence to check |
| `--claim-file FILE` | Read the sentence from a file |
| `--sentences N` | How many abstract sentences to show (default 3) |
| `--json` | Machine-readable result |

## What it does not do

- It reads the abstract, not the full text. A claim can be supported by a
  methods section and absent from the abstract; an abstract can also overstate
  what the paper found.
- Word overlap is a blunt ranking. A sentence can share words with your claim
  and mean the opposite.
- Numbers are compared as text: `0.9` and `90%` do not match, and neither do
  `ten` and `10`.

## Tests

```bash
python3 -m unittest discover -v
```

The tests in `test_claim_check.py` use a fixed abstract and run offline.

## Licence

MIT. See [LICENSE](LICENSE).
