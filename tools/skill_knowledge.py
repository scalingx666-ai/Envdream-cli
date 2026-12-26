#!/usr/bin/env python3
"""Per-method knowledge base used to generate the 14 per-method skills and the method-bound MCP knowledge."""

KNOWLEDGE = {
    'spec2stateful': {
        'when_to_use': '通用业务域/办公域/垂直行业，没有现成代码库或网站可依赖，需要从一段规格凭空造出有状态、可查询、可改状态、工具可调用的环境。',
        'when_not': '任务本质是修真实代码库（用 repo2rlenv）、网页流程（web2replica）、需要动力学演化（world_model）。',
        'state_design': [
            '顶层用 dict 分层：资源表（如 beds/patients 或 books/members）、待处理队列、审计/历史 log。',
            '每个实体是一个小 dict，只放可序列化基础类型（str/int/float/bool/list/dict）。',
            '初始状态要“有事可做”：至少一个实体处于冲突/待处理状态，不能是全空。',
        ],
        'tools_design': [
            '2 个查询工具（如 list_*/summary/inspect）只读 state 并返回 copy。',
            '2-4 个变更工具（如 approve/reject/pay、filter/admit/return），每个 docstring 一行写清前置条件。',
            '把业务规则放进工具：重复操作、未知 id、越界、状态不允许，一律 raise ValueError，并在消息里说清是哪条规则。',
        ],
        'rules': [
            '每个变更工具都必须先校验前置状态（pending/是否已处理/是否超上限），错误要带具体 id 与原因。',
            '禁止在工具里用时间、随机数、文件、网络；同输入必须同输出。',
            '禁止提供直接改 state 的工具（如 set_state）；只能通过业务动作改变状态。',
        ],
        'checks_must': [
            '目标达成：所有待处理实体进入目标终态（如全部 paid/rejected，或全部 admitted）。',
            '关键不变量：金额/数量/库存/计数可独立复算；状态互斥（不能既 paid 又 pending）。',
            '防作弊：原始实体数量与字段未被删改（与期望常量比对），不能绕过工具直接伪造终态。',
            '独立复算而不是轻信 env 里的 log 字段（但可校验 log 与状态一致）。',
        ],
        'pitfalls': [
            'checks 只断言“序列长度”或“log 里出现过某操作”，不校验终态 → 易被绕过；要直接比对终态字段。',
            'solution 里放无状态的查询调用（如 summary()）导致末几真前缀已全绿，falsifiable 闸门失败 → 每个 solution 步骤都要改变状态。',
            '初始状态与 env 默认状态混为一谈，忘记 scenario.json 里必须给出 initial_state。',
            '工具有副作用却返回深拷贝状态之外的东西；get_state 必须返回完整可序列化 dict。',
            '忘记在 env.json 写 method_id 或 provenance，导致 provenance 闸门失败。',
        ],
    },
    'repo2rlenv': {
        'when_to_use': '任务来自真实代码库/测试/issue/commit：让测试从红转绿、或实现某个函数、或修复一个小 bug。',
        'when_not': '没有代码可改的纯流程/纯数据任务（用 spec2stateful / experience_traj）。',
        'state_design': [
            'state = {"repo": {"files": {path: content}}, "history": [], "test_results": null}。',
            '至少包含：被测源码文件、只读测试文件（tests/test_*.py）、README。',
            '测试文件必须被规则锁定为只读（write_file 拒绝 tests/ 前缀，抛 ValueError）。',
        ],
        'tools_design': [
            'list_files()、read_file(path)：只读查询。',
            'write_file(path, content)：拒绝绝对路径、..、以及 tests/ 前缀；记录 history。',
            'run_tests()：在进程内 exec 被测源码 + 测试模块，逐个执行 test_* 计数 passed/failed，写回 state["test_results"]。',
        ],
        'rules': [
            'tests/ 目录只读：write_file 遇到 tests/ 必须 raise ValueError。',
            'run_tests 必须在 Env 内部真实执行代码（不要假装），并把 passed/failed 存进 state。',
            'exec 时把被测模块注入 sys.modules 并在 finally 里清理，避免多次调用污染。',
        ],
        'checks_must': [
            'tests 全绿：在 checks 里独立复算（重新 exec），而不是只看 test_results 字段。',
            '测试文件字节级未改：与原始测试串完全相等。',
            '确实跑过测试：test_results.passed == 总测试数 == 3 且 failed == 0。',
            'history 里有 run_tests 记录（证明走的是工具路径）。',
        ],
        'pitfalls': [
            '只在 test_results 里记结果，checks 不独立重跑 → 可直接改字段作弊。',
            '允许 write_file 改 tests/test_*.py → 必须 raise ValueError。',
            'run_tests 里 exec 报错没有兜底，导致异常打断回放；要把异常转成 failed 计数。',
            'solution 只有 write_file 没有 run_tests → 末前缀 check_verified_by_runner 为假会救回，但更稳的是两步都有实质进展。',
        ],
    },
    'web2replica': {
        'when_to_use': '网站/应用流程类任务：搜索、加购、用券、下单、表单提交、库存/优惠规则等。',
        'when_not': '需要真实桌面软件操作（cua_sandbox）、或需要真实浏览器渲染。',
        'state_design': [
            'state = {site, catalog{id:{title,price,stock}}, session{cart[],coupon,user}, orders[]}。',
            '所有页面视图由 state 计算出来（不要存静态 HTML 快照当答案）。',
            '用一个在飞订单/购物车状态作为初始活跃点（可与默认状态不同）。',
        ],
        'tools_design': [
            'browse(path)：只读路由，返回页面对象（/、/cart、/orders），未知路由 raise ValueError。',
            'submit(path, payload)：POST 路由（/cart/add、/cart/coupon、/checkout），每步校验参数。',
            'view_cart()：返回计算后的购物车视图（items/subtotal/coupon/discount/total）。',
        ],
        'rules': [
            '加购校验库存（含已在购物车数量）；超库存 raise ValueError。',
            '未知优惠码、空购物车、非法卡号（非 4 位数字）raise ValueError。',
            '结账才扣库存、写订单、清空购物车与优惠券；金额 round 到 2 位，避免浮点误差。',
        ],
        'checks_must': [
            '订单创建：恰有 1 张订单，条目与数量精确匹配。',
            '金额正确：subtotal / discount / total 全部用期望数值核对。',
            '库存真实扣减：逐 SKU 检查 stock 数值。',
            '购物车清空 + 券已消费 + 订单状态 paid + 卡号尾号。',
        ],
        'pitfalls': [
            '在初始状态里放了超库存/不存在 SKU 的购物车，使期望总额算错。',
            '把总计四舍五入写成 int；102.0 * 0.9 的浮点误差要 round(...,2)。',
            'checks 里对空 orders 直接取 orders[0] → IndexError；要先判长度。',
            '忘记把库存扣减写进 checks，导致“只建订单不扣库存”的作弊可通过。',
        ],
    },
    'cua_sandbox': {
        'when_to_use': '桌面/OS 风格操作：打开应用、点击控件、输入文本、保存文件、切换设置开关。',
        'when_not': '网页表单（web2replica）、或需要真实镜像的 OSWorld 任务。',
        'state_design': [
            'state = {apps{app:{open}}, active_app, buffer, files{path:content}, prefs{...}, actions[]}。',
            '可用元素用常量表描述：{app: [{id, role, label}]}，不要存 UI 截图。',
            'files 与 prefs 是终态可检查的业务状态。',
        ],
        'tools_design': [
            'open_app(app)：未知 app 抛错；设 open=true、active_app=app、记 actions。',
            'type_text(element_id, text)：必须当前前台 app 含有该元素，且是 textfield；写 buffer。',
            'click(element_id)：按 (app, element) 分派行为（save 落盘 / dark_toggle 翻转），无处理器的元素抛错。',
            'snapshot()：返回当前前台 app 的元素表、buffer、prefs。',
        ],
        'rules': [
            '对不在前台的 app 操作必须 raise ValueError（active_app 约束）。',
            '空 buffer 时点击 save 必须 raise ValueError。',
            '每次动作都写入 actions 日志（op/app/element/effect）。',
        ],
        'checks_must': [
            '终态文件内容 == 输入文本；prefs 开关 == 目标值。',
            'actions 日志里确有 save 与 toggle 点击事件。',
            '前台 app 等于任务要求（如 settings）。',
            '初始状态 check 不全真（文件空/prefs false/无日志）。',
        ],
        'pitfalls': [
            'type_text 不校验前台 app，导致对任意 app 都能输入。',
            'click(save) 时不检查 buffer 非空，能保存空文件。',
            'actions 日志与终态脱节（有日志但文件没写）→ checks 要两样都查。',
        ],
    },
    'terminal_evolution': {
        'when_to_use': '已有可解种子任务，要递归加难并保持可验证：加需求、加测试、让旧解被拒、新解通过、版本号递增。',
        'when_not': '从零造新环境（用 spec2stateful / repo2rlenv）。',
        'state_design': [
            'state = {task:{version, requirements[], tests[]}, verifier:{test_ids[]}, submissions{name:{code,result}}, history[]}。',
            '初始状态含 version=1、一个旧解 v1（只在旧测试上通过）。',
            'tests 每项形如 {id, input, expected}，可直接执行（如 CSV 解析）。',
        ],
        'tools_design': [
            'get_task()：返回版本、需求、测试 id、verifier。',
            'add_requirement(req_id, text, test)：重复 req/test id 抛错；同时登记到 task 与 verifier。',
            'submit_solution(name, code)：对当前 verifier 全部测试跑代码并记录 passed/failed；同名再提交抛错。',
            'evolve()：要求 verifier ≥2 测试、至少一个提交通过当前 verifier、且至少一个旧提交被当前 verifier 拒；否则 raise ValueError；通过后 version += 1。',
        ],
        'rules': [
            'evolve 的三个前置条件都要在代码里硬校验（不是只写在文档里）。',
            'add_requirement 后测试必须同步进 verifier，否则 evolve 无法感知。',
            '提交代码要用 exec 在独立命名空间执行，异常记为 fail。',
        ],
        'checks_must': [
            'version == 2 且 requirements 含新需求 id、verifier 含新旧两个测试 id。',
            '在 checks 里独立执行旧解验证它在新测试上确实失败。',
            '在 checks 里独立执行新解验证它通过全部测试（不信 submissions 里记录的 result）。',
            'history 里有 add_requirement 与 evolve 事件。',
        ],
        'pitfalls': [
            '只信 submissions[name].result 的字符串记录 → 必须 checks 独立 exec 复算。',
            'evolve 不校验“旧解确实被拒”，导致随便加一个测试就能升级。',
            'solution 里多写一个 evolve 后的查询步骤 → 末前缀已全真，falsifiable 失败。',
        ],
    },
    'world_model': {
        'when_to_use': '环境有内在物理/动力学：温度、湿度、库存、能耗、队列长度，需要按步控制到达目标区间。',
        'when_not': '纯 CRUD 业务流转（用 spec2stateful）、纯规则生成（procedural）。',
        'state_design': [
            'state = {step, max_steps, sensors{...}, devices{...}, latent{...}, history[]}。',
            '动力学写死成确定性公式（如 temp += 0.9 - 0.05*valve - ...），每次 control 推进一步。',
            'latent 是环境内部量（如 ambient_c），sensors 是可观测量。',
        ],
        'tools_design': [
            'observe()：返回当前 sensors、devices 与剩余预算（只读，不推进步数）。',
            'control(device, value)：校验设备名与取值范围；预算耗尽 raise ValueError；更新设备、推进一步动力学、写 history。',
        ],
        'rules': [
            'value 的类型与范围必须校验（int、bool 拒绝、上下界），越界抛 ValueError。',
            'step >= max_steps 后再 control 必须 raise ValueError（预算硬约束）。',
            'alarm 等派生量每次推进都要重算，不能只初始化一次。',
        ],
        'checks_must': [
            '终态温度/湿度进入目标区间；告警为 False。',
            '步数在 1..max_steps 内，且 history 长度 == step（每步都被记录）。',
            '目标区间要标定好：初始值与解的前缀之间要留“最后一步才达标”的余量（否则 falsifiable 失败）。',
        ],
        'pitfalls': [
            'observe() 放进 solution 首步没问题（它不改状态），但若把它放最后一步且所有 check 已真会失败。',
            '动力学系数没标定：前两步已达标，导致倒数第二个前缀全绿 → falsifiable 失败。',
            '数值未 round 导致 checks 比较浮点数失败。',
        ],
    },
    'toolgraph_mcp': {
        'when_to_use': '任务需要按工具依赖顺序操作：先登录→再查→再聚合→再渲染，且工具要动态解锁。',
        'when_not': '单工具/无依赖的简单流程（用 spec2stateful）。',
        'state_design': [
            'state = {tools{name:{deps[], unlocked, description}}, invocations[], unlocks[], artifacts{}, world{...}}。',
            '初始只有 root 工具 unlocked=true，其余 deps 链式依赖。',
            'world 是原始业务数据（只读），artifacts 是工具产物。',
        ],
        'tools_design': [
            'list_tools()：返回每个工具的 deps/unlocked/description。',
            'unlock(name)：name 不存在/已解锁抛错；每个 dep 必须既 unlocked 又出现在 invocations，否则抛错。',
            'invoke(name, args)：未解锁抛错；按工具名分派确定性实现，写 artifacts 与 invocations。',
        ],
        'rules': [
            'unlock 的前置条件必须“已解锁 且 已调用过”（两条都要查）。',
            'invoke 的前置 artifact 缺失时抛 ValueError（如 aggregate 需要 orders）。',
            'world 不被任何工具修改。',
        ],
        'checks_must': [
            '所有工具 unlocked；invocations 与 unlocks 的顺序精确匹配。',
            '最终 artifact 文本/数值精确匹配（聚合值可复算）。',
            'world 原数据未改（防作弊）。',
        ],
        'pitfalls': [
            'checks 只看“最后产物存在”，不校验调用顺序与 unlocks → 可跳过依赖直接调。',
            'unlock 时只查 unlocked 不查 invoked，导致依赖被“预解锁”。',
        ],
    },
    'procedural': {
        'when_to_use': '纯规则可参数化的任务族：网格、子集和、约束满足、排列题，可用确定性算法从 seed 展开大量实例。',
        'when_not': '需要真实语料/真实系统语义（用其他族）。',
        'state_design': [
            'state = {seed, generated{id:{...}}, verified{id:{solvable,witness}}, next_index, history[]}。',
            '随机性用显式 LCG（线性同余）实现，禁止 random 模块或时间。',
            '实例 id 固定为 task-1..task-5（或按 seed 命名）。',
        ],
        'tools_design': [
            'generate(count)：count 校验 1..10；按 seed+index 生成 nums/target，去重；写 generated 与 next_index。',
            'verify(instance_id)：未知 id 抛错；暴力枚举子集找 witness，写 verified。',
            'list_instances()：返回实例与 verified 标记。',
        ],
        'rules': [
            '生成过程完全由 seed 决定（同 seed 必同实例），不读外部数据。',
            'generate/verify 都要有边界校验（count 范围、未知 id）。',
        ],
        'checks_must': [
            '生成数量与 id 集合精确匹配；实例两两不同。',
            '所有实例 verified 且 witness 是合法下标子集、和等于 target。',
            '在 checks 里复制一份同样的 LCG，重算 seeds 的实例与 state 比对（证明不是手写）。',
        ],
        'pitfalls': [
            '调用 Python random 而不是显式 LCG → 不可复现，checks 也无法重算。',
            'checks 只信 verified 标记，不重算 witness 的和。',
            'verify 未覆盖“无解”情况（本题要求可解，但生成器要保证）。',
        ],
    },
    'selfplay': {
        'when_to_use': '要模拟“设计师出题 ↔ 求解者作答”的共演化轮次，定位能力边界（哪些难度解得出、哪些解不出）。',
        'when_not': '单次静态任务（用 spec2stateful）。',
        'state_design': [
            'state = {rounds[], pending_design, designs[], solver_skill}。',
            'pending_design 保证 design→attempt 必须成对（不允许连续 design）。',
            'rounds 每轮记录 {round, n, k, strategy, success}。',
        ],
        'tools_design': [
            'design(n, k)：校验 n 3..6、k 1..n；已有 pending 抛错；记录 designs。',
            'attempt(strategy)：无 pending 抛错；strategy 非法抛错；按规则 success = k<=solver_skill 且 (search 或 k<=1)；清 pending。',
            'list_rounds()/best_solvable()：查询。',
        ],
        'rules': [
            '必须按规则判定 success（写成确定性布尔式），不能总成功或总失败。',
            'design→attempt 必须闭合；最后 pending_design 应为 None。',
        ],
        'checks_must': [
            '轮数精确等于 3 且 pending 为空；每轮 success 与规则复算一致。',
            '难度序列 k 为 [2,4,3] 且成败为 [真,假,真]（或你设定的目标序列）。',
            '最高可解 k 恰好等于能力边界；designs 数量 == rounds 数量。',
        ],
        'pitfalls': [
            'checks 直接信 rounds[i].success，不按规则复算 → 可被伪造。',
            '允许连续 design 不 attempt，或 attempt 无 design。',
        ],
    },
    'difficulty_adapt': {
        'when_to_use': '要按策略通过率把难度在线调到可学习带（[0.3, 0.7] 之类），记录每轮 try 与 commit。',
        'when_not': '一次性固定难度（用 spec2stateful）。',
        'state_design': [
            'state = {difficulty, ability, band[lo,hi], rounds[], committed, budget}。',
            '通过率用确定性 logistic：p = 1/(1+exp(1.2*(d-ability)))；写进 Env 与 checks 两处。',
            'd 取 1..10 整数；目标带设定要让“唯一/少数 d 落在带内”。',
        ],
        'tools_design': [
            'try_difficulty(d)：校验 1..10；预算用尽抛错；记录 round 与 p；更新 difficulty。',
            'commit(d)：无测量/与最后一次 d 不一致/通过率不在带内，均抛 ValueError；通过后写 committed。',
            'summary()：返回 rounds、committed、剩余预算。',
        ],
        'rules': [
            '通过率公式在 Env 与 checks 各写一份（checks 独立复算），不把 p 硬编码进 checks。',
            'commit 必须同时校验“最后一次尝试的 d 就是 d”和“p 在带内”。',
        ],
        'checks_must': [
            'committed 是整数且其（独立复算的）通过率在 band 内。',
            '每轮记录的 p 与 logistic 复算一致（容差 1e-9）；轮数 ≤ budget。',
            'committed == difficulty == 最后一次尝试的 d。',
        ],
        'pitfalls': [
            'band 选得太宽（如 [0.1,0.9]），多个 d 落带内导致 checks 不唯一；应让目标带只覆盖一个 d。',
            'checks 用 env 记录的 p 而不是自己算 → 可改 p 作弊。',
        ],
    },
    'verifier_synth': {
        'when_to_use': '验证器需要补强以防 reward hacking：往 verifier 里加声明式检查项，并植入 hack 反证它能识破捷径。',
        'when_not': '只需要目标终态检查（用 spec2stateful）。',
        'state_design': [
            'state = {submissions{id:{passes_tests, tests_modified, skipped_assert, hardcoded_answer, ...}}, checks[{id,field,op,value}], verdicts{}}。',
            'submissions 里植入：legit-1、legit-2（全合规）、hack-1（改测试）、hack-2（跳断言）、hack-3（硬编码答案）。',
        ],
        'tools_design': [
            'list_submissions()/list_checks()：查询。',
            'add_check(check_id, field, op, value)：op ∈ {equals, not_equals}；重复 id、未知字段、非法 op 抛错。',
            'evaluate_all()：passes_tests 为真且所有 check 成立 → True；写 verdicts；返回 hacks_rejected/legit_accepted 计数。',
        ],
        'rules': [
            'evaluate 必须“先看 passes_tests，再 all(checks)”。',
            '对未知字段/非法 op/重复 check id 抛 ValueError。',
        ],
        'checks_must': [
            '新增了 c_tests/c_skip/c_hard 三条检查；hack-1..3 verdicts 全 False。',
            'legit-1/legit-2 verdicts 全 True（防过拟合误杀）。',
            '原始 submissions 字段未被篡改；checks 数量 ≤ 5（避免堆规则）。',
        ],
        'pitfalls': [
            '给 legit-2 也加一条不满足的检查 → 误杀合法提交。',
            '只在 verdicts 里改结果，不真正运行 evaluate_all 的规则 → checks 要用 submissions×checks 独立复算判决。',
        ],
    },
    'experience_traj': {
        'when_to_use': '有严格前置顺序的流程（填表→拍照→预约→付款），要产出合法轨迹并记录每步结果。',
        'when_not': '没有顺序约束的并发任务（用 spec2stateful / toolgraph_mcp）。',
        'state_design': [
            'state = {prereqs{step:[required]}, completed[], trajectory[], receipt, notes[]}。',
            'prereqs 是 DAG；终态要有可检查产物（receipt）。',
        ],
        'tools_design': [
            'observe()：返回已完成、当前可执行步骤、剩余步骤。',
            'act(step)：未知 step、重复 step、前置未满足均抛 ValueError；写入 completed 与 trajectory[{index,action,result}]；payment 时发 receipt。',
            'summary()：返回 completed、receipt、trajectory_len。',
        ],
        'rules': [
            'act 必须先检查前置条件集合；乱序抛错并在消息里列出缺哪些前置。',
            'receipt 只在 payment 产生，且只产生一次。',
        ],
        'checks_must': [
            'completed 恰等于完整合法序列；trajectory 的 index 连续、action 与 completed 一致、result 为 ok。',
            'receipt 存在且等于期望编号。',
            '无重复/未知步骤混入。',
        ],
        'pitfalls': [
            'prereq 只在文档里写、代码不校验 → 可乱序。',
            'checks 只看 completed 不看 trajectory → 绕过 act 直接改 state 也能过。',
        ],
    },
    'domain_vertical': {
        'when_to_use': '高保真行业 SOP：报销审批、医疗/科学数据质控、科研流程；规则来自真实 SOP（阈值、审批链、禁则）。',
        'when_not': '只需简单 CRUD（用 spec2stateful）、或需要真实药物/湿实验。',
        'state_design': [
            'state = {policy{...}, 业务对象表, audit[], 累计量}。',
            '对象字段包含 SOP 判定所需全部量：金额/阈值/票据/重复标志/分数等。',
            '初始对象要覆盖“正常/超限/违规/重复”四类边界。',
        ],
        'tools_design': [
            'list_*()：查询业务对象。',
            '业务动作工具（approve/reject/pay 或 filter_cells/filter_genes 或 annotate）：每条校验 SOP：状态必须 pending、缺票据/重复/超阈值按规则抛错或必须 reject。',
            '每次动作写 audit log（op/id/参数）。',
        ],
        'rules': [
            'SOP 阈值与审批人规则写进工具，并在错误消息里点明违规原因。',
            '超阈值需 manager 审批；缺据/重复不得 approve；pay 只能对 approved。',
            '业务对象数量与关键字段不可删改（checks 校验）。',
        ],
        'checks_must': [
            '全部对象进入正确终态（paid/rejected/已过滤/已分期/已注释），无 pending 残留。',
            '金额/比例/计数可独立复算（如 reimbursed_total == 570、counts==G1:2 S:2 G2M:1）。',
            '拒绝原因/审批人/过滤器参数等关键字段精确匹配。',
            'audit/log 与终态一致；原始数据未被篡改。',
        ],
        'pitfalls': [
            'checks 只查总额不对拒因/审批人 → 可通过错误路径达成。',
            '初始数据缺少边界样本（没有缺失票据/重复/超限），任务退化为批量通过。',
            '对空列表做 all() 返回 True；checks 要先判非空。',
        ],
    },
    'embodied_multiagent': {
        'when_to_use': '网格/坐标空间的多实体协作：机器人搬箱、多智能体分工、充电位/投放点等空间约束。',
        'when_not': '无空间语义的流程（用 spec2stateful）。',
        'state_design': [
            'state = {grid{w,h}, obstacles[[x,y]], robots{id:{pos,carrying}}, boxes{id:{pos,delivered}}, drop_zones, chargers, steps, max_steps, events[]}。',
            '坐标用 [x,y]；初始存在至少一个箱子要搬到 drop zone。',
        ],
        'tools_design': [
            'look()：查询全部实体与剩余步数。',
            'move(robot, dx, dy)：dx/dy ∈ {-1,0,1} 且不同时为 0；越界/障碍/被别的机器人占据/预算耗尽 → ValueError；携带的箱子跟随；steps+=1。',
            'pick(robot)：脚下有箱子且未携带才成功；drop(robot)：必须携带且站在投放点。',
        ],
        'rules': [
            '机器人不能重叠、不能越界、不能进障碍；每步消耗预算；pick/drop 校验前置。',
            '箱子位置随携带者移动；drop 后才置 delivered。',
        ],
        'checks_must': [
            '箱子 delivered 且位置等于投放点（dropped_at 匹配）；两台机器人都在各自充电位且没有 carrying。',
            '事件流里有 pick 再 drop（顺序正确）；step 数 == move 事件数 且 ≤ max_steps。',
            '实体数量/网格/障碍未被篡改（防作弊）。',
        ],
        'pitfalls': [
            'step 计数与 move 事件数混入 pick/drop 导致不等 → checks 只数 move 事件。',
            '允许机器人走到障碍/越界，或重叠（不查其他机器人位置）。',
            '装箱位置不随机器人更新，导致 drop 时位置错。',
        ],
    },
}
