# 小红书笔记草稿

标题候选：

1. Codex Desktop 临时聊天，怎么一键搬进正式工作区？
2. 我给 Codex Desktop 做了一个“会话复制到工作区”的小工具
3. 随手聊出来的重要 Codex 会话，也能复制到项目文件夹了

正文：

最近用 Codex Desktop 的时候遇到一个很真实的小痛点：

很多时候我只是随便开一个对话探索想法，并不想一开始就指定工作区。Codex Desktop 会把这种对话放在按日期生成的临时目录里，这样很适合随手聊。

但问题是：有些探索聊着聊着就变重要了。比如已经讨论清楚了一个工具方案、项目结构、实现细节，这时候我就希望它从“临时聊天”变成某个真实项目文件夹下面的工作会话。

所以我做了一个小工具：把一个 Codex Desktop thread 复制到指定 workspace。

它不是复制项目文件，而是复制“对话本身”：

- 原来的对话还保留在原位置
- 新工作区下面会出现一个新的会话副本
- 副本拥有新的 thread id
- 对话历史、上下文、rollout 记录都复制过去
- 目标文件夹会注册成 Codex Desktop 的 workspace

典型用法就是：

先随便聊，不指定工作区。  
发现这个对话值得继续做项目。  
复制 thread id，指定目标文件夹。  
关闭并重启 Codex Desktop。  
这个对话副本就出现在新的项目工作区里。

仓库名：codex-desktop-thread-duplicator

因为平台规则，这里不放链接。感兴趣可以去 GitHub 搜这个仓库名。

提醒：这个工具会修改本机 `%USERPROFILE%\.codex` 下的 Codex Desktop 状态文件，所以脚本会自动备份，并且建议在 Codex Desktop 关闭后执行，或者使用等待模式。

标签：

#Codex #CodexDesktop #AI编程 #Windows效率工具 #CodingAgent #程序员工具 #AI工作流
