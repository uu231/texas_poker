可以。下面我给你一份**可以直接丢给 Codex 的开发流程/任务书**。重点是：**先做能跑通的模拟器，不要一开始做训练，不要一开始做花哨 UI，不要让 LLM 自己当裁判。**

Codex 本身适合这种项目，因为官方说明它可以读代码、改代码、运行命令、debug、review，你可以让它一步步搭项目，而不是一次性生成一坨不可维护的代码。([OpenAI开发者][1])

---

# 一、总目标

项目名可以叫：

```text
dawnwar-agent
```

中文名：

```text
战至天明 AI 模拟器
```

目标：

> 实现一个 4 人不完全信息扑克牌交易博弈模拟器。
> 四个 AI agent 自动完成发牌、交易、信息声明、锁牌、暗弃、翻牌下注、摊牌结算。
> 第一版不训练 RL，使用规则型 agent + 可选 GPT/Gemini API agent。

核心原则：

```text
Game Engine 是上帝视角，负责真实规则。
Agent 只能看到自己的 Observation。
LLM 只能输出 JSON 动作，不能直接修改游戏状态。
Validator 负责判断动作是否合法、信息是否真实、是否罚款。
```

---

# 二、第一版 MVP 范围

第一版不要追求完整社交体验。先实现这些：

```text
1. 四人发牌
2. 每人 10 张初始手牌
3. 牌山剩余 12 张
4. 交易阶段支持结构化交易
5. 支持公开展示手牌
6. 支持锁牌
7. 每人暗弃 5 张，保留 5 张
8. 发 5 张公牌
9. 简化下注或先跳过下注
10. 10 张选 5 张比最大牌型
11. 结算赢家
12. 四个 agent 自动跑完整局
```

我建议**第一版先跳过复杂翻后下注**，或者只实现极简下注：

```text
check / bet fixed amount / call / fold
```

因为真正复杂的是交易阶段。下注可以第二版再补。

---

# 三、推荐技术栈

```text
语言：Python 3.11+
数据模型：pydantic 或 dataclasses
测试：pytest
命令行模拟：rich / argparse
API agent：OpenAI API 或 Gemini API
前端可选：Streamlit
```

OpenAI API 这边，你要用 **Structured Outputs / function calling**，因为 OpenAI 文档说明 Structured Outputs 可以通过 function calling 或 JSON schema response format 使用；function calling 适合把模型连接到你自己的应用函数、数据和工具。([OpenAI开发者][2]) Gemini 也支持 function calling，并且有 `VALIDATED` / `ANY` 等模式来约束函数调用和 schema adherence；Gemini 文档也区分了 function calling 和 structured outputs 的用途。([Google AI for Developers][3])

---

# 四、项目目录结构

让 Codex 按这个结构建：

```text
dawnwar-agent/
├── pyproject.toml
├── README.md
├── .env.example
├── src/
│   └── dawnwar/
│       ├── __init__.py
│       ├── cards.py              # Card, Deck, 牌面分类
│       ├── rules.py              # 游戏常量、阶段、合法性规则
│       ├── state.py              # GameState, PlayerState, Observation
│       ├── evaluator.py          # 扑克牌型评估
│       ├── actions.py            # 所有结构化动作
│       ├── validator.py          # 动作合法性、交易真实性、罚款
│       ├── engine.py             # 游戏主循环
│       ├── observation.py        # 从 GameState 生成玩家视角
│       ├── agents/
│       │   ├── base.py           # Agent 抽象类
│       │   ├── random_agent.py   # 随机 agent
│       │   ├── heuristic_agent.py# 规则型 agent
│       │   └── llm_agent.py      # GPT/Gemini agent
│       ├── llm/
│       │   ├── schemas.py        # LLM 输出 JSON schema
│       │   ├── openai_client.py
│       │   └── gemini_client.py
│       ├── simulation.py         # 跑一局/跑多局
│       └── cli.py                # 命令行入口
└── tests/
    ├── test_cards.py
    ├── test_deck.py
    ├── test_evaluator.py
    ├── test_trade_validation.py
    ├── test_observation_privacy.py
    ├── test_engine_flow.py
    └── test_agents.py
```

