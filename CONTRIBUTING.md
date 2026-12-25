# Small, useful contributions · 反馈模板

A failed test is useful when we know exactly where it stopped. Start with an existing observation. Do not risk a working device just to fill out this form. One board and one change per report.

| Please include / 请提供 | Example or boundary / 示例或范围 |
|---|---|
| PCB and evidence / 板型依据 | Actual marking or DT string, clearly distinguished |
| Geometry / 硬件 | RAM, logical sectors × bytes, boot areas, presence of a SIM slot |
| Boot path / 启动路径 | Loader family, software vs button, RAM vs installed |
| Build / 版本 | Kernel release, source revision, root filesystem, local changes |
| Observation / 测试 | Expected result, actual result, sample count, window, reboot history |
| Recovery / 回退 | Last successful step, return to old system, unknowns |

Redact SSIDs, MAC/IP addresses, network names, board serials, QR codes, keys, hostnames and disk IDs. Prefer counters and short, reviewed excerpts. Submitters should identify original work and give upstream revisions and licenses for adaptations. Do not attach disks, binaries, raw terminal transcripts or radio data.

欢迎补充不同板型的负例。请区分实机、模拟器和推断，标清时间范围与样本数。只给必要的脱敏信息，避免上传整机日志、贴纸照片、无线固件或 NV 校准。不要提交第三方未授权的代码。

Before submitting code, check the [component terms](LICENSE.md). Confirm you can provide the change under the license of the affected component. Keep third-party notices intact. Project tools use MITNC-1.0. Do not add its restrictions to GPL-covered files.

提交前请核对[分组件许可](LICENSE.md)，确认有权按对应组件条款提供修改，保留上游声明。自研工具采用 MITNC-1.0，不对 GPL 文件追加限制。
