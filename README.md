# EncoBuds —— OPPO / OnePlus / realme 耳机控制（降噪 / 通透 / 游戏模式…）

本目录是逆向后写的控制工具，直接和耳机说 HeyMelody（欢律）用的那套私有协议，
不依赖手机 / Windows。

真机验证环境：Arch Linux，BlueZ 5.88，耳机 `60:16:F3:00:59:D4`（产品 ID `06C410`）。

## 目录结构

| 路径 | 作用 |
| --- | --- |
| `encobuds` | 主启动脚本，直接用系统 Python 运行源码（无需安装） |
| `enco` | 兼容别名，等同 `encobuds` |
| `pyproject.toml` | 标准 Python 项目定义（零第三方依赖，只用标准库；可选 pip 安装） |
| `src/enco/cli.py` | 命令行工具全部逻辑（协议 + 命令） |
| `tools/probe.py` | 只读协议探测 |
| `tools/anc_test.py` | 写降噪档位并回读 |
| `tools/dual.py` | `0x0429` 双设备连接/断开实验脚本 |
| `tools/sdp_channels.py` | 列 SDP 记录 / 找厂商 RFCOMM 通道 |

## 运行方式（Python）

不需要 uv，也不需要先建虚拟环境，系统 Python（>=3.10）直接跑：

```sh
./encobuds status                  # 推荐：项目自带启动脚本
python3 encobuds status            # 同上，显式用 python3
python3 src/enco/cli.py status     # 等价，不经过启动脚本
./enco status                      # 兼容别名
```

如果 `./encobuds` 提示没有执行权限：

```sh
chmod +x encobuds enco
```

**必须用发行版自带的 Python**。python-build-standalone（uv 下载的那种）编译时
关掉了蓝牙 socket，`socket.AF_BLUETOOTH` 根本不存在（会直接 AttributeError）。
Arch 的 `/usr/bin/python3` 实测可用。

想装成全局命令（可选，用标准 pip，不涉及 uv）：

```sh
python3 -m venv .venv
.venv/bin/pip install -e .
ln -sf "$PWD/.venv/bin/encobuds" ~/.local/bin/encobuds   # 或把 .venv/bin 加进 PATH
```

开发脚本直接用同一个 Python：

```sh
python3 tools/probe.py
python3 tools/dual.py connect D8:CC:98:78:EB:E0
python3 tools/sdp_channels.py
```

## 用法

以下命令都在本目录执行（`./encobuds` 可换成 `python3 src/enco/cli.py`，`./enco` 是兼容别名）：

```sh
./encobuds                   # 状态：模式 / 电量 / 游戏模式 / 固件
./encobuds off               # 关闭
./encobuds anc               # 降噪（回到上次的降噪档位）
./encobuds anc deep          # 深度降噪
./encobuds anc mid           # 中度降噪
./encobuds anc light         # 轻度降噪
./encobuds anc smart         # 智能降噪
./encobuds trans             # 通透
./encobuds trans adaptive    # 自适应通透
./encobuds cycle             # 关闭 → 智能降噪 → 通透 → 关闭
./encobuds game on|off|toggle # 游戏低延迟模式
./encobuds volume [1-10]     # 提示音音量（不带参数=读取）
./encobuds find on|off       # 让耳机响铃 / 停止
./encobuds devices           # 耳机记住的设备列表（双设备连接）
./encobuds connect Fone      # 把第二路连接切到某台设备（自动踢掉另一台）
./encobuds disconnect Fone   # 断开某个已连接设备
./encobuds remove Fone --yes # 让耳机忘记某台设备（不可逆）
./encobuds menu              # 图形选择菜单（zenity）
./encobuds battery           # 电量 JSON
./encobuds --json status     # 完整状态 JSON（插件用）
./encobuds --mac AA:BB:CC:DD:EE:FF --json status   # 临时覆盖 MAC
```