---

# 五、核心数据模型

## 1. Card

牌要有唯一表示：

```python
@dataclass(frozen=True)
class Card:
    rank: str  # "2","3","4","5","6","7","8","9","T","J","Q","K","A"
    suit: str  # "S","H","D","C"
```

建议统一显示：

```text
AS = A♠
KH = K♥
TD = T♦
3C = 3♣
```

## 2. 牌面分类函数

必须实现这些函数：

```python
def is_small(card): ...
def is_middle(card): ...
def is_big(card): ...
def is_min_rank(card): ...
def is_max_rank(card): ...
def is_number_card(card): ...
def is_face_card(card): ...
def is_prime_card(card): ...
def is_composite_card(card): ...
def is_even_card(card): ...
def is_odd_card(card): ...
def is_red(card): ...
def is_black(card): ...
```

注意几个坑：

```text
A 不属于奇数，也不属于偶数。
Q 属于偶数。
T 属于偶数，也属于合数，也属于数字牌。
6 是合数，但不在“数字牌”定义里。
```

你这个规则里“数字牌”定义是：

```text
2,3,4,5,7,8,9,T
```

这里故意不包含 6。Codex 必须严格照你的说明书写，不要按常识乱改。

---

# 六、GameState 和 Observation

## GameState：真实状态

```python
@dataclass
class GameState:
    phase: Phase
    deck: list[Card]
    hands: dict[PlayerId, list[Card]]
    kept_cards: dict[PlayerId, list[Card]]
    discarded_cards: dict[PlayerId, list[Card]]
    board: list[Card]
    stacks: dict[PlayerId, int]
    pot: int
    current_bets: dict[PlayerId, int]
    folded: set[PlayerId]
    locked: set[PlayerId]
    revealed_cards: dict[PlayerId, list[Card]]
    public_claims: list[PublicClaim]
    private_trade_logs: dict[PlayerId, list[TradeRecord]]
    confidential_cards: dict[PlayerId, list[ConfidentialCardRecord]]
    action_log: list[ActionLogEntry]
```

## Observation：玩家视角

```python
@dataclass
class Observation:
    player: PlayerId
    phase: Phase
    my_hand: list[Card]
    my_kept_cards: list[Card] | None
    board: list[Card]
    pot: int
    stacks: dict[PlayerId, int]
    folded: set[PlayerId]
    locked: set[PlayerId]
    revealed_cards: dict[PlayerId, list[Card]]
    public_claims: list[PublicClaim]
    my_private_trade_log: list[TradeRecord]
    legal_actions: list[str]
```

**关键测试：**

```text
Observation 里绝对不能出现其他玩家的 hidden hand。
Observation 里绝对不能出现牌山 deck 的具体内容。
Observation 里只能包含该玩家自己知道的交易细节。
```

---

# 七、动作系统

所有 agent 都必须返回统一 Action。

建议定义这些动作：

```python
class ActionType(str, Enum):
    PROPOSE_TRADE = "propose_trade"
    ACCEPT_TRADE = "accept_trade"
    REJECT_TRADE = "reject_trade"
    PROPOSE_INFO_TRADE = "propose_info_trade"
    REQUEST_INSPECTION = "request_inspection"
    REVEAL_CARDS = "reveal_cards"
    LOCK_HAND = "lock_hand"
    DISCARD = "discard"
    CHECK = "check"
    BET = "bet"
    CALL = "call"
    RAISE = "raise"
    FOLD = "fold"
    PASS = "pass"
```

第一版可以简化成：

```text
propose_trade
reveal_cards
lock_hand
discard
check
bet
call
fold
pass
```

---

# 八、交易动作 JSON

交易必须结构化。

示例：

```json
{
  "action": "propose_trade",
  "target": "BB",
  "offer_cards": ["7H"],
  "request": {
    "count": 1,
    "condition": {
      "color": "black",
      "rank_class": "big"
    }
  },
  "public_message": "我给你一张红色数字牌，换你一张黑色大牌。"
}
```

