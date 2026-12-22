"""
Can one line of instructions do what the fine-tunes did, and does v4's own claim hold?

Scores Qwen2.5-1.5B-Instruct through a local llama.cpp server. Each question is
asked once, always taking the likeliest next token, so a rerun gives nearly the
same answers.

    llama-server -m qwen2.5-1.5b-instruct-q8_0.gguf -ngl 99 -np 8 -c 12288 --port 8099 --cache-ram 0
    python eval_prompt.py --check
    python eval_prompt.py --eval data/eval.jsonl --arm raw --out runs/prompt/raw100.jsonl

The v4 arms need the server started with the adapter too: --lora v4.gguf. The server then
applies it to every request, so switch it off by default before running any other arm:

    curl -X POST http://127.0.0.1:8099/lora-adapters -H "Content-Type: application/json" -d '[{"id":0,"scale":0}]'
"""
import argparse
import json
import pathlib
import random
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from data.compress import extract_final_number

SYSTEM = "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."  # the model's own default
# None = the question alone, with no chat format: how the published scores were made.
ARMS = {
    "raw": None,
    "chat": SYSTEM,
    "brief": "Solve the problem. Be brief.",
    "equations": "Show only the equations needed, no explanations. End with: Answer: <number>",
    "short_lines": "Write only the calculation steps, one short line each, then the final number.",
    "few_words": "Do not restate the question or explain. Work step by step in as few words as possible, then give the final number.",
    "v4": None,  # the fine-tune, asked as in the published test
    "v4_trained": None,  # the fine-tune, with the blank line its training text had after the question
}


def prompt(question, arm):
    system = ARMS[arm]
    if system is None:
        return question + ("\n\n" if arm == "v4_trained" else "")
    return f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n{question}<|im_end|>\n<|im_start|>assistant\n"


def ask(url, question, arm, max_tokens=450):
    body = {"prompt": prompt(question, arm), "n_predict": max_tokens, "temperature": 0,
            "repeat_penalty": 1.1, "repeat_last_n": 2048, "cache_prompt": False}  # 1.1 is the model's own default, over the whole text
    if arm.startswith("v4"):
        body["lora"] = [{"id": 0, "scale": 1.0}]
    req = urllib.request.Request(url + "/completion", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.load(r)
    return d["content"], d["tokens_predicted"]


def same_text(output, gold):
    """The check behind the published scores: '18.00' does not match '18'."""
    return extract_final_number(output) == extract_final_number(gold)


def same_number(output, gold):
    a, b = extract_final_number(output), extract_final_number(gold)
    return a is not None and float(a) == float(b)


def compare(base, arm, rounds=10_000):
    """Same questions in both files. Returns the accuracy gap in points with a 95% range, and the token saving."""
    base, arm = {r["question"]: r for r in base}, {r["question"]: r for r in arm}
    assert base.keys() == arm.keys(), "the two runs did not answer the same questions"
    gaps = [arm[q]["right"] - base[q]["right"] for q in base]
    rng = random.Random(0)
    means = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(rounds))
    saved = 1 - sum(r["tokens"] for r in arm.values()) / sum(r["tokens"] for r in base.values())
    return {"n": len(gaps), "accuracy_gap": 100 * sum(gaps) / len(gaps),
            "low": 100 * means[int(.025 * rounds)], "high": 100 * means[int(.975 * rounds)], "tokens_saved": 100 * saved}


def check():
    assert same_number("She makes $18.00.", "9*2\n#### 18") and not same_text("She makes $18.00.", "9*2\n#### 18")
    assert same_number("1,200", "#### 1200") and not same_number("no idea", "#### 5") and not same_number("19", "#### 18")
    assert prompt("Q", "raw") == prompt("Q", "v4") == "Q" and prompt("Q", "v4_trained") == "Q\n\n"
    assert prompt("Q", "chat").endswith("<|im_start|>assistant\n")
    a = [{"question": i, "right": i < 5, "tokens": 100} for i in range(10)]
    b = [{"question": i, "right": i < 6, "tokens": 50} for i in range(10)]
    c = compare(a, b)
    assert c["accuracy_gap"] == 10 and c["tokens_saved"] == 50 and c["low"] <= 10 <= c["high"]
    print("ok")


def read(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="test the scoring code, no model needed")
    ap.add_argument("--compare", nargs=2, metavar=("BASE", "ARM"))
    ap.add_argument("--eval")
    ap.add_argument("--rows", default=":", help="slice of the file, such as 100:600")
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--out")
    ap.add_argument("--url", default="http://127.0.0.1:8099")
    args = ap.parse_args()
    if args.check:
        return check()
    if args.compare:
        return print(json.dumps(compare(*map(read, args.compare)), indent=1))

    start, stop = (int(x) if x else None for x in args.rows.split(":"))
    rows = read(args.eval)[start:stop]
    with ThreadPoolExecutor(8) as pool:
        outputs = list(pool.map(lambda r: ask(args.url, r["question"], args.arm), rows))
    done = [{"question": r["question"], "output": text, "tokens": n, "right": same_number(text, r["answer"]),
             "right_strict": same_text(text, r["answer"])} for r, (text, n) in zip(rows, outputs)]
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(d) + "\n" for d in done), encoding="utf-8")
    n = len(done)
    print(f"{args.arm}: accuracy={sum(d['right'] for d in done) / n:.1%}  strict={sum(d['right_strict'] for d in done) / n:.1%}"
          f"  mean_output_tokens={sum(d['tokens'] for d in done) / n:.1f}  n={n}")


if __name__ == "__main__":
    main()
