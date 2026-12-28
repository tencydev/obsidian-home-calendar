# Obsidian 主页日历模板

一个手机优先的 Obsidian 主页：快速记一笔、快捷链接卡、每月日历（天气 + 法定节假日 + 工作计划），
工作计划可与飞书多维表格双向同步。

<!-- 截图占位：把主页截图放到 docs/screenshot.png 后取消下一行注释 -->
<!-- ![主页截图](docs/screenshot.png) -->

## 功能

- **记一笔**：主页顶部输入框，选「工作 / 个人 / 随手」一键存成笔记。
  工作笔记按 `💼 工作/YYYY/MM/` 年月归档，文件名 `MM-DD 标题`；个人/随手进对应文件夹。
- **Links 卡**：Wallet 风格卡片，点开展开 4 个快捷链接（改成你自己的）。
- **每月日历**：周一起始、今天紫色高亮、周六日加粗紫色；
  法定节假日标「休」、调休上班标「班」（数据为国务院办公厅公布的 2026 / 2027 年安排）；
  标题旁显示今天 + 明天天气（Open-Meteo 免 key 接口）。
- **工作计划**：有计划的日期带小紫点；点任意一天，编辑框悬浮在页面上部
  （编辑时锁死页面滚动，键盘不会把页面顶上去），改完保存，
  5 分钟内自动同步回飞书多维表格；飞书里改了也会自动反映到日历。

## 依赖

- Obsidian 社区插件 **Dataview**（主页用 `dataviewjs` 代码块渲染）
- 可选：**Homepage** 插件（打开 Obsidian 时自动进主页）
- 飞书同步需要一台常开的电脑跑同步脚本（Mac / Linux 均可，Python 3，无第三方库）

## 安装

1. 把 `Home.md` 复制到你的 Obsidian 库根目录。
2. 把 `snippets/j-dashboard.css` 复制到库的 `.obsidian/snippets/`，
   在 Obsidian 设置 → 外观 → CSS 代码片段里启用 `j-dashboard`。
3. 改配置（都在 `Home.md` 里）：
   - Links 卡的 4 个链接：搜 `示例链接`，换成你自己的网址；
   - 天气城市：搜 `CITY_NAME`，改城市名和经纬度 `CITY_LAT` / `CITY_LON`（示例为北京）。
4. 记一笔的文件夹名是 `💼 工作` / `👤 个人` / `✏️ 随手`（与按钮文字一致），不存在会自动创建，已有就直接用、不会重复建。

只用主页、不接飞书也可以：日历照常显示，点日期编辑会写入库内 `.feishu/工作计划.md`，
紫点照常工作，只是不会同步到飞书。

## 飞书双向同步（可选）

1. 在 [飞书开放平台](https://open.feishu.cn) 创建自建应用，开通多维表格读写权限并发布。
2. 准备一张多维表格，至少两列：`日期`、`工作内容`（列名不同可在配置里改）。
   在表格「分享」里把你的应用加为可编辑协作者——这一步不做，API 会报无权限。
3. 复制 `feishu-sync/config.example.env` 为 `config.env`，填你自己的值：
   - `FEISHU_APP_ID` / `FEISHU_APP_SECRET`：自建应用的凭证
   - `FEISHU_APP_TOKEN`：表格链接 `https://xxx.feishu.cn/base/<这段>` 
   - `FEISHU_TABLE_ID`：链接 `?table=<这段>`
   - `OBSIDIAN_VAULT`：你的 Obsidian 库路径
4. 运行：

   ```bash
   set -a; source config.env; set +a
   python3 feishu-sync/feishu_sync.py
   ```

5. 定时跑（每 5 分钟）：Mac 可参考 `feishu-sync/launchd.example.plist`
   （改路径和环境变量后放进 `~/Library/LaunchAgents/` 再 `launchctl load`）；
   Linux 用 cron 同理。

同步规则：飞书 → Obsidian 写 `.feishu/工作计划.json`（日历读）和 `.feishu/工作计划.md`（可编辑）；
Obsidian 改了日期行 → 写回飞书对应记录；两边都改时以 Obsidian 为准并记日志。

> ⚠️ `config.env` 里有 App Secret，不要提交到任何仓库（本仓库 `.gitignore` 已忽略它）。

## 目录结构

```
Home.md                        主页（记一笔 + Links + 日历）
snippets/j-dashboard.css       主页样式
feishu-sync/feishu_sync.py     飞书双向同步脚本
feishu-sync/config.example.env 配置示例
feishu-sync/launchd.example.plist  Mac 定时任务示例
```

## License

MIT