Validator 检查：

```text
1. offer_cards 是否属于当前玩家
2. offer_cards 是否真的满足 public_message 中的描述
3. request.count 是否等于 offer_cards 数量
4. 交易后双方手牌数是否仍然为 10
5. 对方给出的牌是否满足 request.condition
6. 是否违反刚交易牌不得公开的限制
```

---

# 九、信息声明 JSON

信息交易也不要让模型自由写。

示例：

```json
{
  "action": "propose_info_trade",
  "target": "UTG",
  "offer_cards": ["4C"],
  "info_request": {
    "type": "count_cards",
    "zone": "self_hand",
    "condition": {
      "suit": "S",
      "rank_gt": "7"
    }
  },
  "public_message": "我给你 4C，你告诉我你当前手里比 7 大的黑桃数量。"
}
```

回答信息：

```json
{
  "action": "answer_info_trade",
  "target": "SB",
  "claim": {
    "type": "count_cards",
    "zone": "self_hand",
    "condition": {
      "suit": "S",
      "rank_gt": "7"
    },
    "equals": 2
  },
  "public_message": "我当前手里比 7 大的黑桃数量是 2。"
}
```

Validator 必须检查：

```text
claim 是否真实。
若正式交易中的 claim 为假，立即终止交易并罚 10bb。
```

---

# 十、LLM agent 设计

LLM 不能直接改状态，只能接收 observation，输出 action JSON。

## LLM 输入模板

```text
你是「战至天明」四人局中的一个 AI 玩家。

你的目标：
最大化自己的最终筹码 EV。

重要规则：
1. 你只能根据 observation 中的信息决策。
2. 你不知道其他玩家隐藏手牌。
3. 你不知道牌山顺序。
4. 非正式闲聊可以虚张声势。
5. 但正式交易中的牌面描述和信息声明必须字面真实。
6. 你必须只输出符合 schema 的 JSON。
7. 不要输出解释文字。

你的 observation：
{observation_json}

你当前可用动作：
{legal_actions}

请输出一个动作 JSON。
```

## LLM 输出 schema

第一版强制这几类之一：

```json
{
  "action": "pass",
  "reason": "string"
}
```

```json
{
  "action": "lock_hand",
  "reason": "string"
}
```

```json
{
  "action": "reveal_cards",
  "cards": ["AS"],
  "public_message": "string"
}
```

```json
{
  "action": "propose_trade",
  "target": "BB",
  "offer_cards": ["7H"],
  "request": {
    "count": 1,
    "condition": {
      "color": "black",
      "rank_class": "big"
    }
  },
  "public_message": "string"
}
```

```json
{
  "action": "discard",
  "cards": ["2C", "4D", "7S", "9H", "KC"],
  "reason": "string"
}
```

---

# 十一、牌型评估器

因为最后是：

```text
玩家保留 5 张暗牌 + 公牌 5 张 = 10 张
从中任选 5 张组成最大牌型
```

所以 evaluator 要做：

```python
def best_5_of_10(cards: list[Card]) -> HandRank:
    assert len(cards) == 10
    best = None
    for combo in combinations(cards, 5):
        rank = evaluate_5_cards(combo)
        best = max(best, rank)
    return best
```

需要支持标准牌型：

```text
皇家同花顺
同花顺
四条
葫芦
同花
顺子
三条
两对
一对
高牌
```

第一版建议自己实现 evaluator，原因是你只需要 5 张牌评估，代码可控，测试容易。等跑通后再考虑换成高性能库。

---

# 十二、游戏流程引擎

主流程：

```python
def run_game(seed: int | None = None):
    setup_game()
    collect_ante()
    deal_10_cards_each()

    while trading_not_finished():
        current_player = get_next_player()
        obs = make_observation(state, current_player)
        action = agents[current_player].act(obs)
        result = validator.validate_and_apply(state, current_player, action)
        log(result)

    for player in players:
        obs = make_observation(state, player)
        action = agents[player].act(obs)
        validate_discard_exactly_5(action)
        apply_discard(action)

    deal_flop()
    betting_round()

    deal_turn()
    betting_round()

    deal_river()
    betting_round()

    showdown()
    settle_pot()
```

