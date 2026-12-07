## 这个 PR 做了什么

<!-- 一句话。如果是修 bug，写清现象与根因，而不是改了哪几行。 -->

## 关联

<!-- Closes #12 / 无 -->

## 怎么验的

<!-- 贴命令与结果，别只写「本地测试通过」。 -->

```bash
python -m unittest discover -s tests -v
node --test tests/bundle.test.mjs
```

## 检查表

- [ ] 没有改动 `vendor/`（厂商 SDK 副本必须与官方归档逐字节一致）
- [ ] 没有提交 `token.txt`、`.csmar/`、真实取数产物或任何账号密码
- [ ] 新增的脚本只依赖标准库 + pandas
- [ ] 改动涉及行为时，`CHANGELOG.md` 已加条目
- [ ] 改动涉及 `SKILL.md` 里提到的路径时，文档已同步
