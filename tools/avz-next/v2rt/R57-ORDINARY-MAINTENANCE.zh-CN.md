# R57：普通存冰、补修与同帧竞争

在 R56 同盘跨轮持久 worker 基础上的普通键控改进。仅改 C++ SDK，不改游戏逻辑、原植物伤害、出怪及存档；需重新编译使用这些头文件的脚本 worker，旧 EXE 不会自动得到改进。主机及游戏版本维持 R56 的兼容协议。

## 使用与边界

通常按 v2rt README 的 C++20/23 方法构建；R57 Windows 验证采用 MSVC `/std:c++latest /EHsc /W4 /WX /utf-8 /D_CRT_SECURE_NO_WARNINGS /O2`。使用指定独立测试存档、已审查脚本、已支持的游戏版本，原样调用已有主机；**自动维护应启用 `--plant-reject --seed-cost`**，前者返回合法位置，后者读取实际所选卡的当前价格，不猜阳光。示例（其他观测参数按需保留）：

```powershell
python tools/avz-next/v2rt/host.py --game <Lawn.exe> --saves <new-test-save> --trusted-script <rebuilt-worker.exe> --select-cards --plant-reject --seed-cost --background
```

- 普通显式 `ACard` 不被自动维护拦截，仍交给原生执行与真实 ACK；已经实际发出的卡（含备选格）、成功的同帧 `ConfirmedCard`、身份绑定咖啡及普通铲触及的格，暂时参与自动维护预订。自动维护不会在同观察帧抢占同卡/同格或已用预算，终态回执与新观测更新后释放。这不是所有高级/未来定时动作的全局预订；未发出的动作不会提前锁资源，同帧在自动维护之后调用的显式操作仍会发送，以游戏真实回执为准。
- 正常/模仿冰菇可按配置在同帧填两个不同原生合法空格，预算足够时才并发；未知价格时不会推断第二次同帧花费安全。`Coffee(r,c)` 优先明确的实际睡眠冰菇（包括列表外），否则临时格逆序、常驻格逆序；同帧只能咖啡已经实测身份，不能凭想象提前唤醒尚未出现的新植物。仅成功咖啡 ACK 才消去临时格，拒绝不计完成。
- 补修优先第一个合法空格，否则选严格小于阈值的最低 HP（平局按列表先后）；不把等于阈值判成待修。已经存在的植物只能按原生合法急救规则补，不擅自铲除健康/不合法的普通植物。
- 白天蘑菇补修选择耗费和准备状态都允许的植物/咖啡，启用 `--seed-cost` 才能完整判断联合阳光需求；未开启时仅按可观测价格与各自原生准备状态判断。种植 ACK 后等待真实植物身份再发咖啡；如果期间显式咖啡使用了卡，自动补修等待新的可用快照，不吞显式回执，不恢复被其他操作真实消耗的卡。等待有 1000 游戏 tick 上限，失败可通过 `Status()` 观察，绝不将两步误称同帧原子事务。循环仍依原生状态选择后续合法维护。该模式保留原版普遍的选择语义，不承诺注入版同步内存/立即卡消费机制的逐 tick 等价。
- 适用已支持的普通场景/选卡/睡眠与补修植物。AvZ1/2 原版还有强制铲种、额外蘑菇类型列表、私有地址/时钟、回放与特殊化能力；不以假 ACK 或作弊写内存冒充这些兼容。详见原兼容说明。

## 上游比对

- AvZ1 220630： [存冰](https://github.com/vector-wlc/AsmVsZombies/blob/4668cbc6de887d677ec6dab2ae0fd8772cf8bc72/src/avz_tick.cpp#L210-L265)、[补修](https://github.com/vector-wlc/AsmVsZombies/blob/4668cbc6de887d677ec6dab2ae0fd8772cf8bc72/src/avz_tick.cpp#L383-L472)。
- AvZ2 241030： [存冰/明确咖啡坐标](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_smart.cpp#L140-L186)、[补修选择](https://github.com/vector-wlc/AsmVsZombies/blob/b964abcc83fffcaa55334a3253abb6781b02772f/src/avz_smart.cpp#L277-L334)。

## 实际回归

`tests/machine-control/R57Maintenance/fixture.cpp` + `check.py`：以真实 C++ worker 接合可控协议快照，精确比较每帧发出的命令，而非只比最终数量；协议快照中的 ACK 是测试输入而非真实游戏证据。

| 场景 | R56 | R57 |
|---|---|---|
| 阳光足够，冰两张都可用 | 同帧仅发一张 | 同帧两张、不同格 |
| 同卡的显式动作/两维护者竞争 | 同帧两笔 | 当帧仅一笔，拒绝后的下一观测可重选 |
| 补修多目标 | 先遇到的伤格 | 有合法空格优先，否则最少 HP |
| HP 正好等于阈值 | 仍发一笔 | 不发 |
| 蘑菇 + 咖啡联合预算不足 | 发植物 | 尚未发植物 |
| 显式咖啡与补修争同卡 | 同帧两笔 | 显式一笔，接受后等待冷却、拒绝后下一观测重选，均用正确身份补修 |
| 按坐标叫醒列表外冰菇 | 回退到列表 | 优先实际明确坐标 |
| 填冰回执刚到，咖啡同刻调用 | 易漏发 | 正确身份已可见时发咖啡 |

Windows 实机独立无炮小测试（不代表完整 20 波无炮）：6 组均通过，10/10 真实终态回执，9 种植成功、1 预期非法池面种植拒绝。观察到两冰同刻成功、低预算只用一张、拒绝下一 tick 合法补种、最低 HP 从 50 修到 4000、联合预算不足未乱种、咖啡真实睡醒。显式位于列表外的原有冰菇实际冰冻事件被观测到。完整实战回归另保留独立运行报告。

精确协议回归复现：从 R56 与本补丁各构建一次测试 worker，分别命名 `build/maintenance56.exe`、`build/maintenance57.exe`（仓库根下），测试必须使用同一个 fixture.cpp 和各自 SDK 的 entry.cpp/include。然后 `python tests/machine-control/R57Maintenance/check.py`，输出 `R57-protocol-result.json`。不得将这些协议输入替代实际游戏回执。