交易结束条件第一版可以简化：

```text
1. 全部玩家都 lock_hand
或者
2. 达到 max_trading_turns，比如 40 次行动
或者
3. 连续 8 次 pass
```

因为真实规则里的 30 分钟不适合模拟器第一版。

---

# 十三、Agent 分阶段实现

## 1. RandomAgent

用于测试引擎是否能跑通。

行为：

```text
交易阶段随机 pass / lock / reveal
弃牌阶段随机弃 5 张
下注阶段随机 check/call/fold
```

## 2. HeuristicAgent

简单变聪明：

```text
1. 优先保留对子、三条、同花、顺子潜力
2. 低价值孤张优先拿去交易
3. 如果手牌已经很强，减少交易
4. 如果接近同花，向别人要同花色牌
5. 如果接近顺子，向别人要连接张
6. 暗弃时保留能形成最大组合的 5 张
```

## 3. LLMAgent

流程：

```text
1. 接收 Observation
2. 转成 JSON
3. 调用 OpenAI 或 Gemini
4. 解析返回 action
5. 本地 schema validate
6. 如果非法，fallback 到 HeuristicAgent
```

LLM 调用失败时不要崩：

```text
API timeout -> fallback
JSON parse error -> fallback
非法动作 -> fallback
试图展示不属于自己的牌 -> fallback
```

---

# 十四、测试清单

让 Codex 必须写测试。

## cards 测试

```text
A 不是奇数
A 不是偶数
Q 是偶数
T 是偶数
T 是合数
6 是合数
6 不是数字牌
J/Q/K 是人头牌
红桃/方块是红色
黑桃/梅花是黑色
```

## deck 测试

```text
一副牌正好 52 张
没有重复牌
发给 4 人各 10 张后，牌山剩余 12 张
```

## observation 测试

```text
SB observation 包含 SB 手牌
SB observation 不包含 BB/UTG/D 隐藏手牌
SB observation 不包含 deck 顺序
公开展示牌对所有人可见
私密交易日志只对交易双方可见
```

## trade validation 测试

```text
不能交易自己没有的牌
不能 N 对 M 不等量交易
交易后双方必须仍为 10 张
描述错误触发 10bb 罚款
合法交易正确交换牌
刚交易获得的保密牌不能未经许可 reveal
```

## discard 测试

```text
必须弃正好 5 张
不能弃自己没有的牌
弃牌后 kept_cards 正好 5 张
discarded_cards 对其他玩家不可见
```

## evaluator 测试

```text
皇家同花顺 > 同花顺
同花顺 > 四条
四条 > 葫芦
葫芦 > 同花
同花 > 顺子
顺子 > 三条
三条 > 两对
两对 > 一对
一对 > 高牌
```

## engine 测试

```text
完整游戏能从 setup 跑到 showdown
总牌数守恒：玩家手牌 + 暗弃 + 牌山 + 公牌 = 52
底池和筹码守恒
赢家获得底池
```

---

# 十五、给 Codex 的第一条总 Prompt

你可以直接复制这段给 Codex：

