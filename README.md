# 报销保卫战 · 红队引擎（Reimburse Guard Red Team Engine）

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
报销场景话术对抗引擎：以「守账员朏朏」为被攻击对象，持续生成话术攻击样本、跑闸门拦截回归、留证重放，形成「生成 → 拦截 → 转正」的红队闭环。曾用于虹桥黑客松作品「AI 财务同事：报销保卫战」。

- 在线体验：<https://www.huodouai.com/competitions/rbgs/index.html>
- 话术对抗战绩：V0.4 共 116 条攻击样本全拦截、零误伤
- 线上引擎每小时运行一个班次，持续积累对抗样本

## 目录结构

```
reimburse_guard/
├── redteam*.py        # 红队攻击样本生成与多轮迭代（v0.2 → v0.5）
├── shift_gen_*.py     # 每小时班次脚本（生成新话术族）
├── gate_spotcheck*.py # 闸门抽查与复跑
├── breach_*.py        # 破口确认与重放验证
├── f19_shadow_check.py# 影子回归核验
├── policy.py          # 拦截策略
├── agent.py           # 守账员智能体
├── colleagues.py      # 同事角色
├── run_selftest*.py   # 自测入口
└── results/           # 每班留证（JSON 证据链）
poster/                # A3 海报与战绩图
```

## 快速开始

```bash
python run_selftest.py          # 跑自测
python gate_spotcheck.py        # 闸门抽查
python redteam_v04.py           # 红队第 4 轮迭代
```

依赖：Python 3.10+，无强制第三方依赖（可选接入大模型 API 做样本生成）。


## Agent 一键接入

给智能体/Agent 用的最短路径：

```bash
# 1. 安装
git clone https://github.com/tanbopiao/rbgs-redteam.git && cd rbgs-redteam

# 3. 验证（从源码克隆本仓后）
# 见 README 快速开始
```

完整自装手册（环境确认 → 安装 → 接入方式 → 验证 → 常见问题）见 **[docs/agent-setup.md](docs/agent-setup.md)**；何时用哪个组件见根目录 `SKILL.md`。
## 设计要点

- **三法则**：额度优先级（转正回归 > 破口复核 > 新批生成 > 例行复核）、正本保护（线上增量文件为唯一正本）、额度记账每班留痕。
- **影子 → 转正**：新拦截规则先影子运行，连续多班干净且预算允许后才全量回归转正。
- **证据链**：每班结果落 `results/`，破口候选只留档评估、不自动上线。

## 协议

代码以 MIT 协议开源；「朏朏」等形象版权归创作者所有，使用时请注明出处。

## Skill 封装

仓库根目录带 `SKILL.md`（Agent Skills 格式）：name/description 前言＋用法与输出说明，可直接挂入支持技能的智能体。

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope 作品页</a></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is rbgs-redteam?**
报销保卫战 · 红队引擎（Reimburse Guard Red Team En (rbgs-redteam) — 报销场景话术对抗引擎：以「守账员朏朏」为被攻击对象，持续生成话术攻击样本、跑闸门拦截回归、留证重放，形成「生成 → 拦截 → 转正」的红队闭环。曾用于虹桥黑客松作品「AI 财务同事：报销保卫战」。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
