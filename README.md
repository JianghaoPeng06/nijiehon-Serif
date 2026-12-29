# nijiehon Serif · 彩虹绘本

**0.402 · Display C**　｜　SIL Open Font License 1.1

nijiehon Serif（也写作 nijiehonserif）是「彩虹绘本」的免费商用拉丁可变衬线字体，覆盖英文字母、常用拉丁重音、数字和符号，不包含汉字字库。

[在线试排](https://jianghaopeng06.github.io/nijiehon-Serif/) · [下载最新版](https://github.com/JianghaoPeng06/nijiehon-Serif/releases/latest)

> **这款字体完全免费，商用也免费！**
>
> 如果有人单独收了你的字体费，赶紧去找他！罚他把钱退给你，再把「彩虹绘本免费」念三遍。
>
> 随字体一同提供的软件、书籍或设计服务可以收费。字体许可详见 OFL.txt。

## 开始使用

解压整个目录，打开 [试排页](index.html) 即可编辑文字。建议先看 Display Regular，字重 400、光学字号 48。想检查小字号和粗体细节，可以打开 [A4 校样](proof.html)。

| 使用环境 | 选择 |
| --- | --- |
| 支持可变字体的桌面软件 | 安装根目录 Roman 和 Italic 两个 TTF，选择 nijiehon Serif Variable |
| Word 等办公软件 | 安装 Office 目录中的四个 TTF，选择 nijiehon Serif Office |
| 网页 | 将两个 WOFF2 与 nijiehon.css 放在同一目录，引入样式表并使用 nijiehon-display 类 |

## 许可与署名

字体采用 [SIL OFL 1.1](OFL.txt)，可免费用于个人及商业项目。不得将字体本身单独出售。重新分发字体时须保留版权与许可声明，并遵守许可全文。使用该字体制作的文档无需采用同一许可。

太阳图形改编自 Noto Sans Cuneiform，保留 The Noto Project Authors 署名。

## 源码与资料

使用 Python 3.12，在解压后的根目录运行以下命令可重新生成八个字体文件。构建会覆盖同名文件，建议在副本中执行。

```sh
python -m pip install -r Source/requirements.txt
python Source/build.py
```

[设计自述](设计自述.md) · [使用说明](使用说明.txt) · [更新记录及品牌码位](CHANGELOG.md)
