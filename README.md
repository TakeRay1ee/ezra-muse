# Ezra Muse · 中文编剧 Skill

输入书名、故事名、选题或已有稿，按需要完成立项、核实依据、分场剧本、无口播屏幕文案和文字分镜。已确认的内容直接沿用。

## 使用

- 在 Muse 或普通聊天中，复制 [MUSE.md](MUSE.md) 的内容，在末尾加上自己的材料和任务。
- 支持 Skill 的工具可安装 [ezra-screenwriting](ezra-screenwriting/SKILL.md) 整个目录。保留目录名，调用名为 `$ezra-screenwriting`。已有同名安装时先比较版本，避免重复挂载。
- 需要研究时可选用另配的 ezra-content-research，或直接使用提供的原典和资料。本包可以独立写稿。

> 沿用我的确认稿，只补文字分镜。保留原句、行序和组号，标清各镜可见动作、发现时机、出字条件和切点理由。按交接单整理给导演出图。

## 交接

用一份 [Markdown 交接单](ezra-screenwriting/assets/交接单.md) 或 [JSON 示例](ezra-screenwriting/assets/handoff.example.json) 交给本地导演。由制作端选择画面、制作技术分镜并渲染。图数和带字需求可在制作时指定。神话微恐怖独立开场。跨应用时使用双方可访问的交接文件，本包不提供后台连接。

## 校验

使用 Python 3.11 或更高版本，在仓库根目录执行。

```sh
python3 -B -m unittest discover -s ezra-screenwriting/tests
python3 -B ezra-screenwriting/scripts/handoff.py ezra-screenwriting/assets/handoff.example.json
```

示例是虚构草案。结构检查、独立审稿和用户确认分别记录。真实稿件、确认来源和个人资料请留在私有项目目录。
