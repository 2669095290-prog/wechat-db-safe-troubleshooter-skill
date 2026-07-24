# WeChat DB Safe Troubleshooter Skill

一个面向 Codex 的 macOS 微信数据库安全排查 Skill。它把“安装失败、模型不兼容、数据库发现、dry-run、安全快照、密钥文件校验、版本判断、SIP 收尾”等流程整理成可复用规范。

## 安全边界

- 不修改或直接查询微信原始数据库。
- 不包含 LLDB、内存扫描或自动关闭 SIP 的代码。
- 不包含任何聊天记录、数据库、用户路径或真实密钥。
- 只有在已经拥有合法授权密钥时，才允许解密复制后的快照。
- 不建议用升级或降级微信的方式适配旧工具。

## 安装

从 GitHub Releases 下载 `wechat-db-safe-troubleshooter.zip`，然后执行：

```bash
mkdir -p ~/.codex/skills
unzip ~/Downloads/wechat-db-safe-troubleshooter.zip -d ~/.codex/skills
```

重启 Codex 后，新建任务并输入：

```text
使用 $wechat-db-safe-troubleshooter 安全检查我本机的微信数据库流程，
先只做只读环境检查和 dry-run，不提取或显示密钥。
```

也可以从源码安装：

```bash
git clone https://github.com/2669095290-prog/wechat-db-safe-troubleshooter-skill.git
cp -R wechat-db-safe-troubleshooter-skill/skill/wechat-db-safe-troubleshooter ~/.codex/skills/
```

## 内置能力

- 只读检查已安装或刚下载的 `WeChat.app` 版本、构建号和架构。
- 统计 `db_storage`，不打开数据库。
- 验证 `wechat_keys.json` 的结构，不显示密钥。
- dry-run、安全快照和基于已有授权密钥的快照解密。
- 处理 Codex 模型不支持、权限不足、空密钥文件、`0/N` 提取结果、版本混淆和 SIP 恢复。

实际解密需要本机安装 `sqlcipher`。此仓库不会帮助绕过设备所有权、账号授权或系统安全控制。

## English

This repository packages a privacy-first Codex Skill for diagnosing macOS WeChat database workflows. It provides read-only environment inspection, key-file shape validation, snapshot-first copying, and optional decryption of copied databases with an already-authorized key mapping. It does not bundle key extraction, LLDB automation, memory scanning, chat data, or secrets.

## License

MIT
