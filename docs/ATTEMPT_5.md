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
