# Whisper 微语 · 开服监控公开部署版

基于 dev.29 的独立 P0 源码快照。只包含上游兼容构建、监控程序、合成测试与公开 NeverSink 七档 DARKMODE 测试夹具。没有原 Git 历史、真实经济研究数据、私人音频、联系邮箱、账号凭证或经济任务。NeverSink 原始版权与 MIT 许可见 `LICENSE-NeverSink.txt`，上游：https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2 。

- GitHub Actions 工作流 `Whisper pre-league compatibility` 支持手动运行，工作流文件变更时也会自动验收。首次成功应为 `candidate_ready`，相同上游提交再次运行应为 `unchanged`。
- 定时检查已启用，约每 15 分钟一次（GitHub 实际调度可能延迟）。暂停时，在 Settings → Secrets and variables → Actions → Variables 将 `WHISPER_PRELEAGUE_ENABLED` 设为 `false`；恢复时设为 `true`。
- 生成候选在 Actions Artifacts 和独立 `whisper-preleague-state` 分支公开可见。不会改 main、登录游戏账号、自动上传官网、安装本地文件。若新版本不兼容则报告 `blocked_preserved`，保留上一有效候选。
- 候选仅为离线兼容构建，不代表正式支持1.0。必须核实上游版本并游戏内加载检查；失败时用新版 NeverSink。只对魔镜、神圣石、发丝等少数核心物品应用 RC4 专属奖励配色/声效，其余继承上游；任务保护独立。不带旧赛季经济降级规则。原私人音效包 V2.1 无需重新下载。
- 经济工作流尚未部署。完整开发历史与研究数据继续保留在本地 dev.29 开发包。

本地测试：`python -m unittest discover -s tests -v`。测试夹具来自旧版上游，不能当作1.0验证。

## dev.30 监控可靠性

- 构建身份为上游提交 + 本项目 Python 源码 SHA-256 指纹，任一变化均重建；旧状态首次运行自动迁移。
- 结果变化立即持久化，连续相同状态每小时写入一次心跳；每次运行仍输出实际检查时间。超过 90 分钟无成功运行应外部告警，不能仅依赖同一 Actions 调度器。
- 修改 Python 源码、测试、夹具、工作流会触发 main 的完整公开快照测试；保留候选状态分支及 Git 历史。
- 2026-12-03 用户反馈现有客户端可用；未记录精确候选 SHA、游戏版本及七档分别加载结果，因此不自动晋升为 1.0 稳定版。新游戏版本仍需独立验收。
- 本次未改变过滤规则、配色、私人音效或经济策略。
