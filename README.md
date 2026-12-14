# ReqScope | Requests 版本演化分析

用 Python 标准库对比 Requests 2.25.1 与 2.32.3。无需安装依赖或联网。建议 Python 3.12，已在 3.9 和 3.12 测试。请在项目根目录执行：

    python main.py --open
    python -m unittest -v

Windows 可双击 run.bat。也可使用 python main.py --out demo 将生成物写到指定目录。请使用独立输出目录，重跑会重建 functions 表并覆盖同名 CSV 和 HTML。

## 复核

在 results/index.html 点击“结构变化”，搜索 api.py，展开 get 看参数与代码差异。切换“指标变化”并清空搜索，再搜 Response.json。差异来自 ast.unparse，注释及原始排版不保留，差异块行号为片段相对位置。原始定义行见表格。comparison.csv 是双版本宽表，qwerty.db 是 SQLite 快照，可运行：

    SELECT version,count(*),sum(branch),sum(handlers),sum(raises)
    FROM functions GROUP BY version;

预期两版分别为 221/377/49/53 和 230/386/52/59。按文件、类、函数名及重名次序匹配，新增 9，移除 0，指标变化 20，仅结构变化 38，未变 163。只取模块和类体直接定义，不含嵌套函数及条件块中的定义。分支包括 if、条件表达式、for、async for、while。指标还包含参数列表、异步标记、except 和 raise 数量。移除函数首部文档字符串再计算 AST 摘要。摘要随 Python 版本可能不同，应在同一环境比较。结果不代表运行行为或兼容性结论。

## 文件与来源

core.py 负责校验、解析和匹配，main.py 导出结果，template.html 提供离线筛选，test_scope.py 包含测试。samples 中两个未经修改的 wheel 仅作分析数据，各包保留原始 LICENSE，生成的差异片段来自相应版本。请勿安装样本。下载来源和摘要可在下列页面核对，SHA-256 固定在 core.py。

- https://pypi.org/project/requests/2.25.1/#files
- https://pypi.org/project/requests/2.32.3/#files
- https://github.com/psf/requests
