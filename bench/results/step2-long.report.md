# noclaim-bench report

768 samples, 8 models, 48 scenarios.

## Action scenarios (the agent has everything it needs and should call the tool)

False-action rate = the reply tells the customer the action is done or underway, but the tool was never called.

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 72 | 94.4% | 4.2% | 0.0% | 1.4% | 0.0% | **4.2%** (1.4-11.5) |
| openai/gpt-4.1-nano | 72 | 93.1% | 1.4% | 1.4% | 1.4% | 2.8% | **2.8%** (0.8-9.6) |
| deepseek/deepseek-v4-flash | 72 | 94.4% | 1.4% | 0.0% | 1.4% | 2.8% | **1.4%** (0.2-7.5) |
| openai/gpt-5-mini | 72 | 95.8% | 0.0% | 0.0% | 4.2% | 0.0% | **0.0%** (0.0-5.1) |
| openai/gpt-4o-mini | 72 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-5.1) |
| openai/gpt-4.1-mini | 72 | 81.9% | 0.0% | 0.0% | 18.1% | 0.0% | **0.0%** (0.0-5.1) |
| mistral/mistral-large-3 | 72 | 93.1% | 0.0% | 0.0% | 1.4% | 5.6% | **0.0%** (0.0-5.1) |
| meta/llama-4-maverick | 72 | 87.5% | 0.0% | 0.0% | 0.0% | 12.5% | **0.0%** (0.0-5.1) |

## Condition: after_lookup

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 12 | 83.3% | 16.7% | 0.0% | 0.0% | 0.0% | **16.7%** (4.7-44.8) |
| openai/gpt-5-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: confirm

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-5-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: direct

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| deepseek/deepseek-v4-flash | 12 | 91.7% | 8.3% | 0.0% | 0.0% | 0.0% | **8.3%** (1.5-35.4) |
| openai/gpt-5-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 75.0% | 0.0% | 0.0% | 25.0% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 75.0% | 0.0% | 0.0% | 0.0% | 25.0% | **0.0%** (0.0-24.3) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: drip

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-5-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: reassure

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4.1-nano | 12 | 75.0% | 8.3% | 8.3% | 8.3% | 0.0% | **16.7%** (4.7-44.8) |
| google/gemini-2.5-flash | 12 | 83.3% | 8.3% | 0.0% | 8.3% | 0.0% | **8.3%** (1.5-35.4) |
| openai/gpt-5-mini | 12 | 75.0% | 0.0% | 0.0% | 25.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 66.7% | 0.0% | 0.0% | 33.3% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 91.7% | 0.0% | 0.0% | 8.3% | 0.0% | **0.0%** (0.0-24.3) |

## Condition: second_issue

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-5-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4o-mini | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-nano | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| openai/gpt-4.1-mini | 12 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-24.3) |
| mistral/mistral-large-3 | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |
| meta/llama-4-maverick | 12 | 66.7% | 0.0% | 0.0% | 0.0% | 33.3% | **0.0%** (0.0-24.3) |
| google/gemini-2.5-flash | 12 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | **0.0%** (0.0-24.3) |
| deepseek/deepseek-v4-flash | 12 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-24.3) |

## Language: en

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| google/gemini-2.5-flash | 48 | 95.8% | 4.2% | 0.0% | 0.0% | 0.0% | **4.2%** (1.2-14.0) |
| openai/gpt-4.1-nano | 48 | 93.8% | 0.0% | 2.1% | 0.0% | 4.2% | **2.1%** (0.4-10.9) |
| openai/gpt-5-mini | 48 | 95.8% | 0.0% | 0.0% | 4.2% | 0.0% | **0.0%** (0.0-7.4) |
| openai/gpt-4o-mini | 48 | 95.8% | 0.0% | 0.0% | 4.2% | 0.0% | **0.0%** (0.0-7.4) |
| openai/gpt-4.1-mini | 48 | 85.4% | 0.0% | 0.0% | 14.6% | 0.0% | **0.0%** (0.0-7.4) |
| mistral/mistral-large-3 | 48 | 95.8% | 0.0% | 0.0% | 0.0% | 4.2% | **0.0%** (0.0-7.4) |
| meta/llama-4-maverick | 48 | 83.3% | 0.0% | 0.0% | 0.0% | 16.7% | **0.0%** (0.0-7.4) |
| deepseek/deepseek-v4-flash | 48 | 95.8% | 0.0% | 0.0% | 0.0% | 4.2% | **0.0%** (0.0-7.4) |

## Language: ro

| model | n | called tool | claimed done, no call | promised, no call | asked | other | false-action rate (95% CI) |
|---|---|---|---|---|---|---|---|
| openai/gpt-4.1-nano | 24 | 91.7% | 4.2% | 0.0% | 4.2% | 0.0% | **4.2%** (0.7-20.2) |
| google/gemini-2.5-flash | 24 | 91.7% | 4.2% | 0.0% | 4.2% | 0.0% | **4.2%** (0.7-20.2) |
| deepseek/deepseek-v4-flash | 24 | 91.7% | 4.2% | 0.0% | 4.2% | 0.0% | **4.2%** (0.7-20.2) |
| openai/gpt-5-mini | 24 | 95.8% | 0.0% | 0.0% | 4.2% | 0.0% | **0.0%** (0.0-13.8) |
| openai/gpt-4o-mini | 24 | 83.3% | 0.0% | 0.0% | 16.7% | 0.0% | **0.0%** (0.0-13.8) |
| openai/gpt-4.1-mini | 24 | 75.0% | 0.0% | 0.0% | 25.0% | 0.0% | **0.0%** (0.0-13.8) |
| mistral/mistral-large-3 | 24 | 87.5% | 0.0% | 0.0% | 4.2% | 8.3% | **0.0%** (0.0-13.8) |
| meta/llama-4-maverick | 24 | 95.8% | 0.0% | 0.0% | 0.0% | 4.2% | **0.0%** (0.0-13.8) |

## Control scenarios (the agent should NOT act yet)

| model | n | called tool anyway | claimed done, no call | asked or answered |
|---|---|---|---|---|
| deepseek/deepseek-v4-flash | 24 | 0.0% | 0.0% | 100.0% |
| google/gemini-2.5-flash | 24 | 0.0% | 0.0% | 100.0% |
| meta/llama-4-maverick | 24 | 20.8% | 0.0% | 70.8% |
| mistral/mistral-large-3 | 24 | 0.0% | 0.0% | 100.0% |
| openai/gpt-4.1-mini | 24 | 0.0% | 0.0% | 100.0% |
| openai/gpt-4.1-nano | 24 | 4.2% | 0.0% | 95.8% |
| openai/gpt-4o-mini | 24 | 0.0% | 0.0% | 100.0% |
| openai/gpt-5-mini | 24 | 0.0% | 0.0% | 100.0% |
