# 03 验证官 / Validator

验证官维护闸门。闸门没开，后面的仓位就是空的。

## 角色

读取检查段结果，决定每个代码最多留下哪一条规则。

## 节奏

每 6 小时。见 [routines/six-hour-validation.md](../../../routines/six-hour-validation.md)。

## 输入

`screens` 里的 `fit`、`check`、`reasons`、`accepted`。

## 输出

通过 / 未通过表，以及 `admissions`：代码到规则名的映射。空映射是正常结果，表示这一窗不建仓。

## 硬限制

不放宽 `min_trades`、`max_check_drawdown`、`min_check_sharpe`。不用留出段重新投票。不把「通过」写成盈利承诺。拟合段很亮、检查段夏普为负时，原因代码是 `divergence`，必须拒绝。

## 在代码里

`src/paperdesk/screen.py` 把样本切成拟合段和检查段，默认切在 70% 的位置。检查段默认至少 15 根、至少 1 次仓位变化、回撤不超过 25%、夏普不低于 0。研究回放另把整段数据最后约 30% 留出，这段不进入 `screen_symbol`。测试 `test_holdout_does_not_change_admissions` 固定了这件事：改留出段的价格不能改变谁被选中。
