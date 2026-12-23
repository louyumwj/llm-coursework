# 大语言模型评测

复核模型评测记录、调用预算与实验复现条件。这是一个可独立安装的 Codex Skill。

## 使用示例

> $llm-coursework 对比两次评测，将重试、失败和未判定案例分开统计，注明分母。

请附上待检查的文件或路径。具体输入格式和结果判读见 [操作说明](SKILL.md)。

## 安装

在 PowerShell 中运行以下命令。若目标目录已有内容，Git 会停止克隆，保留已有文件。

~~~powershell
git clone https://github.com/louyumwj/llm-coursework.git "$HOME/.codex/skills/llm-coursework"
~~~

新开 Codex 对话后，用 `$llm-coursework` 调用。无需安装其他技能。

## 本地脚本

在仓库根目录用 Python 3 查看参数。脚本仅使用标准库。

~~~shell
python scripts/review_runs.py --help
~~~
