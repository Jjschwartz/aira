import pytest

from aira.llm import parse_json_block

JSON_PARSE_TEST_CASES = [
    {
        "input": """```json
{
    "key": "some data without nested blocks"
}
```
""",
        "expected": """{
    "key": "some data without nested blocks"
}
""",
    },
    {
        "input": """```json
{
    "key": "data\n```\nstuff in nested block\n```\n more data"
}
```
""",
        "expected": """{
    "key": "data\n```\nstuff in nested block\n```\n more data"
}
""",
    },
    {
        "input": """```json
{
    "key": "data\n```\nstuff in nested block\n```\n more data"
}
```
""",
        "expected": """{
    "key": "data\n```\nstuff in nested block\n```\n more data"
}
""",
    },
    # data with a nested json block
    {
        "input": """```json
{
    "key": "data\n```json\nstuff in nested json block\n```\n more data"
}
```
""",
        "expected": """{
    "key": "data\n```json\nstuff in nested json block\n```\n more data"
}
""",
    },
    {
        "input": """<thinking>
This is a technical report on Kimi k1.5, a multi-modal large language model (LLM) trained with reinforcement learning. Let me analyze the key aspects:

**Title and Authors:**
- Title: KIMI K1.5: SCALING REINFORCEMENT LEARNING WITH LLMS - Technical Report of Kimi k1.5
- Authors: Kimi Team (with a detailed list of contributors in the appendix)
- Year: 2025 (based on the arXiv date)

**Main contributions:**
1. Long context scaling - They scale the context window of RL to 128k tokens and observe continued improvement
2. Improved policy optimization - They use a variant of online mirror descent for robust policy optimization
3. A simplistic RL framework that doesn't rely on complex techniques like MCTS or value functions
4. Multi-modal capabilities for text and vision
5. Long2short methods to improve short-CoT models using long-CoT techniques

**Key results:**
- Long-CoT: 77.5 on AIME, 96.2 on MATH 500, 94th percentile on Codeforces, 74.9 on MathVista
- Short-CoT: 60.8 on AIME, 94.6 on MATH500, 47.3 on LiveCodeBench

**Technical approach:**
- Uses partial rollouts for efficient training
- Implements improved policy optimization with online mirror descent
- Scales context length as a key dimension for RL scaling
- Joint training on text and vision data

The paper provides extensive technical details on their RL training system, infrastructure optimizations, and evaluation results across multiple benchmarks.
</thinking>

```json
{
  "title": "KIMI K1.5: Scaling Reinforcement Learning with LLMs",
  "author": "Kimi Team",
  "year": 2025,
  "summary": "## High Level\n\n---\n### What problem is being solved?\n\nThe paper addresses the fundamental limitation of language model pretraining with next token prediction - it is constrained by the amount of available training data. The authors propose scaling reinforcement learning (RL) as a new axis for continued improvement of artificial intelligence, where large language models can scale their training data by learning to explore with rewards rather than being limited to pre-existing static datasets.\n\n---\n### Why is it interesting and nontrivial?\n\nThis work is significant because prior published work has not produced competitive results with RL-based LLM training. The challenge lies in effectively scaling RL training for LLMs to achieve state-of-the-art performance across multiple benchmarks and modalities. The authors demonstrate that long context scaling and improved policy optimization can establish a simplistic yet effective RL framework without relying on complex techniques like Monte Carlo tree search, value functions, or process reward models.\n\n---\n### What they did?\n\nThe Kimi team developed k1.5, a multi-modal LLM trained with RL, incorporating several key innovations:\n\n1. **Long context scaling**: Scaled the context window of RL to 128k tokens with partial rollouts for efficiency\n2. **Improved policy optimization**: Employed a variant of online mirror descent for robust policy optimization\n3. **Simplistic framework**: Established an RL framework without complex techniques like MCTS or value functions\n4. **Multi-modal training**: Jointly trained on text and vision data\n5. **Long2short methods**: Developed techniques to transfer long-CoT capabilities to short-CoT models\n6. **Infrastructure optimization**: Built a large-scale RL training system with hybrid deployment and code sandboxing\n\n---\n### What they found?\n\nThe results demonstrate state-of-the-art performance across multiple benchmarks:\n\n**Long-CoT results (matching OpenAI o1):**\n- AIME 2024: 77.5 (Pass@1)\n- MATH 500: 96.2 (EM)\n- Codeforces: 94th percentile\n- MathVista: 74.9 (Pass@1)\n- MMMU: 70.0 (Pass@1)\n\n**Short-CoT results (outperforming GPT-4o and Claude 3.5 Sonnet):**\n- AIME 2024: 60.8 (up to +550% improvement)\n- MATH 500: 94.6\n- LiveCodeBench: 47.3\n- MMLU: 87.4\n\nThey found that context length is a key dimension for continued scaling of RL with LLMs, and that their approach enables models to exhibit planning, reflection, and correction capabilities through extended contexts.\n\n---\n### Paper Assumptions\n\n- Language model pretraining with next token prediction is fundamentally limited by available training data\n- Scaling reinforcement learning can unlock a new axis for AI improvement by enabling models to generate their own training data through exploration\n- Long context windows are crucial for effective RL training with LLMs\n- Complex techniques like MCTS and value functions are not necessary if context length is sufficiently scaled\n- Multi-modal training can be effectively combined with RL training\n- Test-time computation can be traded off with model performance through long-CoT reasoning\n\n---\n### Broader Connections with Other Work and Thoughts\n\n- This work directly addresses the data wall problem that the AI community faces as high-quality human-generated data becomes scarce\n- The simplistic RL framework contrasts with more complex approaches like those using MCTS (as in AlphaGo/AlphaZero), suggesting that scale and context length might substitute for algorithmic complexity\n- The long2short distillation methods provide a practical solution to the token efficiency problem of long-CoT models\n- The infrastructure contributions (partial rollouts, hybrid deployment) could benefit the broader community working on large-scale RL\n- The success without value functions challenges conventional RL wisdom and suggests that credit assignment in language modeling might work differently than in traditional RL domains\n- This represents a significant step toward more autonomous learning systems that can improve beyond human-provided data\n\n---\n---\n\n## Low Level\n\nThe paper provides extensive technical details on several key innovations:\n\n**Policy Optimization Algorithm:**\nThey use a variant of online mirror descent with the following key features:\n- Relative entropy regularized policy optimization\n- Off-policy data utilization during optimization\n- L2-regularization applied to log probability ratios\n- No value network (unlike traditional RL approaches)\n\nThe gradient update formula combines policy gradient with regularization:\n```\n∇θ log πθ(yj, zj|x)(r(x, yj, y*) - r̄) - τ/2 ∇θ(log πθ(yj, zj|x) / πθi(yj, zj|x))²\n```\n\n**Partial Rollouts Technical Implementation:**\n- Fixed output token budget to cap trajectory length\n- Unfinished trajectories saved to replay buffer for continuation\n- Asynchronous rollout workers to maximize efficiency\n- Repeat detection to terminate redundant sequences early\n- Segments from different iterations can be combined for training\n\n**Infrastructure Design:**\n- Hybrid deployment using Kubernetes sidecars for training/inference colocation\n- Checkpoint engine manages lifecycle and weight transfers via shared memory\n- Mooncake used for RDMA-based checkpoint transfer between nodes\n- Custom code sandbox with optimizations (crun runtime, cgroup reusing, tmpfs overlay)\n\n**Long Context Scaling Analysis:**\n- Strong correlation observed between response length and problem-solving accuracy\n- More challenging benchmarks show steeper increases in response length\n- Context length acts as an analogue to search depth in planning algorithms\n- Partial rollouts enable scaling to 128k context without memory issues\n\n**Long2Short Methods:**\n1. Model merging: Simple weight averaging between long and short models\n2. Shortest rejection sampling: Sample multiple times, select shortest correct response\n3. DPO training: Use shortest correct as positive, longer as negative samples\n4. Long2short RL: Dedicated RL training phase with aggressive length penalties\n\nThe technical depth demonstrates careful engineering to make RL training with LLMs practical at scale.",
  "tags": ["llm", "llm/rl", "llm/scaling", "llm/reasoning", "ai/company/moonshotai"],
  "links": null
}
```
""",
        "expected": """{
  "title": "KIMI K1.5: Scaling Reinforcement Learning with LLMs",
  "author": "Kimi Team",
  "year": 2025,
  "summary": "## High Level\n\n---\n### What problem is being solved?\n\nThe paper addresses the fundamental limitation of language model pretraining with next token prediction - it is constrained by the amount of available training data. The authors propose scaling reinforcement learning (RL) as a new axis for continued improvement of artificial intelligence, where large language models can scale their training data by learning to explore with rewards rather than being limited to pre-existing static datasets.\n\n---\n### Why is it interesting and nontrivial?\n\nThis work is significant because prior published work has not produced competitive results with RL-based LLM training. The challenge lies in effectively scaling RL training for LLMs to achieve state-of-the-art performance across multiple benchmarks and modalities. The authors demonstrate that long context scaling and improved policy optimization can establish a simplistic yet effective RL framework without relying on complex techniques like Monte Carlo tree search, value functions, or process reward models.\n\n---\n### What they did?\n\nThe Kimi team developed k1.5, a multi-modal LLM trained with RL, incorporating several key innovations:\n\n1. **Long context scaling**: Scaled the context window of RL to 128k tokens with partial rollouts for efficiency\n2. **Improved policy optimization**: Employed a variant of online mirror descent for robust policy optimization\n3. **Simplistic framework**: Established an RL framework without complex techniques like MCTS or value functions\n4. **Multi-modal training**: Jointly trained on text and vision data\n5. **Long2short methods**: Developed techniques to transfer long-CoT capabilities to short-CoT models\n6. **Infrastructure optimization**: Built a large-scale RL training system with hybrid deployment and code sandboxing\n\n---\n### What they found?\n\nThe results demonstrate state-of-the-art performance across multiple benchmarks:\n\n**Long-CoT results (matching OpenAI o1):**\n- AIME 2024: 77.5 (Pass@1)\n- MATH 500: 96.2 (EM)\n- Codeforces: 94th percentile\n- MathVista: 74.9 (Pass@1)\n- MMMU: 70.0 (Pass@1)\n\n**Short-CoT results (outperforming GPT-4o and Claude 3.5 Sonnet):**\n- AIME 2024: 60.8 (up to +550% improvement)\n- MATH 500: 94.6\n- LiveCodeBench: 47.3\n- MMLU: 87.4\n\nThey found that context length is a key dimension for continued scaling of RL with LLMs, and that their approach enables models to exhibit planning, reflection, and correction capabilities through extended contexts.\n\n---\n### Paper Assumptions\n\n- Language model pretraining with next token prediction is fundamentally limited by available training data\n- Scaling reinforcement learning can unlock a new axis for AI improvement by enabling models to generate their own training data through exploration\n- Long context windows are crucial for effective RL training with LLMs\n- Complex techniques like MCTS and value functions are not necessary if context length is sufficiently scaled\n- Multi-modal training can be effectively combined with RL training\n- Test-time computation can be traded off with model performance through long-CoT reasoning\n\n---\n### Broader Connections with Other Work and Thoughts\n\n- This work directly addresses the data wall problem that the AI community faces as high-quality human-generated data becomes scarce\n- The simplistic RL framework contrasts with more complex approaches like those using MCTS (as in AlphaGo/AlphaZero), suggesting that scale and context length might substitute for algorithmic complexity\n- The long2short distillation methods provide a practical solution to the token efficiency problem of long-CoT models\n- The infrastructure contributions (partial rollouts, hybrid deployment) could benefit the broader community working on large-scale RL\n- The success without value functions challenges conventional RL wisdom and suggests that credit assignment in language modeling might work differently than in traditional RL domains\n- This represents a significant step toward more autonomous learning systems that can improve beyond human-provided data\n\n---\n---\n\n## Low Level\n\nThe paper provides extensive technical details on several key innovations:\n\n**Policy Optimization Algorithm:**\nThey use a variant of online mirror descent with the following key features:\n- Relative entropy regularized policy optimization\n- Off-policy data utilization during optimization\n- L2-regularization applied to log probability ratios\n- No value network (unlike traditional RL approaches)\n\nThe gradient update formula combines policy gradient with regularization:\n```\n∇θ log πθ(yj, zj|x)(r(x, yj, y*) - r̄) - τ/2 ∇θ(log πθ(yj, zj|x) / πθi(yj, zj|x))²\n```\n\n**Partial Rollouts Technical Implementation:**\n- Fixed output token budget to cap trajectory length\n- Unfinished trajectories saved to replay buffer for continuation\n- Asynchronous rollout workers to maximize efficiency\n- Repeat detection to terminate redundant sequences early\n- Segments from different iterations can be combined for training\n\n**Infrastructure Design:**\n- Hybrid deployment using Kubernetes sidecars for training/inference colocation\n- Checkpoint engine manages lifecycle and weight transfers via shared memory\n- Mooncake used for RDMA-based checkpoint transfer between nodes\n- Custom code sandbox with optimizations (crun runtime, cgroup reusing, tmpfs overlay)\n\n**Long Context Scaling Analysis:**\n- Strong correlation observed between response length and problem-solving accuracy\n- More challenging benchmarks show steeper increases in response length\n- Context length acts as an analogue to search depth in planning algorithms\n- Partial rollouts enable scaling to 128k context without memory issues\n\n**Long2Short Methods:**\n1. Model merging: Simple weight averaging between long and short models\n2. Shortest rejection sampling: Sample multiple times, select shortest correct response\n3. DPO training: Use shortest correct as positive, longer as negative samples\n4. Long2short RL: Dedicated RL training phase with aggressive length penalties\n\nThe technical depth demonstrates careful engineering to make RL training with LLMs practical at scale.",
  "tags": ["llm", "llm/rl", "llm/scaling", "llm/reasoning", "ai/company/moonshotai"],
  "links": null
}
""",
    },
]


@pytest.mark.parametrize("test_case", JSON_PARSE_TEST_CASES)
def test_parse_json_block(test_case):
    assert parse_json_block(test_case["input"]) == test_case["expected"]