没有终端（脚本/快捷键调用）时，切换结果会通过 Noctalia 通知显示；
设置 `ENCO_NO_NOTIFY=1` 可关闭。`--json` 模式下不会自己发通知，由调用方决定。

## JSON 输出

`--json` 给 GUI 前端用，所有命令都在 stdout 打一个对象，失败时 `ok=false`
并带 `error`（退出码仍按原来的约定）：

```json
$ ./encobuds --json status
{"ok": true, "mac": "60:16:F3:00:59:D4", "channel": 5, "mode": 7,
 "mode_name": "智能降噪",
 "battery": {"left": {"level": 100, "charging": false},
             "right": {"level": 100, "charging": false}},
 "features": {"40": 0, "6": 1}, "game": false, "volume": 8,
 "devices": [{"mac": "68:34:21:09:26:25", "name": "MateBook",
              "state": 2, "connected": true, "current": true,
              "primary_audio": true, "playing": true, "type": 2}],
 "product": "06C410", "firmware": "1,2,161,2,2,161,3,1,01,3,2,105"}
```

- `status` 一次把模式、电量、游戏模式、提示音音量、设备列表（`0x0112`）
  全部读回来，供插件一次渲染。
- `battery` / `devices` / 模式切换 / `game` / `volume` / `find` / 双设备动作
  都有对应的 JSON 形式。
- `--mac` 和 `--channel` 是全局参数，可放在子命令前后。

## Noctalia 插件

`~/.agent/noctalia-plugins/encobuds/` 是配套的 Noctalia 插件（id
`fish/encobuds`，已启用）：

- 状态栏组件：模式图标 + 模式简称 + 较低一侧电量；左键打开面板，右键或
  滚轮切换 关闭 → 智能降噪 → 通透。
- 面板：左右/充电盒电量、聆听模式、游戏模式、提示音音量、响铃寻找、
  耳机记住的设备（连接/断开）。
- 服务：只由它连接耳机，按 `refresh_seconds`（默认 30 秒）跑一次
  `encobuds --json status`，其他 entry 只读写 `noctalia.state`
  （`encobuds.state` / `encobuds.cmd`）。
- EncoBuds CLI 路径自动探测顺序：`~/.agent/EncoBuds/encobuds`（或 `enco`）→
  `~/.local/bin/encobuds` / `enco` → `PATH` → 用系统 Python 运行项目脚本；
  也可以在插件设置里手动填写。

代码在 `plugin.toml` / `service.luau` / `bar.luau` / `panel.luau`，
翻译在 `translations/`。改完脚本会自动热重载。

## 协议要点（踩过的坑）

- 传输：**蓝牙经典 RFCOMM**（不是 BLE GATT），帧格式
  `AA <varint 长度> 00 00 <cmd LE16> <seq> <payload长度 LE16> <payload>`
- **控制通道不是固定 15**。本机用 SDP 查厂商服务
  `0000079a-d102-11e1-9b23-00025b00a5a5`，其协议描述符给出的 RFCOMM 通道是 **5**
  （15 会 `Connection refused`；通道 1/4 能连上但不回包）。
  `encobuds` 会先做 SDP 查询，再回退到 15/5/4/12/1，并用「电量查询有没有回复」验证。
- 电量查询 `0x0106` → `00 <count> (设备号, bit7=充电|电量%)*`
- 降噪查询 `0x010C` payload `01 01` → `00 01 01 <位图 LE16>`，**位图是 `1<<档位号`**
- 降噪设置 `0x0404` payload `01 01 <位图 LE16>`；ack `0x8404 00` 不代表生效，必须回读
- 本机实测档位（Air5 Pro）：

  | 写入 | 上报 | 含义 |
  | --- | --- | --- |
  | 0 / 3 | 3 | 关闭 |
  | 1 | 上次档位 | 降噪（父） |
  | 2 | 8 | 通透（父） |
  | 4 | 4 | 深度降噪 |
  | 5 | 5 | 中度降噪 |
  | 6 | 6 | 轻度降噪 |
  | 7 | 7 | 智能降噪 |
  | 8 | 8 | 通透 |
  | 9 | 9 | 自适应通透 |
  | 10–14 | 9 | 不支持，回落到自适应通透 |

