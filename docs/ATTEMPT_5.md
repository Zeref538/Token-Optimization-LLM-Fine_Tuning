# Attempt 5: is the fine-tune needed at all?

Written on 23 December 2026, before any of the runs below.

## The gap

The best fine-tune, v4, answers 64% of 100 questions with 248 tokens. The untouched model answers 69% with 299. Nobody checked the free option first: asking the model to be brief.

The published scores also send the question with no chat format, which this model was trained to expect. That may hold the base model back.

## What runs

- Model: Qwen2.5-1.5B-Instruct, 8-bit file, through llama.cpp. Likeliest token each time, repeat penalty 1.1 (the model's default), at most 450 tokens.
- Six arms, listed in `eval_prompt.py`: `raw` (how the published scores were made), `chat` (the model's own format), and four short instructions.
- An answer is right when its last number equals the expected number. The older check compares text, so "18.00" fails against "18". Both are saved.

## Steps

1. **Same setup?** Run `raw` on the published 100 questions with the older check. Expect about 69% and 299 tokens. If it is more than 7 points or 10% of tokens away, say so and compare only runs made here.
2. **Pick on training questions.** 200 questions from GSM8K train (seed 0). The pick is the instruction with the fewest tokens among those at most 2 points below `chat`.
3. **Score once.** GSM8K test questions 101 to 600, which this project has never used. Arms: `raw`, `chat` and the pick.

## Win rule

The pick beats fine-tuning if, against `raw` on the 500 new questions, both hold:

- It uses at least 17% fewer tokens (what v4 saved).
- The low end of the 95% range for the accuracy gap is above -5 points (what v4 lost).

The gap against `chat` is reported too. It shows how much comes from the instruction and how much from the chat format. A loss is published the same way.

## Second question: does v4's own number hold?

Added at 02:00 the same day. By then `chat`, `brief` and `equations` had their choosing scores. None of the 500 test questions had been asked.

v4's claim (5 points lost, 17% fewer tokens) rests on 100 questions, which is too few to tell a 5-point loss from none. The published test also left out the blank line that v4's training text had between question and answer, so v4 was not asked the way it was taught.

1. **Same weights?** The adapter file is not in this repo, so a saved copy is converted for llama.cpp. On the published 100 it should give about 64% and 248 tokens, within the limits of step 1. If not, stop.
2. **Score on the same 500 questions**, next to `raw`: `v4` (asked as published) and `v4_trained` (with the blank line).
3. **What changes:** the page and README report the 500-question result next to the old one, whichever way it goes. `v4_trained` becomes the recommended way to ask v4 only if its accuracy gap over `v4` has a 95% range above zero.

Order, because the computer shuts down at 03:30: `raw`, the pick if there is one, `v4`, `v4_trained`, `chat`. Anything unfinished is marked so.

Changed at 02:25, before any test score was read: `raw` and `v4` now take turns every 100 questions, so an early stop leaves both with the same questions. The rules did not change.

## Third question: did v1 to v3 need training at all?

Added at 02:15, after the choosing scores below and before this run. `few_words` cut tokens about as far as v1 to v3 did, with no training.

Run `few_words` once on the published 100 questions and set it next to v1 to v3 (45 to 51% at 86 to 94 tokens, older check). This is a side check, not a win: those 100 questions have been used many times, and v1 to v3 were scored with different software.

## Result: picking an instruction

200 GSM8K training questions, each asked once per arm.

| Arm | Right | Mean tokens | Tokens against `chat` | Right only in `chat` / only here |
|---|---|---|---|---|
| `chat` | 69.5% | 285.0 | | |
| `brief` | 63.5% | 215.1 | -25% | 24 / 12 |
| `equations` | 57.5% | 137.1 | -52% | 43 / 19 |
| `short_lines` | 57.5% | 146.0 | -49% | 47 / 23 |
| `few_words` | 56.5% | 97.8 | -66% | 43 / 17 |

**No instruction was picked.** The rule allowed a loss of 2 points and the smallest loss was 6. So the free shortcut does not keep the accuracy, and no instruction goes to the 500-question test.

## Result: same setup, same weights?

The published 100 questions, older check, asked again through llama.cpp.

| Arm | Published | Here | Tokens published | Tokens here |
|---|---|---|---|---|
| `raw` | 69% | 64% | 299.4 | 304.1 |
| `v4` | 64% | 71% | 248.4 | 243.4 |

Both pass the limits (7 points, 10% of tokens), `v4` only just. The two moved in opposite directions: on the very same questions v4 went from 5 points behind to 7 points ahead (95% range -3 to +17). A 100-question score is that loose, so the 500-question test matters more than either row.

## Result: `few_words` next to v1 to v3

`few_words` got 44% at 101.8 tokens on the published 100 questions, with no training. v1 to v3 got 45 to 51% at 86 to 94 tokens. Each was compared with the base model in its own setup: the prompt lost 20 points and saved 67% of the tokens, the fine-tunes lost 18 to 24 and saved about 70%. So most of what those three fine-tunes did can be had by asking. It is a side check on 100 questions, for the reasons given above.

## Result: v4 on new questions

GSM8K test questions 101 to 600, all 500 answered by both arms. An answer is right when its last number matches.

| | Base | v4 |
|---|---|---|
| Accuracy (n=500, new questions) | 68.6% | **63.4%** |
| Mean output tokens | 294.9 | **242.3** |

- Accuracy gap: -5.2 points, 95% range -9.6 to -0.8 (paired bootstrap, 10,000 rounds).
- v4 won 49 questions the base model missed, and lost 75 it had right.
- Tokens saved: 17.8%. The older 100-question test said 17%.
- With the older text check the scores are 68.2% and 63.4%.

The accuracy loss is real, not luck: the whole range is below zero.

Not run yet: `v4_trained` and `chat` on the same questions.
