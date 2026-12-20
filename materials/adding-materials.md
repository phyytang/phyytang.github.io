# 讲义发布说明

版权与使用约定见[版权与使用说明](copyright.md)。

网站按课程组织讲义。每个章节对应一个普通 Markdown 文件，点击课程目录中的章节标题，即可在线阅读。

## 更新理论力学讲义

已上传原 `Mechanics` 文件夹中的教学资料，保留中文文件名、图片与动画目录，网站副本位于 `materials/Mechanics/`。

请继续在本地原始 `Mechanics` 文件夹中编辑。更新完成后，双击本地网站仓库中的 **同步讲义.command**，即可同步并推送；GitHub Pages 发布完成后再刷新网页。每次更新需要主动运行一次，不会在保存文件时自动发布。

| 主页章节 | Markdown 文件与定位 |
| :--- | :--- |
| 0. 绪论 | `绪论.md` |
| 1. 最小作用量原理 | `最小作用量原理.md` |
| 2. 中心力场 | `中心力场.md` |
| 3. 微扰和摄动理论 | `微扰和摄动理论.md` |
| 4. 刚体运动 | `刚体运动.md` |
| 5. 哈密顿力学 | `哈密顿力学.md` |
| 6. 无碰撞粒子体系 | `无碰撞粒子体系.md` |

章节下方的“拓展”条目是拓展讲义，归属关系见 `scripts/sync_mechanics.py` 的 `TOPICS`。同步只发布开放章节、它们的拓展讲义和实际引用到的图片，排除 PDF、作图源文件、`tmp`、隐藏文件与目录、构建缓存。完整设置步骤与同步规则见[同步说明](https://github.com/phyytang/phyytang.github.io/blob/main/同步说明.md)。

## PDF 文件

理论力学课程目录为主章提供“下载 PDF”入口。发布版单独存放在 downloads/Mechanics/，按章节文件名匹配。修改讲义后需重新导出对应 PDF。同步会递归跳过所有 PDF（扩展名不区分大小写），原始 PDF 仅保留在本地；尚未讲授的章节只显示名称，正文不发布。

## 添加新课程

在 `materials/` 下建立新课程的文件夹并上传 Markdown 文件，然后在根目录的 `materials.json` 中，向 `courses` 数组追加一门课程：

```json
{
  "id": "new-course",
  "title": "新课程名称",
  "description": "课程的简短介绍。",
  "materials": [
    {
      "number": 0,
      "title": "绪论",
      "file": "materials/new-course/00-introduction.md"
    }
  ]
}
```

不同课程之间用逗号分隔，最后一项后面不加逗号。`id` 应保持唯一。章节可以加 `"topics": [{"title": "…", "file": "materials/new-course/….md"}]` 列出拓展讲义。保存后运行 `python3 scripts/build_pages.py` 生成静态阅读页，再提交发布；新课程会自动显示在课程目录，“更多课程”区域也会继续保留。

## 链接与图片

在讲义中使用相对于当前文件的路径：

```markdown
[下一章](中心力场.md)
[另一章的某一节](中心力场.md#某一节的标题)
![示意图](images/figure.png)
```

`materials/` 内的 Markdown 链接会打开在线阅读页面；图片会使用原文件。PDF 不纳入网站上传范围。上传图片时，请保持文件夹和路径一致。

## 分享阅读链接

课程目录中开放的讲义都有独立页面，例如“绪论”：

```text
https://phyytang.github.io/teaching/notes/Mechanics/绪论.html
```

没有列入课程目录的 Markdown 文件，可以用 `https://phyytang.github.io/teaching/?note=materials/…/文件名.md` 打开；以前的 `https://phyytang.github.io/?note=…` 链接仍然有效，会自动跳转。中文或含空格的文件名需要进行 URL 编码，主页自动生成的链接会完成编码。

## 编写数学公式

行内公式使用 `$ ... $`，独立公式使用 `$$ ... $$`。例如：

```markdown
行内公式：$x_i^2$。

$$
\sum_{i=1}^{n} x_i^2
$$
```

公式由 KaTeX 排版，代码块内的公式会保留为代码。完整 LaTeX 文档和 TikZ 图不能直接编译，可以上传对应图片；PDF 仅在本地保留。

可以打开[中文 Markdown 排版示例](preview.md)，查看文字、公式与表格的实际效果。
