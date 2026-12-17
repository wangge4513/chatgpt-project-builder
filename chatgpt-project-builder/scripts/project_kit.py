"""Local-only preparation and checks for ChatGPT project materials."""

import argparse
import re
import sys
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "new-media"
FILE = re.compile(r"([0-9]{2})_(.+)\.txt$")
ROUTE = re.compile(r"(?<![0-9])([0-9]{2})《([^《》\r\n]+)》")
INSTRUCTIONS = "00_项目指令.txt"


def read(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"需要普通文件，无法读取 {path.name}")
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip() or "\ufffd" in text or "\x00" in text:
        raise ValueError(f"内容为空或编码异常 {path.name}")
    return text


def check(files):
    if INSTRUCTIONS not in files:
        raise ValueError(f"缺少 {INSTRUCTIONS}")
    sources = {}
    for filename in sorted(files):
        if filename == INSTRUCTIONS:
            continue
        match = FILE.fullmatch(filename)
        if not match or match[1] == "00":
            raise ValueError(f"配置目录含意外项目 {filename}。请单独存放测试、原始资料和备份。")
        code, title = match.groups()
        if code in sources:
            raise ValueError(f"知识编号重复 {code}")
        sources[code] = title
    if not sources:
        raise ValueError("没有找到知识文件")
    expected = set(sources.items())
    references = set(ROUTE.findall(files[INSTRUCTIONS]))
    if expected != references:
        errors = [f"指令未引用 {k}《{t}》" for k, t in sorted(expected - references)]
        errors += [f"引用无对应文件 {k}《{t}》" for k, t in sorted(references - expected)]
        raise ValueError("，".join(errors))
    print(f"文件与引用核对通过。项目指令 {len(files[INSTRUCTIONS].strip())} 个字符，知识文件 {len(sources)} 份。")
    print("仅作本地结构检查，内容、授权及在线结果仍需分别核实。")


def media(out, power):
    if out.exists() or out.is_symlink():
        raise ValueError("输出位置已存在。请选择新目录，保留先前修改。")
    files = {}
    for i in range(6 if power else 5):
        choices = sorted(ASSETS.glob(f"{i:02d}_*.txt"))
        if len(choices) != 1:
            raise ValueError(f"内置样本缺失或重复 {i:02d}")
        source = choices[0]
        files[source.name] = read(source)
    if not power:
        files[INSTRUCTIONS] = re.sub(r"(?m)^05《[^\n]*\n?", "", files[INSTRUCTIONS])
        if "05《" in files[INSTRUCTIONS]:
            raise ValueError("通用版仍引用可选行业文件，请复核副本。")
    check(files)
    out.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        with (out / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    print(f"已生成本地副本 {out.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="准备新媒体配置、检查知识引用或核算成稿字数")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("media", help="复制新媒体模板至全新目录")
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--power", action="store_true", help="同时复制电力行业示例与指令中的引用")
    verify = commands.add_parser("check", help="检查独立配置目录中的 UTF-8 文件与引用")
    verify.add_argument("folder", type=Path)
    count = commands.add_parser("count", help="计算纯正文 Unicode 字符，包含标点、数字及空格，换行不计")
    count.add_argument("file", type=Path)
    count.add_argument("--limit", type=int, required=True)
    args = parser.parse_args()
    try:
        if args.command == "media":
            media(args.out, args.power)
        elif args.command == "check":
            files = {}
            for path in args.folder.iterdir():
                if not FILE.fullmatch(path.name):
                    raise ValueError(f"配置目录含意外项目 {path.name}，请核实文件范围。")
                files[path.name] = read(path)
            check(files)
        else:
            if args.limit < 1:
                raise ValueError("上限应为正数")
            actual = len(read(args.file).replace("\n", ""))
            print(f"正文 {actual} 字符，上限 {args.limit}。含标点、数字、空格，不计换行。")
            if actual > args.limit:
                print(f"超出 {actual - args.limit} 个字符。")
                return 1
    except (OSError, ValueError) as error:
        print(f"未完成。{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