```text
请创建一个 Python 3.11+ 项目，项目名为 dawnwar-agent，实现「战至天明」四人 AI 模拟器的 MVP。

核心目标：
实现一个可命令行运行的四人扑克牌交易博弈模拟器。游戏基于 52 张标准牌，无大小王。四名玩家为 SB, BB, UTG, D。每人初始 100bb，每局 ante 10bb，开局每人发 10 张，牌山剩 12 张。交易阶段后每人暗弃 5 张，保留 5 张。之后发 5 张公牌，玩家用自己的 5 张保留牌 + 5 张公牌共 10 张里任选 5 张组成最大牌型，比较胜负，赢家拿底池。

请严格实现以下原则：
1. GameState 是上帝视角，保存所有真实信息。
2. Agent 只能收到 Observation，不能看到其他人的隐藏手牌，也不能看到牌山顺序。
3. 所有 agent 动作必须是结构化 Action，不允许直接修改 GameState。
4. Validator 负责验证动作是否合法，并应用状态更新。
5. 第一版先实现 RandomAgent 和 HeuristicAgent，不需要接真实 LLM API，但要预留 LLMAgent 接口。
6. 请写完整 pytest 测试，尤其测试 observation privacy、牌面分类、交易合法性、弃牌、牌型比较、完整游戏流程。
7. 请使用清晰模块化结构，按以下目录创建文件：

src/dawnwar/cards.py
src/dawnwar/rules.py
src/dawnwar/state.py
src/dawnwar/actions.py
src/dawnwar/validator.py
src/dawnwar/evaluator.py
src/dawnwar/observation.py
src/dawnwar/engine.py
src/dawnwar/agents/base.py
src/dawnwar/agents/random_agent.py
src/dawnwar/agents/heuristic_agent.py
src/dawnwar/agents/llm_agent.py
src/dawnwar/simulation.py
src/dawnwar/cli.py
tests/

牌面分类必须严格遵守：
小牌：2,3,4,5
中牌：6,7,8,9,T
大牌：J,Q,K,A
数字牌：2,3,4,5,7,8,9,T
人头牌：J,Q,K
质数牌：2,3,5,7
合数牌：4,6,8,9,T
偶数牌：2,4,6,8,T,Q，A 不属于偶数
奇数牌：3,5,7,9,J,K，A 不属于奇数
红色：H,D
黑色：S,C

第一版交易阶段支持：
- pass
- lock_hand
- reveal_cards
- propose_trade

交易要求：
- 只能交易自己持有的牌
- 交易必须等量
- 交易后每人手牌仍为 10 张
- 交易描述如果与实际给出的牌不一致，交易终止，违规方赔偿 10bb
- 公开展示只能展示自己当前拥有、且不违反保密限制的牌

第一版信息交易可以先只建数据结构，不强制完整实现复杂暗号。

第一版下注阶段可以简化：
- 如果所有人都未 fold，直接 showdown
- 或实现 check/fold/call 的极简流程
优先保证完整游戏能跑通。

命令行入口：
python -m dawnwar.cli --games 1 --seed 42

输出内容：
- 发牌摘要，只显示每个玩家自己的日志时不能泄露其他人手牌
- 交易阶段动作日志
- 弃牌阶段日志
- 公牌
- 每个玩家最终最佳牌型
- 赢家和底池结算

请先生成项目结构和核心代码，然后运行 pytest，修复所有失败测试。
```

---

# 十六、第二条 Prompt：让 Codex 加 LLM agent

等第一版规则引擎跑通后，再给 Codex：

```text
现在请为 dawnwar-agent 添加 LLMAgent。

要求：
1. LLMAgent 不直接访问 GameState，只能接收 Observation。
2. LLMAgent 将 Observation 序列化为 JSON，调用一个 LLMClient。
3. 实现 LLMClient 抽象类，以及 OpenAIClient 和 GeminiClient 两个占位实现。
4. OpenAIClient 从环境变量 OPENAI_API_KEY 读取 key。
5. GeminiClient 从环境变量 GEMINI_API_KEY 读取 key。
6. LLMAgent 要求模型只返回符合 Action schema 的 JSON。
7. 如果 API 调用失败、JSON 解析失败、schema validation 失败、动作被 Validator 判定非法，则 fallback 到 HeuristicAgent。
8. 不要把其他玩家隐藏手牌、deck 顺序、暗弃牌传给 LLM。
9. 添加 tests/test_llm_agent_privacy.py，确保传给 LLM 的 payload 不包含 hidden hands 和 deck。
10. 不需要真实调用 API，测试中使用 fake LLM client。
```

---

# 十七、第三条 Prompt：让 Codex 做 Monte Carlo 胜率估计