- 批量特性查询 `0x010D` 的 payload 是 **`[数量][特性ID...]`**（例如 `02 28 06`）。
  游戏模式 = 特性 `0x28`；`0x06` 是低延迟。
- 提示音音量：读 `0x0130`，写 `0x0427 <1-10>`（ack 会回显值）。
- 设备列表 `0x0112`（也是推送事件 `0x0204 06`）：
  `[count] { MAC(6, 小端) · 条目长度 · 状态 · 标志 · 名称长度 · 名称(UTF-8) }…`
  标志 bit0=当前主机、bit1=主音频、bit2=正在播放、bit3-5=设备类型。
  状态实测 `0`=未连接、`2`=已连接且活动。
  2026-11-28 本机实测（3 台）：

  | 名称 | MAC | 状态 | 说明 |
  | --- | --- | --- | --- |
  | MateBook | `68:34:21:09:26:25` | 2 | 本机（= 本机蓝牙适配器地址），当前主机 / 主音频 / 播放中 |
  | OnePlus 8 Pro | `4C:4F:EE:19:FD:08` | 2 | OUI 属 OnePlus |
  | Fone | `D8:CC:98:78:EB:E0` | 0 | OUI 属华为，未连接 |

  注意：列表里是耳机**记住**的设备，不代表都在连接；同一时刻通常只有两台
  处于连接/活动状态。

- 双设备操作 `0x0429 <动作> <MAC>`，**MAC 用显示顺序**（只有 `0x0112` 列表里是反序）：
  - `01` 连接 → ack `00 01`，成功后另一台已连接设备会**自动掉线**（双设备互换）
  - `02` 断开 → ack `00 02`
  - `03` 移除 → ack 未验证（界面里对已连接设备会拒绝）
  - 判定成功必须回读 `0x0112`，ack 本身不可信；状态 `0`/`3`=未连接、`1`=已连接、
    `2`=已连接且活动（正在走音频）
  - 前一个动作后 2–3 秒内的下一个动作会被固件忽略（官方客户端同样带 settle 重试），
    所以 `encobuds` 会重试最多 3 次

  2026-11-28 实测：`encobuds connect D8:CC:98:78:EB:E0`（Fone）→ 1 秒内 OnePlus 8 Pro
  掉线、Fone 变已连接，约 7 秒后变活动，本机 MateBook 保持当前主机。
- 不支持的功能：`0x010C payload 03 01`（档位能力位图）返回 status=1；
  EQ 目录 `0x0122` 返回空；EQ 读回 `0x010F` 恒为 `00 01`（写 `0x0406 01 00 idx`
  有 ack 但读不回来，所以没做成正式命令）。空间音频 `0x0422` 未验证（部分型号
  写入会掉链路），需要的话可以再试。

## 排错

- `耳机未连接`：先在系统蓝牙里连上（`bluetoothctl info <MAC>` 要显示 `Connected: yes`）。
- 耳机在盒里/关机：RFCOMM 连不上，属正常。
- 耳机同时连着手机（本机曾看到 `OnePlus 8 Pro` 双连接）：手机上的欢律如果也在改设置，
  两边可能互相覆盖。控制时留意手机上不要同时操作。
- 换耳机/换通道：`./encobuds --channel 5 status`，或设 `ENCOBUDS_MAC`、
  `ENCOBUDS_CHANNEL`（兼容 `ENCO_MAC`、`ENCO_CHANNEL`）。
- 抓包/复现：本目录 `probe.py`（只读查询）、`anc_test.py`（写档位并回读）、
  `sdp_channels.py`（列 SDP 记录的 RFCOMM 通道）。
