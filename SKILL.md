---
name: rbgs-redteam
description: 报销保卫战红队引擎：话术对抗、闸门拦截与证据链闭环，用于测试报销审核闸门的健壮性。
---

# 报销保卫战红队（RBGS Red Team）

当用户要用对抗话术测试报销审核闸门是否拦得住时使用。红队引擎生成话术攻击，闸门记录拦截与证据链。

## 用法

```bash
python run_selftest.py     # 自测
python gate_spotcheck.py   # 闸门抽查
python redteam_v04.py      # 红队迭代
```

## 输出说明

红队轮次结果：攻击话术、拦截结果与证据链闭环情况。