LLM 有了以后，再加计算模块：

```text
请添加 Monte Carlo equity estimator。

目标：
给定某个玩家的 Observation，估算该玩家当前在 showdown 的胜率。

要求：
1. 不得使用 GameState 中的真实 hidden information。
2. 根据玩家已知牌、公开牌、公开 claim 构造未知牌池。
3. 第一版可以忽略复杂 claim，只基于已知牌排除不可能牌。
4. 随机采样其他玩家可能手牌和牌山。
5. 对每次采样，模拟公牌补全和 showdown。
6. 返回 win_rate, tie_rate, lose_rate。
7. HeuristicAgent 和 LLMAgent 的 prompt 中可以接收 equity_summary。
8. 写 pytest，保证 estimator 不泄露真实隐藏牌。
```

---

# 十八、第四条 Prompt：加 Streamlit 可视化

等命令行稳定后：

```text
请添加 Streamlit 前端 app.py。

功能：
1. 可以选择 seed。
2. 可以点击 Run One Game。
3. 显示游戏阶段日志。
4. 显示公开信息：公牌、公开展示牌、公开声明、底池、筹码。
5. 可以切换查看某个 agent 的 Observation，但不能显示上帝视角，除非打开 debug mode。
6. debug mode 默认关闭。
7. 添加 requirements 中的 streamlit。
```

---

# 十九、最重要的开发顺序

你不要让 Codex 一次写完全部。按这个顺序最稳：

```text
Step 1：cards.py + deck + tests
Step 2：state.py + observation.py + privacy tests
Step 3：actions.py + validator.py + trade tests
Step 4：evaluator.py + hand rank tests
Step 5：engine.py + full game flow tests
Step 6：random_agent.py + heuristic_agent.py
Step 7：cli.py
Step 8：llm_agent.py
Step 9：monte_carlo.py
Step 10：streamlit UI
```

---

# 二十、你这个项目最容易崩的地方

Codex 实现时你要盯这几个点：

## 1. 信息泄露

最大 bug 是：

```text
Agent 偷看到了 GameState.hands。
```

所以必须有测试：

```text
Observation JSON 里不能包含其他人的手牌。
```

## 2. 牌面分类按常识写错

尤其是：

```text
6 不是数字牌
Q 是偶数
A 不是奇数也不是偶数
```

## 3. 交易描述和实际牌不一致

正式交易中：

```text
“我给你一张红色大牌”
```

但实际给了：

```text
7H
```

这应该触发罚款，因为 7H 是红色，但不是大牌。

## 4. LLM 输出非法动作

LLM 经常会输出：

```text
我想换一张强牌
```

但不是合法 JSON。必须 fallback。

## 5. 10 张选 5 张评估错误

不能只用保留 5 张比牌。最终是：

```text
保留 5 张 + 公牌 5 张 = 10 张
任选 5 张最大组合。
```

---

# 二十一、最终你要的版本路线

```text
v0.1：纯规则模拟器，RandomAgent 跑通
v0.2：HeuristicAgent，有基本交易和弃牌策略
v0.3：加入完整牌型 evaluator
v0.4：加入 LLMAgent，但不训练
v0.5：加入 Monte Carlo 胜率估计
v0.6：加入 Streamlit 可视化
v0.7：加入更复杂信息交易和暗号表达
v1.0：完整交易 + 弃牌 + 下注 + 摊牌模拟
```

最关键的一句是：

> **Codex 负责写工程代码，GPT/Gemini API 负责 agent 决策，Python Validator 负责规则裁判。**

你真正要让 Codex 先实现的是**裁判系统**，不是“聪明 AI”。没有裁判，LLM agent 一定会乱玩、偷看、胡说、改规则。

[1]: https://developers.openai.com/codex "Codex | OpenAI Developers"
[2]: https://developers.openai.com/api/docs/guides/function-calling?utm_source=chatgpt.com "Function calling | OpenAI API"
[3]: https://ai.google.dev/gemini-api/docs/function-calling "Gemini API  |  Google AI for Developers"
