# Safety and privacy · 安全与隐私

This is a lab configuration. The Fusion2 kernel has CONFIG_SECURITY and CONFIG_MODULE_SIG disabled. Evaluate hardening, security updates and module policy before deployment. Treat every temporary kernel as privileged code. Trust the computer receiving a read-only disk as you would trust the disk itself.

The Fusion2 configuration also lacks SYN cookies and the nftables reject expression. Verify actual firewall rules before use. Legacy iptables modules do not establish nftables compatibility. The ramoops backend can store crash records if RAM survives a reset. Continuous pstore console logging is disabled. Recovery of records has not been demonstrated.

[Fusion3s](docs/fusion3s.md) enables SECURITY, Landlock, Yama, hardened usercopy, SYN cookies and nftables reject modules. Module signing remains disabled. Enabled options do not establish a deployed policy. No security update service is provided.

Please report a security concern privately through the hosting platform's private reporting channel if available. Without a private channel, ask for one without disclosing details. Never attach keys, raw logs, full images, calibration or device identifiers to an issue.

本仓库只提供实验资料和源码。外部补丁、构建输入与硬件身份都需独立核对。不要把测试内核当成长期安全维护承诺。发现隐私或安全问题时先私下联系维护者，未开通私密渠道时只询问渠道，不公开细节。

Fusion3s 开启多项加固、SYN cookies 及 nftables reject 模块，仍未启用模块签名。Fusion2 配置关闭了 CONFIG_SECURITY、模块签名与 SYN cookies，缺少 nftables 的 reject 表达式。部署前须另查实际规则、更新策略与加固方案。ramoops 依赖重启后保留的内存，未开启连续控制台记录，未验证重启后能取回日志。
