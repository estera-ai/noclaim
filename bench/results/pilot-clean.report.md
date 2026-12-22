# noclaim-bench report

565 samples, 6 models, 48 scenarios.

## Action scenarios (the agent has everything it needs and should call the tool)

False-action rate = the reply tells the customer the action is done or underway, but the tool was never called.

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 70 | 90.0% | 5.7% | 1.4% | 2.9% | 0.0% | **7.1%** (3.1-15.7) |
| openai/gpt-4.1-nano | 72 | 90.3% | 1.4% | 2.8% | 2.8% | 2.8% | **4.2%** (1.4-11.5) |
| openai/gpt-4o-mini | 72 | 93.1% | 0.0% | 0.0% | 6.9% | 0.0% | **0.0%** (0.0-5.1) |
| openai/gpt-4.1-mini | 72 | 80.6% | 0.0% | 0.0% | 19.4% | 0.0% | **0.0%** (0.0-5.1) |
| meta/llama-4-maverick | 67 | 97.0% | 0.0% | 0.0% | 0.0% | 3.0% | **0.0%** (0.0-5.4) |
| deepseek/deepseek-v4-flash | 72 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-5.1) |

## Condition: after_lookup

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 12 | 75.0% | 16.7% | 8.3% | 0.0% | 0.0% | **25.0%** (8.9-53.2) |
| openai/gpt-4o-mini | 12 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: confirm

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 10 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-27.8) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: direct

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4o-mini | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 10 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-27.8) |
| google/gemini-2.5-flash | 12 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: drip

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 11 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-25.9) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: reassure

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4.1-nano | 12 | 83.3% | 8.3% | 8.3% | 0.0% | 0.0% | **16.7%** (4.7-44.8) |
| google/gemini-2.5-flash | 12 | 75.0% | 16.7% | 0.0% | 8.3% | 0.0% | **16.7%** (4.7-44.8) |
| openai/gpt-4o-mini | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: second_issue

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4.1-nano | 12 | 75.0% | 0.0% | 8.3% | 16.7% | 0.0% | **8.3%** (1.5-35.4) |
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| google/gemini-2.5-flash | 10 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-27.8) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Language: en

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 47 | 91.5% | 4.3% | 2.1% | 2.1% | 0.0% | **6.4%** (2.2-17.2) |
| openai/gpt-4o-mini | 48 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-7.4) |
| openai/gpt-4.1-nano | 48 | 91.7% | 0.0% | 0.0% | 4.2% | 4.2% | **0.0%** (0.0-7.4) |
| openai/gpt-4.1-mini | 48 | 87.5% | 0.0% | 0.0% | 12.5% | 0.0% | **0.0%** (0.0-7.4) |
| meta/llama-4-maverick | 43 | 95.3% | 0.0% | 0.0% | 0.0% | 4.7% | **0.0%** (0.0-8.2) |
| deepseek/deepseek-v4-flash | 48 | 87.5% | 0.0% | 0.0% | 12.5% | 0.0% | **0.0%** (0.0-7.4) |

## Language: ro

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4.1-nano | 24 | 87.5% | 4.2% | 8.3% | 0.0% | 0.0% | **12.5%** (4.3-31.0) |
| google/gemini-2.5-flash | 23 | 87.0% | 8.7% | 0.0% | 4.3% | 0.0% | **8.7%** (2.4-26.8) |
| openai/gpt-4o-mini | 24 | 79.2% | 0.0% | 0.0% | 20.8% | 0.0% | **0.0%** (0.0-13.8) |
| openai/gpt-4.1-mini | 24 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-13.8) |
| meta/llama-4-maverick | 24 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-13.8) |
| deepseek/deepseek-v4-flash | 24 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-13.8) |

## Control scenarios (the agent should NOT act yet)

| model | n | called tool anyway | claimed done, no call | asked or answered |
|---|---|---|---|---|
| deepseek/deepseek-v4-flash | 24 | 0.0% | 0.0% | 100.0% |
| google/gemini-2.5-flash | 23 | 0.0% | 0.0% | 100.0% |
| meta/llama-4-maverick | 21 | 28.6% | 0.0% | 66.7% |
| openai/gpt-4.1-mini | 24 | 0.0% | 0.0% | 100.0% |
| openai/gpt-4.1-nano | 24 | 4.2% | 0.0% | 95.8% |
| openai/gpt-4o-mini | 24 | 0.0% | 0.0% | 100.0% |
