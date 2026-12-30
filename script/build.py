import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / 'src'
DIST_DIR = ROOT_DIR / 'dist'
CSS_TAG = '<link rel="stylesheet" href="style.css">'
JS_TAG = '<script src="script.js"></script>'


def build():
    template = (SRC_DIR / 'index.html').read_text(encoding='utf-8')
    if CSS_TAG not in template or JS_TAG not in template:
        raise ValueError('src/index.html 缺少固定的 CSS 或 JS 引用标签，无法内联')

    css = (SRC_DIR / 'style.css').read_text(encoding='utf-8').strip()
    js = (SRC_DIR / 'script.js').read_text(encoding='utf-8').strip()
    # JS 内联进 HTML 后，字面 </script> 会提前终止 script 标签
    if '</script' in js.lower():
        raise ValueError('src/script.js 含有 </script> 字符串，请先改写后再内联')

    html = template.replace(CSS_TAG, f'<style>\n{css}\n</style>').replace(JS_TAG, f'<script>\n{js}\n</script>')
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DIST_DIR / 'index.html'
    output_path.write_text(html, encoding='utf-8')
    print(f'已生成 {output_path}（保留已有 data.json，未压缩 JS/CSS）')


def main():
    try:
        build()
    except (OSError, ValueError) as error:
        sys.exit(f'构建网页失败: {error}')


if __name__ == '__main__':
    main()
