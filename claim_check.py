#!/usr/bin/env python3
"""claim-check: put a claim beside what the paper says.

Give it a sentence you wrote and the DOI of the paper you got it from. It pulls
the paper's abstract, shows the claim next to the abstract sentences that
overlap it most, and lists the numbers in the claim that do not appear anywhere
in the abstract - the dose, the percentage or the sample size that drifted.

It does not judge whether the claim is true. That takes a reader. What it does
is put the two texts next to each other and mark the numbers that are not in
the source.

Usage
-----
    python3 claim_check.py --claim "CRISPR-Cas9 needs both the crRNA and the tracrRNA" 10.1126/science.1225829
    python3 claim_check.py --claim-file claim.txt 10.1126/science.1225829 --sentences 5

Standard library only, Python 3.8 or newer. No API key needed.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

CROSSREF_WORKS = "https://api.crossref.org/works/"
OPENALEX_WORKS = "https://api.openalex.org/works/https://doi.org/"
USER_AGENT = "claim-check/1.0 (+https://github.com/chatgptbyreda-reda/claim-check)"
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)?\s*(?:%|percent|fold|mg|ml|kg|g|ug|ng|nm|mm|cm|m|kb|bp|h|hours|days|weeks|months|years)?")
STOPWORDS = set("""a an and are as at be been by for from has have in into is it its of on or
that the their them then there these they this those to was were what when which while with
we our us not no than more most less very can could may might also such same between within
using used use show shows shown found find reported report results result data study""".split())


def clean(text):
    if not text:
        return ""
    return WS_RE.sub(" ", TAG_RE.sub(" ", text)).strip()


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS and len(w) > 2]


def sentences(text):
    return [s.strip() for s in SENTENCE_RE.split(clean(text)) if len(s.strip()) > 25]


def numbers(text):
    found = []
    for match in NUMBER_RE.finditer(text):
        token = match.group(0).strip()
        if any(ch.isdigit() for ch in token):
            found.append(token)
    return found


def get_json(url, timeout=25):
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LookupError("no record for this DOI")
        raise RuntimeError("HTTP %s" % exc.code)
    except urllib.error.URLError as exc:
        raise RuntimeError("network error: %s" % exc.reason)


def abstract_from_openalex(record):
    """OpenAlex stores abstracts as an inverted index; rebuild the text."""
    index = record.get("abstract_inverted_index") or {}
    if not index:
        return ""
    positions = []
    for word, places in index.items():
        for place in places:
            positions.append((place, word))
    return " ".join(word for _, word in sorted(positions))


def fetch_paper(doi):
    title = ""
    abstract = ""
    source = ""
    try:
        work = get_json(CROSSREF_WORKS + urllib.parse.quote(doi, safe="/"))["message"]
        title = clean((work.get("title") or [""])[0])
        abstract = clean(work.get("abstract") or "")
        if abstract:
            source = "Crossref"
    except (LookupError, RuntimeError):
        pass
    if not abstract:
        try:
            record = get_json(OPENALEX_WORKS + urllib.parse.quote(doi, safe="/"))
            title = title or clean(record.get("title") or "")
            abstract = clean(abstract_from_openalex(record))
            if abstract:
                source = "OpenAlex"
        except (LookupError, RuntimeError):
            pass
    return {"title": title, "abstract": abstract, "abstract_source": source}


def rank(claim, sentences_list):
    claim_words = set(words(claim))
    scored = []
    for index, sentence in enumerate(sentences_list):
        sentence_words = set(words(sentence))
        if not sentence_words:
            continue
        overlap = claim_words & sentence_words
        score = len(overlap) / (len(claim_words) or 1)
        scored.append((score, index, sentence, sorted(overlap)))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Show a claim beside the abstract sentences that overlap it."
    )
    parser.add_argument("doi", help="DOI of the paper the claim came from")
    parser.add_argument("--claim", help="the sentence you want to check")
    parser.add_argument("--claim-file", help="file containing the sentence")
    parser.add_argument("--sentences", type=int, default=3, help="how many abstract sentences to show (default 3)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = parser.parse_args(argv)

    claim = args.claim or ""
    if args.claim_file:
        with open(args.claim_file, encoding="utf-8") as handle:
            claim = handle.read()
    claim = clean(claim)
    if not claim:
        print("give the claim with --claim or --claim-file", file=sys.stderr)
        return 2

    try:
        paper = fetch_paper(args.doi)
    except (LookupError, RuntimeError) as exc:
        print("could not fetch the paper: %s" % exc, file=sys.stderr)
        return 2

    if not paper["abstract"]:
        print("no abstract available from Crossref or OpenAlex for %s" % args.doi, file=sys.stderr)
        print("nothing to compare against - the claim has not been checked", file=sys.stderr)
        return 2

    abstract_sentences = sentences(paper["abstract"])
    ranked = rank(claim, abstract_sentences)[: args.sentences]
    claim_numbers = numbers(claim)
    abstract_text = paper["abstract"].lower()
    missing = [n for n in claim_numbers if n.lower() not in abstract_text]

    result = {
        "doi": args.doi,
        "title": paper["title"],
        "abstract_source": paper["abstract_source"],
        "claim": claim,
        "matches": [
            {"score": round(score, 2), "sentence": sentence, "shared_words": shared}
            for score, _, sentence, shared in ranked
        ],
        "numbers_in_claim": claim_numbers,
        "numbers_not_in_abstract": missing,
    }

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print("Claim:\n  %s\n" % claim)
    print("Paper: %s" % (paper["title"] or args.doi))
    print("Abstract from %s\n" % paper["abstract_source"])
    print("Closest sentences in the abstract:")
    for score, _, sentence, shared in ranked:
        print("  [overlap %.2f] %s" % (score, sentence))
        if shared:
            print("      shared words: %s" % ", ".join(shared[:8]))

    print()
    if claim_numbers:
        print("Numbers in your claim: %s" % ", ".join(claim_numbers))
        if missing:
            print("NOT in the abstract: %s" % ", ".join(missing))
        else:
            print("All of them appear in the abstract.")
    else:
        print("Your claim contains no numbers.")
    print("\nThis is not a verdict. Read the sentences above and decide for yourself.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
